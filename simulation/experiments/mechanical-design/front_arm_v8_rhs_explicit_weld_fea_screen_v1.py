#!/usr/bin/env python3
"""3-D linear-elastic solid screening model with explicit triangular C-fillet weld volumes.

Uses SciPy sparse CG. Units: mm, N, MPa (=N/mm^2).
The weld beads are explicit solids, but fusion/HAZ/defects/contact are idealized; this is not a weld-code qualification.
"""
from __future__ import annotations
import csv, json, math, time, os
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.linalg import cg, LinearOperator

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
V8_CAD=ROOT/'cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json'
CAD=ROOT/'cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json'
VALIDATION=ROOT/'cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept_validation.json'
ACT=ROOT/'simulation/results/twin_rail_v2_actuator_force_screen_v1.json'
MAX_SIZE=float(os.environ.get('V8_FEA_MAX_SIZE_MM','2.25'))
RHS_WALL_MAX_SIZE=float(os.environ.get('V8_FEA_RHS_WALL_MAX_SIZE_MM','0.9'))
WELD_MAX_SIZE=float(os.environ.get('V8_FEA_WELD_MAX_SIZE_MM','1.0'))
WELD_LEG=float(os.environ.get('V8_FEA_WELD_LEG_MM','3.0'))
WELD_THROAT=WELD_LEG/math.sqrt(2.0)
CG_MAXITER=int(os.environ.get('V8_FEA_CG_MAXITER','4000'))
CG_RTOL=float(os.environ.get('V8_FEA_CG_RTOL','1e-8'))
CG_ATOL=float(os.environ.get('V8_FEA_CG_ATOL','1e-9'))
ASSEMBLY_CHUNK_ELEMENTS=int(os.environ.get('V8_FEA_ASSEMBLY_CHUNK_ELEMENTS','16384'))
OUTPUT_TAG=os.environ.get('V8_FEA_OUTPUT_TAG','')
BASE_NAME='front_arm_v8_rhs_explicit_weld_fea_screen_v1'+(('_'+OUTPUT_TAG) if OUTPUT_TAG else '')
OUT=ROOT/f'simulation/results/{BASE_NAME}.json'
CSV=ROOT/f'simulation/results/{BASE_NAME}.csv'

cad=json.loads(V8_CAD.read_text(encoding='utf-8'))
weld_cad=json.loads(CAD.read_text(encoding='utf-8'))
validation=json.loads(VALIDATION.read_text(encoding='utf-8'))
act=json.loads(ACT.read_text(encoding='utf-8'))
if weld_cad['status']!='fabrication_concept_not_released':
    raise SystemExit('Machined saddle concept status mismatch')
if validation['status']!='validated_weld_bead_meshes_and_layout_metadata':
    raise SystemExit('Machined saddle weld CAD bookkeeping validation must pass before FEA screen')
if validation['weld_object_count']!=6 or abs(validation['reported_weld_path_total_mm']-130.0)>1e-8:
    raise SystemExit('Expected six explicit bead solids and 130 mm total C-weld path')
if abs(weld_cad['RHS_attachment_candidate']['weld_total_length_mm']-130.0)>1e-8:
    raise SystemExit('Weld CAD and FEA line path metadata do not agree')

# Material proxies only. Both parts use same nominal isotropic steel for this
# first load-path screen; real grades and weld metal are not specified.
E=210000.0
NU=0.30
FY_PROXY=355.0
ALLOWABLE_PROXY=FY_PROXY/2.0
FOS=2.0
F_BASE=1228.831542077611
F_HIGH=float(act['scenarios']['interface_summary']['I1']['conservative_screen']['candidate_rated_thrust_with_service_factor_2_N'])

# Mesh domain and exact geometric breaks ensure conforming RHS/saddle interfaces.
# A 2.25 mm max size gives two solid elements across the nominal 4.5 mm RHS wall.
X_BREAKS=[-40.0,0.0,3.0,16.0,18.0,20.0,25.0,28.0,60.0]
Y_BREAKS=[-50.0,-41.0,-38.0,-33.5,0.0,33.5,38.0,41.0,50.0]
Z_BREAKS=[-44.0,-39.5,0.0,15.0,18.0,39.5,42.5,44.0,46.5,56.0]

# Remote boundary: proximal X=-40 mm cross-section fully fixed; X=+60 mm free.
# This represents a cantilevered local host section, not a verified robot support.
X_ROOT=-40.0

# Load patch approximates the force transferred through the M5 tapped region.
# It is a 4 x 4 mm surface traction patch centered at X=18, Z=44.5 on the
# external face of each U-saddle leg, not an explicit thread/contact model.
PATCH_X=(16.0,20.0)
PATCH_Z=(42.5,46.5)
PATCH_Y=50.0


def make_axis(breaks, max_size):
    out=[]
    wall_intervals={(-38.0,-33.5),(33.5,38.0),(-44.0,-39.5),(39.5,44.0)}
    weld_intervals={(-41.0,-38.0),(38.0,41.0),(15.0,18.0),(18.0,39.5),(0.0,3.0),(3.0,16.0),(16.0,18.0),(18.0,20.0),(20.0,25.0),(25.0,28.0)}
    for a,b in zip(breaks[:-1],breaks[1:]):
        interval_size=max_size
        if (round(float(a),8),round(float(b),8)) in wall_intervals:
            interval_size=min(interval_size,RHS_WALL_MAX_SIZE)
        if (round(float(a),8),round(float(b),8)) in weld_intervals:
            interval_size=min(interval_size,WELD_MAX_SIZE)
        n=max(1,int(math.ceil((b-a)/interval_size)))
        seg=np.linspace(a,b,n+1)
        out.extend(seg[:-1].tolist())
    out.append(float(breaks[-1]))
    return np.asarray(out,dtype=np.float64)


def isotropic_D(E,nu):
    lam=E*nu/((1+nu)*(1-2*nu))
    mu=E/(2*(1+nu))
    D=np.zeros((6,6),dtype=np.float64)
    D[:3,:3]=lam
    np.fill_diagonal(D[:3,:3],lam+2*mu)
    D[3,3]=D[4,4]=D[5,5]=mu
    return D

D=isotropic_D(E,NU)
SIGNS=np.asarray([
 [-1,-1,-1],[ 1,-1,-1],[ 1, 1,-1],[-1, 1,-1],
 [-1,-1, 1],[ 1,-1, 1],[ 1, 1, 1],[-1, 1, 1],
],dtype=np.float64)
GAUSS=[-1/math.sqrt(3),1/math.sqrt(3)]


def B_matrix(hx,hy,hz,xi,eta,zeta):
    dNr=SIGNS[:,0]*(1+SIGNS[:,1]*eta)*(1+SIGNS[:,2]*zeta)/8
    dNs=SIGNS[:,1]*(1+SIGNS[:,0]*xi)*(1+SIGNS[:,2]*zeta)/8
    dNt=SIGNS[:,2]*(1+SIGNS[:,0]*xi)*(1+SIGNS[:,1]*eta)/8
    dx=dNr*2/hx; dy=dNs*2/hy; dz=dNt*2/hz
    B=np.zeros((6,24),dtype=np.float64)
    for a in range(8):
        q=3*a
        B[0,q]=dx[a]
        B[1,q+1]=dy[a]
        B[2,q+2]=dz[a]
        B[3,q]=dy[a]; B[3,q+1]=dx[a]
        B[4,q+1]=dz[a]; B[4,q+2]=dy[a]
        B[5,q]=dz[a]; B[5,q+2]=dx[a]
    return B


def element_stiffness(hx,hy,hz):
    ke=np.zeros((24,24),dtype=np.float64)
    detJ=hx*hy*hz/8.0
    for xi in GAUSS:
        for eta in GAUSS:
            for zeta in GAUSS:
                B=B_matrix(hx,hy,hz,xi,eta,zeta)
                ke += B.T@D@B*detJ
    return ke


def triangle_cell_fraction(a0, a1, b0, b1, leg):
    """Exact area fraction of a rectangular cross-section cell inside a+b<=leg."""
    polygon=[(a0,b0),(a1,b0),(a1,b1),(a0,b1)]
    clipped=[]
    for p0,p1 in zip(polygon,polygon[1:]+polygon[:1]):
        f0=p0[0]+p0[1]-leg
        f1=p1[0]+p1[1]-leg
        in0=f0<=1e-12; in1=f1<=1e-12
        if in0 and in1:
            clipped.append(p1)
        elif in0 and not in1:
            t=f0/(f0-f1)
            clipped.append((p0[0]+t*(p1[0]-p0[0]),p0[1]+t*(p1[1]-p0[1])))
        elif not in0 and in1:
            t=f0/(f0-f1)
            clipped.append((p0[0]+t*(p1[0]-p0[0]),p0[1]+t*(p1[1]-p0[1])))
            clipped.append(p1)
    if len(clipped)<3: return 0.0
    area=0.0
    for p0,p1 in zip(clipped,clipped[1:]+clipped[:1]):
        area += p0[0]*p1[1]-p1[0]*p0[1]
    cell_area=(a1-a0)*(b1-b0)
    return min(1.0,max(0.0,abs(area)*0.5/cell_area))


def cell_material(xc,yc,zc,x0,x1,y0,y1,z0,z1):
    # Closed RHS: outer 76 x 88 mm, wall 4.5 mm, along full X span.
    host=(abs(yc)<=38.0+1e-8 and abs(zc)<=44.0+1e-8
          and not (abs(yc)<33.5-1e-8 and abs(zc)<39.5-1e-8))
    # U saddle is a separate body. Its direct contact with the RHS is NOT tied.
    saddle=(3.0<xc<25.0 and
            ((zc>44.0 and abs(yc)<50.0+1e-8) or
             (18.0<zc<44.0 and 38.0<abs(yc)<50.0+1e-8)))
    if host and saddle:
        raise RuntimeError('overlapping host/saddle voxel cells indicate a mesh geometry error')
    if host: return 1,1.0
    if saddle: return 2,1.0
    # Explicit C-welds. Cells cut by the triangular hypotenuse are retained
    # with their exact cross-section area fraction, not classified by centroid.
    ay0=min(abs(y0),abs(y1))-38.0
    ay1=max(abs(y0),abs(y1))-38.0
    fraction=0.0
    lower=(3.0<xc<25.0 and ay1>0.0 and ay0< WELD_LEG and z1>18.0-WELD_LEG and z0<18.0)
    if lower:
        a0=max(0.0,ay0); a1=min(WELD_LEG,ay1)
        b0=max(0.0,18.0-z1); b1=min(WELD_LEG,18.0-z0)
        if a1>a0 and b1>b0:
            fraction=triangle_cell_fraction(a0,a1,b0,b1,WELD_LEG)
    if fraction>0.0: return 3,fraction
    front=(0.0<xc<3.0 and ay1>0.0 and ay0<WELD_LEG and z1>18.0 and z0<39.5)
    if front:
        a0=max(0.0,3.0-x1); a1=min(WELD_LEG,3.0-x0)
        b0=max(0.0,ay0); b1=min(WELD_LEG,ay1)
        if a1>a0 and b1>b0:
            fraction=triangle_cell_fraction(a0,a1,b0,b1,WELD_LEG)
    if fraction>0.0: return 3,fraction
    rear=(25.0<xc<28.0 and ay1>0.0 and ay0<WELD_LEG and z1>18.0 and z0<39.5)
    if rear:
        a0=max(0.0,x0-25.0); a1=min(WELD_LEG,x1-25.0)
        b0=max(0.0,ay0); b1=min(WELD_LEG,ay1)
        if a1>a0 and b1>b0:
            fraction=triangle_cell_fraction(a0,a1,b0,b1,WELD_LEG)
    if fraction>0.0: return 3,fraction
    return 0,0.0


def build_mesh():
    x=make_axis(X_BREAKS,MAX_SIZE)
    y=make_axis(Y_BREAKS,MAX_SIZE)
    z=make_axis(Z_BREAKS,MAX_SIZE)
    nx,ny,nz=len(x)-1,len(y)-1,len(z)-1
    cells=[]
    element_fractions=[]
    for i in range(nx):
        xc=(x[i]+x[i+1])/2
        for j in range(ny):
            yc=(y[j]+y[j+1])/2
            for k in range(nz):
                zc=(z[k]+z[k+1])/2
                mat,fraction=cell_material(xc,yc,zc,x[i],x[i+1],y[j],y[j+1],z[k],z[k+1])
                if mat:
                    cells.append((i,j,k,mat))
                    element_fractions.append(fraction)
    c=np.asarray(cells,dtype=np.int32)
    element_fractions=np.asarray(element_fractions,dtype=np.float64)
    ii,jj,kk,mat=c.T
    ngrid=(ny+1)*(nz+1)*(nx+1)
    def gid(a,b,d): return (a* (ny+1)+b)*(nz+1)+d
    conn_global=np.column_stack([
      gid(ii,jj,kk),gid(ii+1,jj,kk),gid(ii+1,jj+1,kk),gid(ii,jj+1,kk),
      gid(ii,jj,kk+1),gid(ii+1,jj,kk+1),gid(ii+1,jj+1,kk+1),gid(ii,jj+1,kk+1)
    ]).astype(np.int64)
    # Split coincident host/saddle nodes so un-welded contact surfaces do not
    # become accidentally bonded. Weld nodes are fused to parent parts only
    # where a weld-solid face shares a mesh face with that parent.
    keys=(mat[:,None].astype(np.int64)*ngrid+conn_global)
    unique_keys,inverse=np.unique(keys.ravel(),return_inverse=True)
    conn=inverse.reshape(-1,8).astype(np.int32)
    grid_ids=(unique_keys%ngrid).astype(np.int64)
    node_material=(unique_keys//ngrid).astype(np.int8)
    ix,iy,iz=np.unravel_index(grid_ids,(nx+1,ny+1,nz+1))
    node_xyz=np.column_stack([x[ix],y[iy],z[iz]])
    node_map=np.full((4,ngrid),-1,dtype=np.int32)
    node_map[node_material,grid_ids]=np.arange(len(unique_keys),dtype=np.int32)

    # Cell lookup for face-neighbour weld fusion.
    elem_map=np.full((nx,ny,nz),-1,dtype=np.int32)
    elem_map[ii,jj,kk]=np.arange(len(c),dtype=np.int32)
    parent=np.arange(len(unique_keys),dtype=np.int32)
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]]
            a=parent[a]
        return a
    def union(a,b):
        ra=find(int(a)); rb=find(int(b))
        if ra!=rb: parent[rb]=ra
    def fuse_faces(left_map,right_map,left_face,right_face):
        a=left_map.ravel(); b=right_map.ravel()
        valid=(a>=0)&(b>=0)
        if not np.any(valid): return
        ea=a[valid]; eb=b[valid]
        ma=mat[ea]; mb=mat[eb]
        allowed=((ma==1)&(mb==3))|((ma==3)&(mb==1))|((ma==2)&(mb==3))|((ma==3)&(mb==2))
        ea=ea[allowed]; eb=eb[allowed]
        for e1,e2 in zip(ea,eb):
            for n1,n2 in zip(left_face,right_face):
                g1=conn_global[e1,n1]; g2=conn_global[e2,n2]
                if g1!=g2: raise RuntimeError('non-conforming interface node coordinates')
                m1=int(mat[e1]); m2=int(mat[e2])
                union(node_map[m1,g1],node_map[m2,g2])
    # +X, +Y and +Z shared faces. Host<->saddle is intentionally NOT fused.
    fuse_faces(elem_map[:-1,:,:],elem_map[1:,:,:],[1,2,5,6],[0,3,4,7])
    fuse_faces(elem_map[:,:-1,:],elem_map[:,1:,:],[3,2,7,6],[0,1,4,5])
    fuse_faces(elem_map[:,:,:-1],elem_map[:,:,1:],[4,5,6,7],[0,1,2,3])
    roots=np.fromiter((find(i) for i in range(len(parent))),dtype=np.int32,count=len(parent))
    _,group_inverse=np.unique(roots,return_inverse=True)
    _,first=np.unique(group_inverse,return_index=True)
    conn=group_inverse[conn].astype(np.int32)
    node_xyz=node_xyz[first]

    sizes=np.column_stack([x[ii+1]-x[ii],y[jj+1]-y[jj],z[kk+1]-z[kk]])
    unique_sizes,size_group=np.unique(np.round(sizes,9),axis=0,return_inverse=True)
    centres=np.column_stack([(x[ii]+x[ii+1])/2,(y[jj]+y[jj+1])/2,(z[kk]+z[kk+1])/2])
    return {
      'x':x,'y':y,'z':z,'cells':c,'conn':conn,'node_xyz':node_xyz,
      'mat':mat,'sizes':sizes,'element_fractions':element_fractions,'unique_sizes':unique_sizes,'size_group':size_group,
      'centres':centres,'grid_shape':[nx,ny,nz],
      'material_counts':{'RHS_host':int(np.sum(mat==1)),'V8_saddle':int(np.sum(mat==2)),'fillet_weld':int(np.sum(mat==3))},
      'weld_volume_mm3':float(np.sum(sizes[mat==3,0]*sizes[mat==3,1]*sizes[mat==3,2]*element_fractions[mat==3])),
      'fractional_weld_elements':int(np.sum((mat==3)&(element_fractions<1.0-1e-10))),
      'split_interface_policy':'host and saddle direct-contact nodes are duplicated and are not fused; only weld-solid face nodes are fused to host/saddle parent nodes along the bead interfaces.'
    }


def assemble(mesh):
    """Assemble the sparse stiffness matrix in bounded element batches.

    Chunking avoids holding the full global COO triplet arrays and their
    concatenated copies simultaneously on memory-constrained workstations.
    The mathematical element contributions are unchanged.
    """
    conn=mesh['conn']; nnode=len(mesh['node_xyz']); ndof=3*nnode
    K=csr_matrix((ndof,ndof),dtype=np.float64)
    arange=np.arange(3,dtype=np.int32)
    for gid,(hx,hy,hz) in enumerate(mesh['unique_sizes']):
        ids=np.flatnonzero(mesh['size_group']==gid)
        if not len(ids): continue
        ke=element_stiffness(float(hx),float(hy),float(hz))
        for start in range(0,len(ids),ASSEMBLY_CHUNK_ELEMENTS):
            chunk_ids=ids[start:start+ASSEMBLY_CHUNK_ELEMENTS]
            edofs=(conn[chunk_ids,:,None]*3+arange[None,None,:]).reshape(-1,24)
            rows=np.repeat(edofs,24,axis=1).ravel()
            cols=np.tile(edofs,(1,24)).ravel()
            vals=(mesh['element_fractions'][chunk_ids,None]*ke.ravel()[None,:]).ravel()
            K_chunk=coo_matrix((vals,(rows,cols)),shape=(ndof,ndof)).tocsr()
            K_chunk.sum_duplicates()
            K=K+K_chunk
            del chunk_ids,edofs,rows,cols,vals,K_chunk
    K.sum_duplicates()
    return K


def load_vector(mesh, load_N, distribution):
    x,y,z=mesh['x'],mesh['y'],mesh['z']
    conn=mesh['conn']; mat=mesh['mat']; cells=mesh['cells']
    F=np.zeros(3*len(mesh['node_xyz']),dtype=np.float64)
    # local face nodes: +Y = [2,3,6,7], -Y = [0,1,4,5]
    faces=[]
    if distribution=='one_side_full':
        faces=[(1,load_N,'positive')]
    elif distribution=='symmetric_half_each':
        faces=[(1,load_N/2,'positive'),(-1,load_N/2,'negative')]
    else:
        raise ValueError(distribution)
    patch_cells=[]
    for sign,force,side in faces:
        total_area=0.0; selected=[]
        for e,(i,j,k,m) in enumerate(cells):
            if m!=2: continue
            xc=(x[i]+x[i+1])/2; zc=(z[k]+z[k+1])/2
            if not (PATCH_X[0]-1e-8<=xc<=PATCH_X[1]+1e-8 and PATCH_Z[0]-1e-8<=zc<=PATCH_Z[1]+1e-8):
                continue
            if sign>0 and abs(y[j+1]-PATCH_Y)<1e-8:
                local=[2,3,6,7]
            elif sign<0 and abs(y[j]+PATCH_Y)<1e-8:
                local=[0,1,4,5]
            else:
                continue
            area=(x[i+1]-x[i])*(z[k+1]-z[k])
            selected.append((e,local,area))
            total_area+=area
        if not selected or total_area<=0:
            raise RuntimeError(f'No load-patch elements selected for {side} side')
        for e,local,area in selected:
            for a in local:
                node=conn[e,a]
                F[3*node]+=force*area/total_area/4.0
        patch_cells.append({'side':side,'cell_count':len(selected),'area_mm2':round(total_area,6),'force_N':force})
    if abs(F[0::3].sum()-load_N)>1e-6:
        raise RuntimeError(f'Applied load mismatch: {F[0::3].sum()} != {load_N}')
    return F,patch_cells


def solve_case(mesh,K,load_N,distribution):
    start=time.time()
    F,patch=load_vector(mesh,load_N,distribution)
    root_nodes=np.flatnonzero(np.abs(mesh['node_xyz'][:,0]-X_ROOT)<1e-8)
    fixed=np.unique((root_nodes[:,None]*3+np.arange(3)[None,:]).ravel())
    ndof=len(F)
    mask=np.ones(ndof,dtype=bool); mask[fixed]=False
    free=np.flatnonzero(mask)
    Kff=K[free][:,free].tocsr()
    rhs=F[free]
    diag=Kff.diagonal()
    if np.any(diag<=0): raise RuntimeError('Non-positive diagonal in free stiffness matrix')
    M=LinearOperator(Kff.shape,matvec=lambda v:v/diag,dtype=np.float64)
    it=[0]
    def callback(_): it[0]+=1
    uf,info=cg(Kff,rhs,M=M,rtol=CG_RTOL,atol=CG_ATOL,maxiter=CG_MAXITER,callback=callback)
    residual=float(np.linalg.norm(Kff@uf-rhs)/max(np.linalg.norm(rhs),1e-30))
    if info!=0 or residual>2e-7:
        raise RuntimeError(f'CG did not converge: info={info}, residual={residual}, iterations={it[0]}')
    u=np.zeros(ndof,dtype=np.float64);u[free]=uf
    reactions=K@u-F
    reaction_sum=float(reactions[fixed][0::3].sum())
    force_sum=float(F[0::3].sum())
    disp=np.linalg.norm(u.reshape(-1,3),axis=1)
    return u,{
      'distribution':distribution,'load_N':load_N,
      'patches':patch,'root_fixed_nodes':int(len(root_nodes)),
      'cg_iterations':it[0],'cg_iteration_limit':CG_MAXITER,'cg_rtol':CG_RTOL,'cg_atol':CG_ATOL,'relative_residual':residual,
      'applied_force_sum_N':force_sum,'root_reaction_X_N':reaction_sum,
      'force_balance_error_percent':100*abs(force_sum+reaction_sum)/max(abs(force_sum),1e-30),
      'maximum_displacement_mm':float(disp.max()),
      'maximum_displacement_node_xyz_mm':mesh['node_xyz'][int(np.argmax(disp))].tolist(),
      'solve_seconds':time.time()-start,
    }


def stress_summary(mesh,u):
    conn=mesh['conn']; mat=mesh['mat']; centres=mesh['centres']; sizes=mesh['sizes']
    ue=u[(conn[:,:,None]*3+np.arange(3)[None,None,:])].reshape(-1,24)
    rows=[]
    for part_id,part in [(1,'RHS_host'),(2,'V8_saddle'),(3,'fillet_weld_solid')]:
        part_ids=np.flatnonzero(mat==part_id)
        joint_ids=part_ids[(centres[part_ids,0]>=3.0)&(centres[part_ids,0]<=25.0)]
        joint_label='lower_toe_X3_to25_only' if part_id==3 else 'joint_region_X3_to25'
        for region,sel in [('all',part_ids),(joint_label,joint_ids)]:
            if len(sel)==0: continue
            vm_all=[]
            location_all=[]
            for gid,(hx,hy,hz) in enumerate(mesh['unique_sizes']):
                ids=sel[mesh['size_group'][sel]==gid]
                if not len(ids): continue
                ue_group=ue[ids]
                vm_gauss=[]
                for xi in GAUSS:
                    for eta in GAUSS:
                        for zeta in GAUSS:
                            B=B_matrix(float(hx),float(hy),float(hz),xi,eta,zeta)
                            strain=np.einsum('ij,nj->ni',B,ue_group,optimize=True)
                            stress=strain@D.T
                            sx,sy,sz,txy,tyz,tzx=stress.T
                            vm=np.sqrt(0.5*((sx-sy)**2+(sy-sz)**2+(sz-sx)**2)+3*(txy**2+tyz**2+tzx**2))
                            vm_gauss.append(vm)
                # maximum over gauss points per selected element
                # group-specific stack has shape (8,ne)
                vmax=np.max(np.vstack(vm_gauss),axis=0)
                vm_all.append(vmax)
                location_all.append(centres[ids])
            values=np.concatenate(vm_all) if vm_all else np.array([],dtype=float)
            locations=np.concatenate(location_all) if location_all else np.empty((0,3))
            if len(values):
                p95=float(np.percentile(values,95)); p99=float(np.percentile(values,99))
                maxidx=int(np.argmax(values))
                # Re-evaluate max location robustly by finding the element whose VM is maximum.
                maxval=float(values[maxidx])
                rows.append({'part':part,'region':region,'element_count':int(len(values)),
                             'von_mises_p95_MPa':p95,'von_mises_p99_MPa':p99,
                             'von_mises_max_gauss_MPa':maxval,
                             'von_mises_max_element_centroid_xyz_mm':locations[maxidx].tolist(),
                             'utilization_vs_S355_Fy_over_FOS2_p95':(p95/ALLOWABLE_PROXY if part_id!=3 else None),
                             'utilization_vs_S355_Fy_over_FOS2_p99':(p99/ALLOWABLE_PROXY if part_id!=3 else None),
                             'utilization_vs_S355_Fy_over_FOS2_max':(maxval/ALLOWABLE_PROXY if part_id!=3 else None)})
    return rows


def scale_if_numeric(value,scale):
    return None if value is None else value*scale


def main():
    t0=time.time()
    mesh=build_mesh()
    print('MESH_GRID',mesh['grid_shape'],'MAX_SIZE_MM',MAX_SIZE)
    print('MESH_ACTIVE_ELEMENTS',len(mesh['conn']),'NODES',len(mesh['node_xyz']),'DOFS',3*len(mesh['node_xyz']))
    print('MATERIAL_COUNTS',mesh['material_counts'])
    K=assemble(mesh)
    print('STIFFNESS_NNZ',K.nnz)
    print('WELD_GEOMETRY',{'leg_mm':WELD_LEG,'throat_mm':WELD_THROAT,'volume_mesh_mm3':mesh['weld_volume_mm3'],'counts':mesh['material_counts']})
    load_cases=[]
    results=[]
    # Each high-load solve also scales to the lower historical load because the
    # model is linear elastic and its boundary/load distribution is unchanged.
    for distribution in ['one_side_full','symmetric_half_each']:
        u,meta=solve_case(mesh,K,F_HIGH,distribution)
        stress=stress_summary(mesh,u)
        meta['stress_summary']=stress
        load_cases.append(meta)
        for load_name,load in [('base_1p229kN',F_BASE),('high_2p176kN',F_HIGH)]:
            scale=load/F_HIGH
            for row in stress:
                results.append({
                 'load_case':load_name,'distribution':distribution,
                 'part':row['part'],'region':row['region'],
                 'element_count':row['element_count'],
                 'von_mises_p95_MPa':row['von_mises_p95_MPa']*scale,
                 'von_mises_p99_MPa':row['von_mises_p99_MPa']*scale,
                 'von_mises_max_gauss_MPa':row['von_mises_max_gauss_MPa']*scale,
                 'von_mises_max_element_centroid_xyz_mm':row['von_mises_max_element_centroid_xyz_mm'],
                 'allowable_proxy_MPa':(None if row['part']=='fillet_weld_solid' else ALLOWABLE_PROXY),
                 'utilization_p95':scale_if_numeric(row['utilization_vs_S355_Fy_over_FOS2_p95'],scale),
                 'utilization_p99':scale_if_numeric(row['utilization_vs_S355_Fy_over_FOS2_p99'],scale),
                 'utilization_max':scale_if_numeric(row['utilization_vs_S355_Fy_over_FOS2_max'],scale),
                 'interpretation':('Weld-solid elastic stress only; no weld-metal allowable or code check is assigned.' if row['part']=='fillet_weld_solid' else 'Elastic S355 base-metal proxy utilization only; idealized fusion, support and load patch.')
                })
    summary={
      'schema_version':'1.0','study':'front_arm_v8_rhs_explicit_weld_fea_screen_v1',
      'status':'linear_elastic_explicit_weld_solid_screen_converged_mesh_convergence_pending',
      'method':'3D structured 8-node hexahedral continuum FEM; SciPy sparse conjugate gradient; 2x2x2 Gauss integration; triangular weld hypotenuse cells use exact cut-area fractions as a uniform-strain stiffness weighting.',
      'solver_controls':{'preconditioner':'diagonal Jacobi','assembly_chunk_elements':ASSEMBLY_CHUNK_ELEMENTS,'cg_max_iterations':CG_MAXITER,'cg_relative_tolerance':CG_RTOL,'cg_absolute_tolerance':CG_ATOL,'RHS_wall_max_element_edge_mm':min(MAX_SIZE,RHS_WALL_MAX_SIZE),'weld_max_element_edge_mm':WELD_MAX_SIZE,'weld_leg_size_mm_assumed_not_selected':WELD_LEG},
      'units':{'length':'mm','force':'N','stress':'MPa','displacement':'mm'},
      'geometry':{
       'RHS_outer_W_H_wall_mm':[76.0,88.0,4.5],
       'saddle_profile':'12 mm U-profile; 22 mm X length; side legs from Z=18 to44; crown Z=44 to56',
       'saddle_X_range_mm':[3.0,25.0],
       'interface':'Host and saddle are separate bodies; load transfers only through explicit triangular weld-solid volumes at the two three-sided C paths. No direct host/saddle tie, roof bond or bearing/friction contact is modeled.'
      },
      'mesh':{
       'max_element_edge_mm':MAX_SIZE,
       'weld_max_element_edge_mm':WELD_MAX_SIZE,
       'weld_refinement_axes_max_element_edge_mm':{'X':WELD_MAX_SIZE,'Y':WELD_MAX_SIZE,'Z':WELD_MAX_SIZE},
       'weld_refinement_scope':'All six C-weld segments and their adjacent sub-intervals are refined in X, Y and Z, including the four X sub-intervals spanning the lower toe.',
       'explicit_weld_volume_mesh_mm3':mesh['weld_volume_mm3'],
       'fractional_weld_boundary_elements':mesh['fractional_weld_elements'],
       'split_interface_policy':mesh['split_interface_policy'],
       'minimum_RHS_wall_through_thickness_elements':int(math.ceil(4.5/min(MAX_SIZE,RHS_WALL_MAX_SIZE))),
       'RHS_wall_max_element_edge_mm':min(MAX_SIZE,RHS_WALL_MAX_SIZE),
       'element_type':'8-node trilinear hexahedron (fully integrated 2x2x2)',
       'weld_boundary_representation':'Cut hexahedra at each triangular hypotenuse are weighted by the exact local cross-section area fraction; this matches the bead volume but is a sub-cell uniform-strain approximation, not a conforming tetrahedral weld mesh.',
       'grid_cells_xyz':mesh['grid_shape'],
       'active_elements':int(len(mesh['conn'])),'nodes':int(len(mesh['node_xyz'])),'degrees_of_freedom':int(3*len(mesh['node_xyz'])),
       'host_elements':int(np.sum(mesh['mat']==1)),'saddle_elements':int(np.sum(mesh['mat']==2)),'weld_elements':int(np.sum(mesh['mat']==3)),
       'stiffness_matrix_nnz':int(K.nnz),
      },
      'material':{
       'host_saddle_and_weld_elasticity':'same homogeneous isotropic steel proxy E and nu used for all three bodies; weld metal and HAZ properties are not certified or separately assigned.',
       'host_and_saddle':'same homogeneous isotropic steel proxy (grade not certified)',
       'E_MPa':E,'poisson_ratio':NU,'density_kg_m3_assumed_for_mass_elsewhere':7850,
       'yield_strength_proxy_MPa':FY_PROXY,'comparison_allowable_Fy_over_FOS':ALLOWABLE_PROXY,
       'factor_of_safety_comparator':FOS,
       'weld_metal':'explicit triangular solid geometry is modeled with parent-material elastic E/nu only; no actual filler strength, HAZ, residual stress, defects or fusion compliance is modeled'
      },
      'boundary_conditions':{
       'proximal_end_X_mm':X_ROOT,'condition':'all translations fixed at the complete X=-40 mm RHS end section',
       'distal_end_X_mm':60.0,'condition_distal':'free',
       'physical_basis':'Idealized local cantilever; actual chassis attachment stiffness and restraint are unknown.'
      },
      'weld_geometry':{
       'layout':'two independent three-sided C-shaped weld groups, one per side leg',
       'segments_per_side_mm':{'lower_toe_X':22.0,'front_return_Z':21.5,'rear_return_Z':21.5},
       'total_continuous_weld_length_mm':130.0,
       'equal_leg_size_mm_assumed_not_selected':WELD_LEG,
       'geometric_effective_throat_mm':WELD_THROAT,
       'roof_or_upper_edge_weld':'excluded; no weld access or RHS corner radius verified; no roof weld credit',
       'mesh_leg_resolution_elements_approx':WELD_LEG/WELD_MAX_SIZE,
      },
      'loads':{
       'base_N':F_BASE,'high_sensitivity_N':F_HIGH,
       'high_basis':'Legacy I1 sensitivity: mu=0.30, slope 5 deg, hypothetical 500 N lateral tip load, 2 s movement and factor 2; not measured actuator stall/limit thrust.',
       'application':'Distributed X-direction traction on 4 x4 mm patches centered X=18 mm, Z=44.5 mm on external U-saddle leg faces; no explicit M5 threads/fastener/contact are modeled.',
       'distributions':['one_side_full','symmetric_half_each'],
       'base_results':'Scaled from the same converged high-load linear elastic solutions.'
      },
      'load_case_results':load_cases,
      'stress_results':results,
      'limitations':[
       'The three-sided C weld path and 3 mm equal-leg size are candidate assumptions only; no code-selected size, filler, WPS/PQR, inspection or weld access confirmation exists.',
       'Weld solids are fused perfectly to parent solids; HAZ, residual stresses, defects, incomplete fusion, porosity, weld-metal strength and process distortion are not modeled.',
       'Direct saddle/RHS surface contact is disconnected in the model; roof bearing, friction and any top-edge weld are not credited. This may be conservative for compression but does not reproduce contact nonlinearity.',
       'The load patch is a traction surrogate for the M5 tapped region; bolt preload, thread contact, local bearing, screw bending, hole stress concentration and prying are not modeled.',
       f"The targeted mesh uses {int(math.ceil(4.5/min(MAX_SIZE,RHS_WALL_MAX_SIZE)))} elements through the 4.5 mm RHS wall and approximately {WELD_LEG/WELD_MAX_SIZE:.2f} elements across the assumed weld leg. Weld toes/returns and local shell peaks remain mesh-sensitive; explicit-weld convergence and a second-order shell/solid comparison are still required.",
       'Fully fixed proximal section and free distal end are idealized; actual RHS support and chassis stiffness are unknown.',
       'Linear elasticity excludes plasticity, local buckling, crippling, contact separation, residual stress, weld distortion, fatigue, vibration and impact.',
       'S355 is only a comparator proxy; no material certificate or actual profile dimensions/corner radii/seam position were available.',
       'The 2.176 kN action force is a historical sensitivity, not verified actuator rated, stall or stop-impact force.',
       'The triangular weld hypotenuse is represented by stiffness-scaled cut hexahedra using exact cross-section area fractions and a uniform-strain assumption; this is not a conforming tetrahedral bead mesh, and local toe stresses remain approximate.',
       'This is a numerical screening implementation, not a validated commercial solver or independent code-qualified FEA. No vehicle lifting or loaded telescope operation is authorized.'
      ],
      'decision':'Explicit weld-solid sensitivity only. It does not qualify the joint or local RHS wall; do not release for fabrication or vehicle lifting.'
    }
    OUT.write_text(json.dumps(summary,indent=2),encoding='utf-8')
    with CSV.open('w',newline='',encoding='utf-8') as f:
      w=csv.DictWriter(f,fieldnames=list(results[0].keys()));w.writeheader();w.writerows(results)
    print('STATUS',summary['status'])
    print('SOLVES',len(load_cases),'ALL_CG_CONVERGED',all(x['relative_residual']<2e-7 for x in load_cases))
    for case in load_cases:
      print('CASE',case['distribution'],'iterations',case['cg_iterations'],'residual',case['relative_residual'],'force_balance_%',case['force_balance_error_percent'],'max_disp_mm',case['maximum_displacement_mm'])
      for s in case['stress_summary']:
       print('STRESS',case['distribution'],s['part'],s['region'],'p95',round(s['von_mises_p95_MPa'],3),'p99',round(s['von_mises_p99_MPa'],3),'max',round(s['von_mises_max_gauss_MPa'],3))
    print('ELAPSED_SECONDS',round(time.time()-t0,2))
    print('REPORT',OUT)
    print('CSV',CSV)

if __name__=='__main__': main()

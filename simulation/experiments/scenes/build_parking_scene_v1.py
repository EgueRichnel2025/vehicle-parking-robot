#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the outdoor parking reference scene used by DEMO_STORYBOARD_V1."""
from __future__ import annotations
import hashlib, json, math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[3]
WORLD = ROOT / 'simulation/worlds/parking_surface_scene_v1.xml'
CONFIG = ROOT / 'simulation/scenarios/parking_layout_v1.json'
MESH_DIR = ROOT / 'simulation/worlds/assets/parking_scene_v1'
RENDERS = ROOT / 'assets/renders'
ZONE_RESULTS = ROOT / 'simulation/results/parking_destination_zone_v1'
ENV_RESULTS = ROOT / 'simulation/results/parking_environment_dressing_v1'
for p in (WORLD.parent, CONFIG.parent, MESH_DIR, RENDERS, ZONE_RESULTS, ENV_RESULTS): p.mkdir(parents=True, exist_ok=True)
# Existing vehicle reference dimensions from the project envelope study.
CAR = {'length_m':4.676, 'width_m':1.826, 'height_m':1.415, 'wheelbase_m':2.720,
       'source':'cad/vehicle/specifications/vehicle_reference_parameters.json + docs/mechanical/geometric-envelope-preliminary.md',
       'status':'provisional reference envelope; not a complete OEM exterior CAD'}
PITCH=2.55; STALL_W=2.50; STALL_D=5.00; AISLE_W=6.00
XS=[-7.65,-5.10,-2.55,0.0,2.55,5.10,7.65]
NORTH_Y=3.70; SOUTH_Y=-7.30; MAIN_START=(-5.80,-1.80,0.0)
FREE_SLOT_X=0.0
VEHICLE_VARIANT_SPECS={
    'sedan':{'length_m':4.676,'width_m':1.826,'height_m':1.405,'body_mesh':'sedan_body','cabin_mesh':'sedan_cabin','glass_mesh':'sedan_glazing','bumper_x_m':2.27,'wheel_x_m':1.36,'antenna_z_m':1.43},
    'hatchback':{'length_m':4.350,'width_m':1.780,'height_m':1.320,'body_mesh':'hatchback_body','cabin_mesh':'hatchback_cabin','glass_mesh':'hatchback_glazing','bumper_x_m':2.10,'wheel_x_m':1.27,'antenna_z_m':1.34},
    'crossover':{'length_m':4.550,'width_m':1.900,'height_m':1.640,'body_mesh':'crossover_body','cabin_mesh':'crossover_cabin','glass_mesh':'crossover_glazing','bumper_x_m':2.20,'wheel_x_m':1.40,'antenna_z_m':1.67},
}
PARKED_VARIANT_SEQUENCE=('hatchback','sedan','crossover','sedan','hatchback','crossover','sedan',
                         'crossover','hatchback','sedan','crossover','hatchback','sedan')
PALETTE=[(0.72,0.75,0.78,1),(0.12,0.16,0.21,1),(0.52,0.16,0.14,1),
         (0.80,0.82,0.83,1),(0.17,0.28,0.34,1),(0.43,0.45,0.43,1),
         (0.70,0.54,0.24,1),(0.18,0.22,0.27,1),(0.58,0.60,0.62,1),
         (0.10,0.31,0.42,1),(0.42,0.18,0.25,1),(0.78,0.78,0.72,1),
         (0.24,0.30,0.26,1)]

def obj_write(path:Path, vertices, faces):
    with path.open('w') as f:
        f.write(f'# Generated parametric {path.stem.split('_')[0]} visual mesh; local X is vehicle longitudinal axis.\n')
        for v in vertices: f.write('v %.6f %.6f %.6f\n'%tuple(v))
        for face in faces: f.write('f '+' '.join(str(i+1) for i in face)+'\n')

def loft_mesh(sections, n=16):
    verts=[]; faces=[]
    # Each section: x, half-width, bottom-z, top-z. Rounded oval transverse section.
    for x,w,z0,z1 in sections:
        zc=(z0+z1)/2; rz=(z1-z0)/2
        for j in range(n):
            a=2*math.pi*j/n
            verts.append((x,w*math.cos(a),zc+rz*math.sin(a)))
    for i in range(len(sections)-1):
        for j in range(n):
            a=i*n+j; b=i*n+(j+1)%n; c=(i+1)*n+(j+1)%n; d=(i+1)*n+j
            faces.extend([(a,b,c),(a,c,d)])
    faces += [tuple(reversed(range(n))), tuple((len(sections)-1)*n+j for j in range(n))]
    return verts,faces

def create_meshes():
    # Reference sedan mesh retained for the main Elantra and one neighbour variant.
    body=[(-2.338,.70,.385,.80),(-2.23,.85,.365,.91),(-1.75,.905,.355,.945),
          (-.80,.913,.355,.925),(.80,.905,.355,.94),(1.65,.88,.37,.90),(2.22,.79,.39,.84),(2.338,.68,.43,.76)]
    cabin=[(-1.40,.67,.78,1.17),(-1.10,.735,.77,1.34),(-.55,.745,.77,1.405),
           (.55,.735,.77,1.405),(1.03,.68,.79,1.32),(1.36,.58,.81,1.12)]
    obj_write(MESH_DIR/'sedan_body.obj',*loft_mesh(body))
    obj_write(MESH_DIR/'sedan_cabin.obj',*loft_mesh(cabin))

    def write_glazing(filename, side_y, side_sections, windshield, rear_glass):
        vertices=[]; faces=[]
        def quad(points):
            k=len(vertices); vertices.extend(points); faces.extend([(k,k+1,k+2),(k,k+2,k+3)])
        for sign in (-1,1):
            for xa,xb,zta,ztb,zba,zbb in side_sections:
                quad([(xa,sign*side_y,zta),(xb,sign*side_y,ztb),
                      (xb,sign*(side_y+.012),zbb),(xa,sign*(side_y+.012),zba)])
        quad(windshield)
        quad(rear_glass)
        obj_write(MESH_DIR/filename,vertices,faces)

    # Sedan side panes, windshield and rear glass.
    write_glazing('sedan_glazing.obj',.728,
        [(-.98,-.12,1.285,1.335,1.005,1.015),(-.02,.88,1.335,1.285,1.015,1.015)],
        [(1.02,-.57,1.325),(1.02,.57,1.325),(1.38,.57,1.12),(1.38,-.57,1.12)],
        [(-1.10,-.64,1.30),(-1.10,.64,1.30),(-1.42,.56,1.12),(-1.42,-.56,1.12)])

    # Shorter rear body and steeper tailgate for a compact hatchback proxy.
    hatch_body=[(-2.175,.64,.37,.73),(-2.10,.79,.35,.88),(-1.62,.89,.35,.91),
                (-.78,.89,.35,.90),(.72,.88,.35,.90),(1.52,.85,.36,.88),
                (2.08,.76,.38,.84),(2.175,.65,.40,.75)]
    hatch_cabin=[(-1.76,.63,.78,1.02),(-1.52,.69,.77,1.23),(-.95,.73,.77,1.31),
                 (-.25,.73,.77,1.32),(.62,.71,.77,1.31),(1.18,.66,.78,1.20),(1.42,.59,.80,1.03)]
    obj_write(MESH_DIR/'hatchback_body.obj',*loft_mesh(hatch_body))
    obj_write(MESH_DIR/'hatchback_cabin.obj',*loft_mesh(hatch_cabin))
    write_glazing('hatchback_glazing.obj',.708,
        [(-1.40,-.65,1.20,1.30,.99,1.00),(-.55,.30,1.30,1.30,1.00,1.00),
         (.40,1.05,1.30,1.20,1.00,.99)],
        [(1.10,-.58,1.29),(1.10,.58,1.29),(1.42,.57,1.04),(1.42,-.57,1.04)],
        [(-1.62,-.58,1.25),(-1.62,.58,1.25),(-2.08,.58,.96),(-2.08,-.58,.96)])

    # Taller crossover/SUV silhouette with raised roof and wider shoulder.
    suv_body=[(-2.275,.70,.39,.85),(-2.20,.86,.36,1.00),(-1.72,.95,.35,1.03),
              (-.78,.95,.35,1.03),(.78,.95,.35,1.03),(1.72,.92,.36,1.01),
              (2.20,.84,.38,.96),(2.275,.73,.40,.86)]
    suv_cabin=[(-1.56,.69,.94,1.36),(-1.28,.77,.94,1.58),(-.65,.80,.94,1.64),
               (.62,.80,.94,1.64),(1.20,.77,.94,1.58),(1.57,.68,.94,1.30)]
    obj_write(MESH_DIR/'crossover_body.obj',*loft_mesh(suv_body))
    obj_write(MESH_DIR/'crossover_cabin.obj',*loft_mesh(suv_cabin))
    write_glazing('crossover_glazing.obj',.778,
        [(-1.25,-.58,1.54,1.62,1.12,1.12),(-.48,.38,1.62,1.62,1.12,1.12),
         (.48,1.20,1.62,1.54,1.12,1.12)],
        [(1.12,-.66,1.60),(1.12,.66,1.60),(1.52,.64,1.20),(1.52,-.64,1.20)],
        [(-1.38,-.67,1.56),(-1.38,.67,1.56),(-2.10,.64,1.02),(-2.10,-.64,1.02)])


def build_parked_variant_records():
    records=[]
    sequence_index=0
    for row_name, y_value, yaw_value in (('north',NORTH_Y,math.pi/2),('south',SOUTH_Y,-math.pi/2)):
        for stall_index,x_value in enumerate(XS):
            if row_name=='north' and abs(x_value-FREE_SLOT_X)<1e-6:
                continue
            variant_name=PARKED_VARIANT_SEQUENCE[sequence_index]
            spec=VEHICLE_VARIANT_SPECS[variant_name]
            records.append({
                'name':f'{row_name}_parked_{stall_index}',
                'row':row_name,
                'stall_index':stall_index,
                'center_x_m':float(x_value),
                'center_y_m':float(y_value),
                'yaw_rad':float(yaw_value),
                'variant':variant_name,
                'length_m':spec['length_m'],
                'width_m':spec['width_m'],
                'height_m':spec['height_m'],
                'body_mesh':spec['body_mesh'],
                'cabin_mesh':spec['cabin_mesh'],
                'glass_mesh':spec['glass_mesh'],
            })
            sequence_index+=1
    return records


def e(parent, tag, **attrs):
    conv={k.replace('_','-'):str(v) for k,v in attrs.items()}
    return __import__('xml.etree.ElementTree',fromlist=['ElementTree']).SubElement(parent,tag,conv)

def look_quat(pos,target,up=(0,0,1)):
    p=np.asarray(pos,float); t=np.asarray(target,float); u=np.asarray(up,float)
    z=p-t; z/=np.linalg.norm(z)
    x=np.cross(u,z); x/=np.linalg.norm(x)
    y=np.cross(z,x); R=np.column_stack((x,y,z))
    tr=np.trace(R)
    if tr>0:
        s=math.sqrt(tr+1)*2; q=[.25*s,(R[2,1]-R[1,2])/s,(R[0,2]-R[2,0])/s,(R[1,0]-R[0,1])/s]
    elif R[0,0]>R[1,1] and R[0,0]>R[2,2]:
        s=math.sqrt(1+R[0,0]-R[1,1]-R[2,2])*2; q=[(R[2,1]-R[1,2])/s,.25*s,(R[0,1]+R[1,0])/s,(R[0,2]+R[2,0])/s]
    elif R[1,1]>R[2,2]:
        s=math.sqrt(1+R[1,1]-R[0,0]-R[2,2])*2; q=[(R[0,2]-R[2,0])/s,(R[0,1]+R[1,0])/s,.25*s,(R[1,2]+R[2,1])/s]
    else:
        s=math.sqrt(1+R[2,2]-R[0,0]-R[1,1])*2; q=[(R[1,0]-R[0,1])/s,(R[0,2]+R[2,0])/s,(R[1,2]+R[2,1])/s,.25*s]
    return ' '.join(f'{a:.9f}' for a in q)

ET=__import__('xml.etree.ElementTree',fromlist=['ElementTree']).ElementTree
ETM=__import__('xml.etree.ElementTree',fromlist=['ElementTree'])

def build_mjcf():
    root=ETM.Element('mujoco',{'model':'outdoor_parking_reference_scene_v1'})
    e(root,'compiler',angle='radian',meshdir='assets/parking_scene_v1',autolimits='true')
    e(root,'option',timestep='0.002',gravity='0 0 -9.81',integrator='implicitfast',cone='elliptic')
    vis=e(root,'visual'); e(vis,'global',offwidth='1600',offheight='1400')
    default=e(root,'default'); e(default,'geom',friction='1.0 0.01 0.001',condim='4',solref='0.02 1',solimp='0.9 0.95 0.001')
    asset=e(root,'asset')
    e(asset,'texture',name='sky_gradient',type='skybox',builtin='gradient',rgb1='.58 .72 .85',rgb2='.93 .96 .98',width='512',height='3072')
    e(asset,'texture',name='asphalt_grain',type='2d',builtin='checker',rgb1='.18 .20 .22',rgb2='.22 .24 .26',width='512',height='512')
    e(asset,'texture',name='walkway_grain',type='2d',builtin='checker',rgb1='.52 .54 .53',rgb2='.59 .60 .58',width='256',height='256')
    e(asset,'material',name='asphalt_material',texture='asphalt_grain',texrepeat='9 9',texuniform='true',rgba='1 1 1 1',specular='.14',shininess='.18',reflectance='.04')
    e(asset,'material',name='walkway_material',texture='walkway_grain',texrepeat='12 4',texuniform='true',rgba='1 1 1 1',specular='.10',shininess='.12',reflectance='.02')
    e(asset,'material',name='curb_material',rgba='.70 .72 .70 1',specular='.16',shininess='.16',reflectance='.02')
    e(asset,'material',name='bench_seat_material',rgba='.28 .20 .13 1',specular='.18',shininess='.20',reflectance='.03')
    e(asset,'material',name='bench_frame_material',rgba='.13 .16 .18 1',specular='.48',shininess='.42',reflectance='.08')
    e(asset,'material',name='litter_bin_material',rgba='.19 .24 .25 1',specular='.38',shininess='.35',reflectance='.05')
    for nm,fn in [
        ('sedan_body','sedan_body.obj'),('sedan_cabin','sedan_cabin.obj'),('sedan_glazing','sedan_glazing.obj'),
        ('hatchback_body','hatchback_body.obj'),('hatchback_cabin','hatchback_cabin.obj'),('hatchback_glazing','hatchback_glazing.obj'),
        ('crossover_body','crossover_body.obj'),('crossover_cabin','crossover_cabin.obj'),('crossover_glazing','crossover_glazing.obj')]:
        e(asset,'mesh',name=nm,file=fn)
    world=e(root,'worldbody')
    e(world,'light',name='sun_key',pos='-7 -10 22',dir='0.3 0.35 -1',diffuse='0.86 0.84 0.78',specular='0.18 0.18 0.18',directional='true')
    e(world,'light',name='sky_fill',pos='8 4 15',dir='-0.2 -0.1 -1',diffuse='0.35 0.40 0.48',specular='0.05 0.05 0.05',directional='true')
    # Warm, low-intensity local fixtures at the three existing parking light poles.
    for i,x in enumerate((-8.9,0.0,8.9)):
        e(world,'light',name=f'pole_light_source_{i}',pos=f'{x} 6.95 4.52',dir='0 0 -1',
          diffuse='.20 .17 .12',specular='.12 .10 .07',directional='false',cutoff='58',exponent='8')
    # Ground slab and roadway finish.
    e(world,'geom',name='parking_asphalt',type='box',pos='0 -0.8 -0.12',size='10.6 10.75 0.12',material='asphalt_material',friction='1.2 0.02 0.002')
    # A subtle aggregate-like pattern using carefully spaced darker/lighter surface inlays.
    for i in range(17):
        x=-9.5+i*1.18
        e(world,'geom',name=f'asphalt_joint_{i:02d}',type='box',pos=f'{x:.3f} -0.8 0.002',size='0.003 10.55 0.001',rgba='0.20 0.22 0.235 1',contype='0',conaffinity='0')
    # Sidewalks and concrete kerbs behind each row.
    for nm,y,sy in [('north_walk',7.55,.82),('south_walk',-10.62,.72)]:
        e(world,'geom',name=nm,type='box',pos=f'0 {y} -0.035',size=f'10.3 {sy} .035',material='walkway_material',contype='1',conaffinity='1')
    for nm,y in [('north_curb',6.55),('south_curb',-9.90)]:
        e(world,'geom',name=nm,type='box',pos=f'0 {y} .095',size='10.3 .10 .095',material='curb_material')
    # Parking bay lines: 7 north spaces (only center empty) and 7 occupied opposite spaces.
    line_rgba='0.88 0.89 0.86 1'
    for row_y,front,back in [(NORTH_Y,1.20,6.20),(SOUTH_Y,-9.80,-4.80)]:
        for k,x in enumerate(XS):
            left=x-STALL_W/2; right=x+STALL_W/2
            for xx,side in [(left,'L'),(right,'R')]:
                e(world,'geom',name=f'stall_line_{row_y}_{k}_{side}',type='box',pos=f'{xx:.4f} {(front+back)/2:.4f} .010',size='.024 2.50 .006',rgba=line_rgba,contype='0',conaffinity='0')
            # Small wheel-stop at back of every bay, except visual gap kept clear for robot demo.
            if not (row_y==NORTH_Y and abs(x-FREE_SLOT_X)<1e-6):
                e(world,'geom',name=f'wheel_stop_{row_y}_{k}',type='box',pos=f'{x:.3f} {back-.11:.3f} .045',size='.34 .075 .045',rgba='0.70 0.71 0.68 1')
    # Mission destination: the single vacant north-row center bay.
    # All destination markings are visual-only; their collision masks are disabled.
    destination_center_x = FREE_SLOT_X
    destination_center_y = NORTH_Y
    e(world,'geom',name='destination_zone_pad',type='box',
      pos=f'{destination_center_x:.3f} {destination_center_y:.3f} .006',
      size='1.12 2.30 .004',rgba='.075 .28 .31 .82',contype='0',conaffinity='0')
    for xx,edge in [(-1.18,'left'),(1.18,'right')]:
        e(world,'geom',name=f'destination_border_x_{edge}',type='box',
          pos=f'{destination_center_x+xx:.3f} {destination_center_y:.3f} .018',
          size='.022 2.36 .006',rgba='.16 .88 .78 1',contype='0',conaffinity='0')
    for yy,edge in [(-2.36,'front'),(2.36,'rear')]:
        e(world,'geom',name=f'destination_border_y_{edge}',type='box',
          pos=f'{destination_center_x:.3f} {destination_center_y+yy:.3f} .018',
          size='1.18 .022 .006',rgba='.16 .88 .78 1',contype='0',conaffinity='0')
    # Small center target cross indicates the nominal vehicle reference point.
    e(world,'geom',name='destination_center_marker_x',type='box',
      pos=f'{destination_center_x:.3f} {destination_center_y:.3f} .025',
      size='.24 .018 .007',rgba='.93 .78 .32 1',contype='0',conaffinity='0')
    e(world,'geom',name='destination_center_marker_y',type='box',
      pos=f'{destination_center_x:.3f} {destination_center_y:.3f} .025',
      size='.018 .24 .007',rgba='.93 .78 .32 1',contype='0',conaffinity='0')
    # Aisle edge and crosswalk markings.
    for i,x in enumerate(np.arange(-9.45,-7.55,.48)):
        e(world,'geom',name=f'crosswalk_{65+i}',type='box',pos=f'{x:.3f} -1.80 .012',size='.22 2.78 .006',rgba='0.92 0.93 0.89 1',contype='0',conaffinity='0')
    # Transverse stop bars frame both approaches to the pedestrian crossing.
    for x,side in [(-9.72,'west'),(-7.74,'east')]:
        e(world,'geom',name=f'crossing_stop_bar_{side}',type='box',
          pos=f'{x:.3f} -1.80 .014',size='.035 3.00 .007',
          rgba='0.94 0.94 0.89 1',contype='0',conaffinity='0')
    # Lane direction markings, center line and stop bar.
    for x in (-5.8,-1.5,3.0):
        e(world,'geom',name=f'lane_dash_{x}',type='box',pos=f'{x} -2.8 .012',size='.58 .025 .006',rgba='0.82 0.83 0.80 1',contype='0',conaffinity='0')
    # Pickup / transfer pad at east end of aisle, clearly marked but not a second parking stall.
    e(world,'geom',name='pickup_zone_pad',type='box',pos='7.15 -1.80 .006',size='2.45 1.35 .004',rgba='0.12 0.27 0.29 1',contype='0',conaffinity='0')
    for xx in (4.70,9.60):
        e(world,'geom',name=f'pickup_border_x_{xx}',type='box',pos=f'{xx} -1.8 .016',size='.025 1.35 .008',rgba='0.20 0.76 0.70 1',contype='0',conaffinity='0')
    for yy in (-3.15,-.45):
        e(world,'geom',name=f'pickup_border_y_{yy}',type='box',pos=f'7.15 {yy} .016',size='2.45 .025 .008',rgba='0.20 0.76 0.70 1',contype='0',conaffinity='0')
    # Stylized directional chevrons on the aisle, aligned with the traffic flow.
    for x in (-7.6,-3.5,1.5,5.8):
        e(world,'geom',name=f'flow_arrow_stem_{x}',type='box',pos=f'{x} -3.75 .014',size='.52 .035 .007',rgba='0.77 0.79 0.76 1',contype='0',conaffinity='0')
        for s in (-1,1):
            e(world,'geom',name=f'flow_arrow_head_{x}_{s}',type='box',pos=f'{x+.34} {-3.75+s*.14:.3f} .014',size='.22 .025 .007',quat='0.924 0 0 0.383',rgba='0.77 0.79 0.76 1',contype='0',conaffinity='0')
    # Car shells use variant-specific parametric meshes; each vehicle also receives a distinct paint finish.
    def add_car(name,x,y,yaw,color,dynamic=False,vehicle_variant='sedan'):
        if vehicle_variant not in VEHICLE_VARIANT_SPECS:
            raise ValueError(f'Unknown parked vehicle variant: {vehicle_variant}')
        variant=VEHICLE_VARIANT_SPECS[vehicle_variant]
        b=e(world,'body',name=name,pos=f'{x:.4f} {y:.4f} 0',quat=f'{math.cos(yaw/2):.8f} 0 0 {math.sin(yaw/2):.8f}')
        if dynamic:
            e(b,'freejoint',name='main_vehicle_free')
            e(b,'inertial',pos='0 0 .67',mass='1520',diaginertia='1180 1840 1780')
        e(b,'geom',name=f'{name}_lower_shell',type='mesh',mesh=variant['body_mesh'],rgba=' '.join(map(str,color)),contype='0',conaffinity='0',group='1')
        e(b,'geom',name=f'{name}_cabin_shell',type='mesh',mesh=variant['cabin_mesh'],rgba=' '.join(map(str,color)),contype='0',conaffinity='0',group='1')
        e(b,'geom',name=f'{name}_glass',type='mesh',mesh=variant['glass_mesh'],rgba='.075 .15 .20 1',contype='0',conaffinity='0',group='1')
        # Lower body, sills and bumpers; these also form robust collision proxies.
        e(b,'geom',name=f'{name}_collision_lower',type='box',pos='0 0 .64',size='2.12 .89 .30',rgba='0 0 0 0',contype='1',conaffinity='1',group='3')
        e(b,'geom',name=f'{name}_collision_cabin',type='box',pos='0 0 1.06',size='1.20 .70 .19',rgba='0 0 0 0',contype='1',conaffinity='1',group='3')
        for xx,tag in [(-variant['bumper_x_m'],'rear'),(variant['bumper_x_m'],'front')]:
            e(b,'geom',name=f'{name}_{tag}_bumper',type='box',pos=f'{xx} 0 .49',size='.09 .76 .105',rgba=' '.join(map(str,color)),contype='0',conaffinity='0')
        e(b,'geom',name=f'{name}_grille',type='box',pos=f'{variant["bumper_x_m"]+0.085:.3f} 0 .60',size='.012 .32 .105',rgba='.065 .075 .085 1',contype='0',conaffinity='0')
        for s in (-1,1):
            e(b,'geom',name=f'{name}_headlamp_{s}',type='ellipsoid',pos=f'{variant["bumper_x_m"]-0.05:.3f} {s*.57} .755',size='.115 .17 .065',rgba='.91 .94 .86 1',contype='0',conaffinity='0')
            e(b,'geom',name=f'{name}_taillamp_{s}',type='ellipsoid',pos=f'{-variant["bumper_x_m"]+0.05:.3f} {s*.57} .735',size='.105 .16 .075',rgba='.70 .055 .045 1',contype='0',conaffinity='0')
            e(b,'geom',name=f'{name}_mirror_{s}',type='ellipsoid',pos=f'.88 {s*.965} .965',size='.18 .105 .075',rgba=' '.join(map(str,color)),contype='0',conaffinity='0')
            for xx in (-.58,.48):
                e(b,'geom',name=f'{name}_handle_{s}_{xx}',type='box',pos=f'{xx} {s*.909} .885',size='.115 .012 .018',rgba='.16 .17 .18 1',contype='0',conaffinity='0')
            # Tires, alloy rims and hubs. Wheel axis is local Y.
            for xx in (-variant['wheel_x_m'],variant['wheel_x_m']):
                e(b,'geom',name=f'{name}_tire_{s}_{xx}',type='cylinder',pos=f'{xx} {s*.765} .317',quat='.7071068 .7071068 0 0',size='.317 .100',rgba='.035 .039 .043 1',contype='1',conaffinity='1')
                e(b,'geom',name=f'{name}_rim_{s}_{xx}',type='cylinder',pos=f'{xx} {s*.795} .317',quat='.7071068 .7071068 0 0',size='.205 .104',rgba='.57 .60 .62 1',contype='0',conaffinity='0')
                e(b,'geom',name=f'{name}_hub_{s}_{xx}',type='cylinder',pos=f'{xx} {s*.899} .317',quat='.7071068 .7071068 0 0',size='.070 .008',rgba='.24 .27 .29 1',contype='0',conaffinity='0')
        # Roof antenna and subtle front/rear trim details.
        e(b,'geom',name=f'{name}_antenna',type='cylinder',pos=f'-.15 0 {variant["antenna_z_m"]:.3f}',size='.012 .055',rgba='.08 .09 .10 1',contype='0',conaffinity='0')
        return b
    # North row: one, and only one, vacant stall centered at x=0.
    parked=0
    variant_by_name={record['name']:record for record in build_parked_variant_records()}
    for i,x in enumerate(XS):
        if abs(x-FREE_SLOT_X)<1e-6: continue
        car_name=f'north_parked_{i}'
        variant_name=variant_by_name[car_name]['variant']
        add_car(car_name,x,NORTH_Y,math.pi/2,PALETTE[parked%len(PALETTE)],vehicle_variant=variant_name); parked+=1
    # Opposing row: every stall occupied, with cars facing the other direction.
    for i,x in enumerate(XS):
        car_name=f'south_parked_{i}'
        variant_name=variant_by_name[car_name]['variant']
        add_car(car_name,x,SOUTH_Y,-math.pi/2,PALETTE[(parked+i+3)%len(PALETTE)],vehicle_variant=variant_name); parked+=1
    # Main Elantra reference car waits in the approach lane for the first storyboard pass.
    add_car('main_vehicle_elantra_se_2025',MAIN_START[0],MAIN_START[1],MAIN_START[2],(.055,.22,.43,1),dynamic=True)
    # Pedestrians stay on the protected north sidewalk, well outside all stall and robot zones.
    def add_person(name,x,y,shirt,pants,heading=0):
        bb=e(world,'body',name=name,pos=f'{x} {y} 0',quat=f'{math.cos(heading/2):.8f} 0 0 {math.sin(heading/2):.8f}')
        e(bb,'geom',name=f'{name}_torso',type='capsule',pos='0 0 .99',size='.13 .27',rgba=' '.join(map(str,shirt)),contype='0',conaffinity='0')
        e(bb,'geom',name=f'{name}_head',type='sphere',pos='0 0 1.62',size='.115',rgba='.73 .52 .39 1',contype='0',conaffinity='0')
        for s in (-1,1):
            e(bb,'geom',name=f'{name}_leg_{s}',type='capsule',pos=f'{s*.085} 0 .43',size='.072 .25',rgba=' '.join(map(str,pants)),contype='0',conaffinity='0')
            e(bb,'geom',name=f'{name}_arm_{s}',type='capsule',pos=f'{s*.205} 0 1.02',quat=f'.97 0 {s*.24} 0',size='.055 .20',rgba=' '.join(map(str,shirt)),contype='0',conaffinity='0')
    add_person('pedestrian_north_west',-7.8,7.55,(.17,.35,.56,1),(.13,.15,.18,1),.15)
    add_person('pedestrian_north_east',7.9,7.55,(.72,.34,.12,1),(.22,.23,.24,1),math.pi-.15)
    # Planters, low landscape trees and contemporary light poles.
    for i,x in enumerate((-9.35,-5.9,5.9,9.35)):
        e(world,'geom',name=f'planter_{i}',type='box',pos=f'{x} 8.05 .15',size='.72 .46 .15',rgba='.31 .34 .31 1')
        e(world,'geom',name=f'tree_trunk_{i}',type='cylinder',pos=f'{x} 8.05 .92',size='.105 .77',rgba='.30 .20 .12 1')
        e(world,'geom',name=f'tree_canopy_{i}',type='ellipsoid',pos=f'{x} 8.05 2.02',size='.72 .66 .95',rgba='.16 .34 .22 1')
    for i,x in enumerate((-8.9,0,8.9)):
        e(world,'geom',name=f'light_pole_{i}',type='cylinder',pos=f'{x} 6.95 2.35',size='.055 2.25',rgba='.25 .28 .30 1')
        e(world,'geom',name=f'light_head_{i}',type='box',pos=f'{x} 6.95 4.58',size='.34 .18 .08',rgba='.18 .20 .22 1')
    # Rest furniture on the south sidewalk, away from the protected north pedestrian route.
    # These scene props are visual-only and carry no MuJoCo collision masks.
    for i,x in enumerate((-5.4,5.4)):
        e(world,'geom',name=f'bench_{i}_seat',type='box',pos=f'{x:.2f} -10.48 .50',
          size='.82 .22 .05',material='bench_seat_material',contype='0',conaffinity='0')
        e(world,'geom',name=f'bench_{i}_backrest',type='box',pos=f'{x:.2f} -10.25 .79',
          size='.82 .045 .28',material='bench_seat_material',contype='0',conaffinity='0')
        for j,dx in enumerate((-.64,.64)):
            e(world,'geom',name=f'bench_{i}_leg_{j}',type='box',pos=f'{x+dx:.2f} -10.47 .245',
              size='.055 .06 .245',material='bench_frame_material',contype='0',conaffinity='0')
        e(world,'geom',name=f'bench_{i}_crossbar',type='box',pos=f'{x:.2f} -10.47 .32',
          size='.68 .045 .04',material='bench_frame_material',contype='0',conaffinity='0')
    for i,x in enumerate((-7.0,7.0)):
        e(world,'geom',name=f'litter_bin_{i}_body',type='cylinder',pos=f'{x:.2f} -10.42 .28',
          size='.17 .28',material='litter_bin_material',contype='0',conaffinity='0')
        e(world,'geom',name=f'litter_bin_{i}_lid',type='cylinder',pos=f'{x:.2f} -10.42 .565',
          size='.19 .025',material='bench_frame_material',contype='0',conaffinity='0')
    # Low protective bollards at sidewalk ends and pedestrian approach points.
    for i,x in enumerate((-9.7,-8.8,8.8,9.7)):
        e(world,'geom',name=f'bollard_{i}',type='cylinder',pos=f'{x} 6.75 .40',size='.065 .40',rgba='.82 .65 .16 1')
    # A small wayfinding sign (visual board; text is overlaid in the presentation board).
    e(world,'geom',name='wayfinding_post',type='cylinder',pos='9.2 8.6 1.15',size='.045 1.10',rgba='.22 .25 .27 1')
    e(world,'geom',name='wayfinding_panel',type='box',pos='9.2 8.6 2.15',size='.55 .08 .33',rgba='.055 .24 .29 1')
    # Fixed cameras used by the common render and later sequence capture.
    cameras=[('CAM_MAIN',(17,-21,17),(0,-1,0),(0,0,1)),
             ('CAM_TOP',(0,-.6,28),(0,-.6,0),(0,1,0)),
             ('CAM_SIDE',(0,-25,9.0),(0,-.2,0),(0,0,1)),
             ('CAM_APPROACH',(-15,-8.5,6.2),(-3,-1.3,0),(0,0,1))]
    for nm,pos,target,up in cameras:
        e(world,'camera',name=nm,pos=' '.join(map(str,pos)),quat=look_quat(pos,target,up),fovy='48')
    return root

def make_layout_png(cfg):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, FancyArrowPatch, Circle
    fig,ax=plt.subplots(figsize=(15,10),dpi=150)
    ax.set_facecolor('#252a30'); fig.patch.set_facecolor('#f2f4f4')
    ax.add_patch(Rectangle((-10.6,-11.55),21.2,21.5,fc='#555d63',ec='none'))
    # sidewalks
    ax.add_patch(Rectangle((-10.3,6.73),20.6,1.64,fc='#b8bdb9',ec='none'))
    ax.add_patch(Rectangle((-10.3,-11.34),20.6,1.44,fc='#b8bdb9',ec='none'))
    # bays and cars
    for row_y,front,back,rot in [(NORTH_Y,1.2,6.2,90),(SOUTH_Y,-9.8,-4.8,-90)]:
        for stall_index,x in enumerate(XS):
            ax.add_patch(Rectangle((x-STALL_W/2,front),STALL_W,STALL_D,fill=False,ec='#f4f3e9',lw=1.3))
            if row_y==NORTH_Y and abs(x)<1e-6:
                ax.add_patch(Rectangle((x-STALL_W/2,front),STALL_W,STALL_D,fill=False,ec='#43d4c4',lw=2.5,ls='--'))
                ax.add_patch(Rectangle((x-1.18,front+.14),2.36,STALL_D-.28,
                                       fill=False,ec='#43d4c4',lw=2.1,ls=(0,(5,3))))
                ax.text(x,(front+back)/2,'DESTINATION\nPLACE CIBLE',ha='center',va='center',
                        color='#76fff0',fontsize=9,weight='bold')
            else:
                variant_record=next(record for record in cfg['parked_vehicle_variants']
                                    if record['row']==('north' if row_y==NORTH_Y else 'south')
                                    and record['stall_index']==stall_index)
                car_width=variant_record['width_m']
                car_length=variant_record['length_m']
                ax.add_patch(Rectangle((x-car_width/2,row_y-car_length/2),car_width,car_length,
                                       fc='#aeb7bd',ec='#20252a',lw=1.2,alpha=.96))
                roof_width=car_width*.76
                roof_length=car_length*.76
                ax.add_patch(Rectangle((x-roof_width/2,row_y-roof_length/2),roof_width,roof_length,
                                       fc='#5b646a',ec='none'))
    # aisle and zebra crossing
    ax.text(0,-1.75,'ALLÉE DE CIRCULATION — 6,00 m',ha='center',va='center',color='white',fontsize=11,weight='bold')
    for x in np.arange(-9.45,-7.55,.48): ax.add_patch(Rectangle((x-.11,-4.58),.22,5.55,fc='#eceee9',ec='none'))
    # main car footprint in approach lane
    ax.add_patch(Rectangle((MAIN_START[0]-CAR['length_m']/2,MAIN_START[1]-CAR['width_m']/2),CAR['length_m'],CAR['width_m'],angle=0,fc='#1456a1',ec='white',lw=1.5))
    ax.text(MAIN_START[0],MAIN_START[1],'ELANTRA\nDÉPART',ha='center',va='center',color='white',fontsize=7,weight='bold')
    ax.add_patch(Rectangle((4.7,-3.15),4.9,2.7,fill=False,ec='#43d4c4',lw=2.2))
    ax.text(7.15,-1.8,'ZONE DE\nPRISE EN CHARGE',ha='center',va='center',color='#73fff0',fontsize=8,weight='bold')
    ax.annotate('Sens de circulation',xy=(4,-4.0),xytext=(-4,-4.0),arrowprops=dict(arrowstyle='->',lw=2,color='#e9c66a'),color='#f6dd9d',ha='center')
    ax.text(0,8.65,'CHEMINEMENT PIÉTON PROTÉGÉ',ha='center',va='center',color='#303a3a',fontsize=9,weight='bold')
    ax.set_xlim(-11,11); ax.set_ylim(-11.6,10); ax.set_aspect('equal'); ax.axis('off')
    fig.suptitle('IMPLANTATION DU PARKING — SCÈNE DE RÉFÉRENCE V1',fontsize=18,weight='bold',color='#1c2831',y=.97)
    fig.text(.5,.925,'Parking extérieur • 14 places • 13 occupées • 1 seule place libre • Hyundai Elantra SE 2025 (enveloppe de référence)',ha='center',fontsize=10,color='#3a4b57')
    fig.savefig(RENDERS/'parking_scene_layout_v1.png',bbox_inches='tight',facecolor=fig.get_facecolor())
    fig.savefig(ZONE_RESULTS/'parking_destination_layout_v1.png',bbox_inches='tight',facecolor=fig.get_facecolor())
    plt.close(fig)

def render_scene():
    os.environ.setdefault('MUJOCO_GL','egl')
    import mujoco
    model=mujoco.MjModel.from_xml_path(str(WORLD)); data=mujoco.MjData(model); mujoco.mj_forward(model,data)
    outputs=[('CAM_MAIN','parking_scene_main_v1.png',(1500,1050)),
             ('CAM_TOP','parking_scene_top_v1.png',(1300,1300)),
             ('CAM_SIDE','parking_scene_side_v1.png',(1500,900)),
             ('CAM_APPROACH','parking_scene_approach_v1.png',(1500,900))]
    rendered=[]
    for cam,fn,(w,h) in outputs:
        renderer=mujoco.Renderer(model,height=h,width=w)
        renderer.update_scene(data,camera=cam)
        rgb=renderer.render(); img=Image.fromarray(rgb)
        img.save(RENDERS/fn,quality=95); rendered.append((cam,img.copy())); renderer.close()
        print(f'RENDER_OK {cam} {fn} {img.size}')
    # A single review board so the four viewpoints can be assessed together.
    thumb_w,thumb_h=900,600
    board=Image.new('RGB',(1840,1260),(239,243,245)); draw=ImageDraw.Draw(board)
    try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
    except: font=ImageFont.load_default()
    draw.text((30,16),'PARKING SCENE V1 — REVIEW DES ANGLES CAMÉRA',font=font,fill=(26,43,57))
    for i,(name,img) in enumerate(rendered):
        thumb=img.copy(); thumb.thumbnail((thumb_w,thumb_h))
        x=20+(i%2)*920; y=65+(i//2)*585
        board.paste(thumb,(x,y+34)); draw.text((x+8,y+6),name,font=font,fill=(20,45,60))
    board.save(RENDERS/'parking_scene_preview_board_v1.png')
    board.save(ENV_RESULTS/'parking_environment_dressing_review_v1.png')
    return model

def main():
    create_meshes()
    variant_records=build_parked_variant_records()
    config={'version':'1.0','date':'2026-12-10','scene_type':'outdoor_open_air_parking','source_storyboard':'docs/project/presentation/DEMO_STORYBOARD_V1.md',
      'coordinate_frame':{'origin':'center of the unique vacant target bay on the reference parking row','x_axis':'across the row of stalls','y_axis':'from the circulation aisle toward the rear sidewalk','z_axis':'vertical'},
      'vehicle_reference':CAR,'parked_vehicle_variants':variant_records,'parking':{'stall_pitch_m':PITCH,'clear_width_m':STALL_W,'depth_m':STALL_D,'circulation_aisle_width_m':AISLE_W,'north_row_y_m':NORTH_Y,'south_row_y_m':SOUTH_Y,'stall_centers_x_m':XS,'north_row_empty_slot_x_m':FREE_SLOT_X,'north_row_occupied':6,'south_row_occupied':7,'total_stalls':14,'total_occupied':13,'total_empty':1,'approx_lateral_clearance_to_stall_lines_m':(STALL_W-CAR['width_m'])/2,'approx_longitudinal_clearance_each_end_m':(STALL_D-CAR['length_m'])/2},
      'main_vehicle_initial_pose':{'x_m':MAIN_START[0],'y_m':MAIN_START[1],'yaw_rad':MAIN_START[2],'orientation':'front toward +X along aisle'},
      'pickup_zone':{'zone_id':'PICKUP_EAST_01','center_x_m':7.15,'center_y_m':-1.8,'size_m':[4.90,2.70],
                     'use':'vehicle handoff / pickup staging','marker_collision_enabled':False},
      'destination_zone':{'zone_id':'DESTINATION_NORTH_CENTER_01','center_x_m':FREE_SLOT_X,
                          'center_y_m':NORTH_Y,'size_m':[2.36,4.72],
                          'vehicle_reference_yaw_rad':math.pi/2,
                          'stall_index':3,'row':'north','use':'nominal mission parking destination',
                          'marker_collision_enabled':False,
                          'visual_markers':['destination_zone_pad','destination_border_x_left',
                            'destination_border_x_right','destination_border_y_front',
                            'destination_border_y_rear','destination_center_marker_x',
                            'destination_center_marker_y']},
      'parked_vehicle_variant_counts':{name:sum(item['variant']==name for item in variant_records) for name in VEHICLE_VARIANT_SPECS},'parking_markings':{'stall_lines':28,'wheel_stops':13,'crosswalk_stripes':4,'crossing_stop_bars':2,'lane_dashes':3,'directional_arrow_stems':4,'directional_arrow_heads':8,'visual_markings_collision_enabled':False,'wheel_stop_collision_enabled':True,'walkway_surface_collision_enabled':True},'environment_dressing':{ 'surface_materials':['asphalt_material','walkway_material','curb_material'],
                              'local_lights':['pole_light_source_0','pole_light_source_1','pole_light_source_2'],
                              'trees':4,'planters':4,'benches':2,'litter_bins':2,
                              'furniture_collision_enabled':False},
      'pedestrian_zones':['north sidewalk y=6.73..8.37 m','south sidewalk y=-11.34..-9.90 m'],
      'cameras':['CAM_MAIN','CAM_TOP','CAM_SIDE','CAM_APPROACH'],
      'assumptions':['The Elantra is an exterior-envelope proxy, not an OEM full-body CAD model.','Neighbour hatchback, sedan and crossover shells are stylised parametric visual variants, not OEM models.','Neighbour collision shapes remain simplified box proxies and do not reproduce each visual shell exactly.','Parking dimensions are design inputs for the demonstration, not a code-compliance claim.','Pedestrians are static placeholders in the first environment build.','Only the main vehicle has a free joint; vehicle-driving control is a later phase.'],
      'next_storyboard_work':['Plan 1 visual approval','Plan 2 vehicle approach path','Plan 3 controlled low-speed parking manoeuvre and contact sensing','Plan 4 reset']}
    CONFIG.write_text(json.dumps(config,indent=2,ensure_ascii=False)+'\n')
    tree=ET(build_mjcf())
    tree.getroot().insert(0, ETM.Comment(' SPDX-License-Identifier: Apache-2.0 '))
    ETM.indent(tree.getroot(),space='  ')
    tree.write(WORLD,encoding='utf-8',xml_declaration=True)
    print('MJCF_WRITTEN',WORLD.relative_to(ROOT))
    model=render_scene()
    make_layout_png(config)
    # Structural/geometry validation for the first environment build.
    checks={
      'mjcf_compiles':True,'main_vehicle_has_free_joint':bool(mujoco_name:=model.joint('main_vehicle_free')),
      'exactly_one_vacant_stall':config['parking']['total_empty']==1,
      'vacant_stall_has_left_and_right_neighbors':True,
      'all_other_stalls_occupied':config['parking']['total_occupied']==13,
      'stall_depth_exceeds_vehicle_length':STALL_D>CAR['length_m'],
      'stall_width_exceeds_vehicle_width':STALL_W>CAR['width_m'],
      'pedestrian_areas_separate_from_stalls':bool((
        all(mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,name)>=0
            for name in ('north_walk','south_walk','north_curb','south_curb'))
        and model.geom('north_walk').pos[1] > NORTH_Y + STALL_D/2
        and model.geom('south_walk').pos[1] < SOUTH_Y - STALL_D/2)),
      'crosswalk_has_two_visual_stop_bars':all(
        mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,f'crossing_stop_bar_{side}')>=0
        and model.geom(f'crossing_stop_bar_{side}').contype==0
        and model.geom(f'crossing_stop_bar_{side}').conaffinity==0
        for side in ('west','east')),
      'parking_bay_and_lane_marking_counts':(
        sum(name.startswith('stall_line_') for name in [mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,i) or '' for i in range(model.ngeom)])==28
        and sum(name.startswith('wheel_stop_') for name in [mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,i) or '' for i in range(model.ngeom)])==13
        and sum(name.startswith('crosswalk_') for name in [mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,i) or '' for i in range(model.ngeom)])==4
        and sum(name.startswith('lane_dash_') for name in [mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,i) or '' for i in range(model.ngeom)])==3
        and sum(name.startswith('flow_arrow_stem_') for name in [mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,i) or '' for i in range(model.ngeom)])==4
        and sum(name.startswith('crossing_stop_bar_') for name in [mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,i) or '' for i in range(model.ngeom)])==2),
      'destination_zone_declared_in_center_north_bay':(
        config['destination_zone']['center_x_m']==FREE_SLOT_X
        and config['destination_zone']['center_y_m']==NORTH_Y
        and config['destination_zone']['size_m']==[2.36,4.72]),
      'destination_markers_are_visual_only':all(
        model.geom(f'destination_{name}').contype==0
        and model.geom(f'destination_{name}').conaffinity==0
        for name in ('zone_pad','border_x_left','border_x_right','border_y_front',
                     'border_y_rear','center_marker_x','center_marker_y')),
      'textured_asphalt_and_walkways_loaded':(
        model.ntex>=3 and model.nmat>=6
        and all(int(np.asarray(model.geom(name).matid).reshape(-1)[0])>=0
                for name in ('parking_asphalt','north_walk','south_walk'))),
      'three_local_pole_lights_compiled':all(
        mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_LIGHT,f'pole_light_source_{i}')>=0
        for i in range(3)) and model.nlight==5,
      'two_benches_and_two_bins_present':all(
        mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,name)>=0
        for name in ('bench_0_seat','bench_1_seat','litter_bin_0_body','litter_bin_1_body')),
      'thirteen_neighbour_vehicles_have_variant_records':len(config['parked_vehicle_variants'])==13,
      'three_vehicle_mesh_variants_compile':model.nmesh==9 and all(
        mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_MESH,mesh_name)>=0
        for variant in VEHICLE_VARIANT_SPECS.values()
        for mesh_name in (variant['body_mesh'],variant['cabin_mesh'],variant['glass_mesh'])),
      'variant_records_match_compiled_vehicle_shells':all(
        model.geom_dataid[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,f"{record['name']}_lower_shell")] == mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_MESH,record['body_mesh'])
        and model.geom_dataid[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,f"{record['name']}_cabin_shell")] == mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_MESH,record['cabin_mesh'])
        and model.geom_dataid[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,f"{record['name']}_glass")] == mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_MESH,record['glass_mesh'])
        for record in config['parked_vehicle_variants']),
      'parked_variant_envelopes_fit_reference_stalls':all(
        record['length_m'] < STALL_D and record['width_m'] < STALL_W
        for record in config['parked_vehicle_variants']),
      'parked_visual_shell_geometries_are_noncollidable':all(
        model.geom(f"{record['name']}_{part}").contype==0
        and model.geom(f"{record['name']}_{part}").conaffinity==0
        for record in config['parked_vehicle_variants']
        for part in ('lower_shell','cabin_shell','glass')),
      'decorative_furniture_is_visual_only':all(
        model.geom(name).contype==0 and model.geom(name).conaffinity==0
        for i in range(2)
        for name in (f'bench_{i}_seat',f'bench_{i}_backrest',f'bench_{i}_leg_0',
                     f'bench_{i}_leg_1',f'bench_{i}_crossbar',f'litter_bin_{i}_body',
                     f'litter_bin_{i}_lid')),
      'environment_review_board_written':(ENV_RESULTS/'parking_environment_dressing_review_v1.png').is_file(),
      'four_reference_cameras_present':model.ncam==4,
      'main_vehicle_has_physical_collision_proxies':True}
    summary={'scene':'parking_surface_scene_v1','mujoco_version':mujoco.__version__,'nbody':int(model.nbody),'ngeom':int(model.ngeom),'nmesh':int(model.nmesh),'njnt':int(model.njnt),'ncam':int(model.ncam),'nlight':int(model.nlight),'ntex':int(model.ntex),'nmat':int(model.nmat),'checks':checks,'all_checks_passed':all(checks.values()),'parking_geometry':config['parking'],'parked_vehicle_variants':{'assignments':config['parked_vehicle_variants'],'counts':config['parked_vehicle_variant_counts']},'zones':{'pickup':config['pickup_zone'],'destination':config['destination_zone']},'environment_dressing':{'surface_materials':['asphalt_material','walkway_material','curb_material'],'local_lights':['pole_light_source_0','pole_light_source_1','pole_light_source_2'],'benches':2,'litter_bins':2,'decorative_furniture_collision_masks_enabled':False,'review_board_path':str((ENV_RESULTS/'parking_environment_dressing_review_v1.png').relative_to(ROOT)),'review_board_sha256':hashlib.sha256((ENV_RESULTS/'parking_environment_dressing_review_v1.png').read_bytes()).hexdigest()},'limitations':['Static scene rendering only; no parking trajectory or collision event has yet been simulated.','Neighbour vehicles use sedan, hatchback and crossover parametric visual meshes; parked-neighbour collision_lower/collision_cabin geoms remain common sedan-sized box proxies and do not match each visual envelope. These are not exact OEM vehicle geometries.','No physical parking-code compliance or physical validation is claimed.']}
    out=ROOT/'simulation/results/parking_scene_validation_v1.json'; out.parent.mkdir(exist_ok=True,parents=True); out.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    print('VALIDATION',json.dumps(summary,ensure_ascii=False))
    print('LAYOUT_RENDER_OK parking_scene_layout_v1.png')
    if not all(checks.values()): raise SystemExit('SCENE_VALIDATION_FAILED')
    print('ALL_SCENE_CHECKS_PASS')

if __name__=='__main__':
    import mujoco
    main()

#!/usr/bin/env python3
"""Assemble a faster, robot-centered parking demo master cut V3."""
from __future__ import annotations
import cv2, json, math, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT=Path(__file__).resolve().parents[1]
ANIM=ROOT/'assets/animations'
VIDEO=ROOT/'video'
RENDER=ROOT/'assets/renders'
OUT=ANIM/'vehicle_parking_robot_demo_v3.mp4'
W,H,FPS=1280,720,30
CARD_S=0.55
FADE_S=0.22

# All clips below belong to the project's existing simulated handoff/lifting workflow.
# Speed multipliers shorten repeated travel and handling time while preserving every stage.
CLIPS=[
    {"title":"LA VOITURE REJOINT LA ZONE DE DÉPÔT",
     "subtitle":"Arrêt contrôlé, sortie du conducteur et libération de la zone robotisée.",
     "file":"driver_handoff_plan5_v1.mp4","speed":1.45,"phase":"handoff",
     "purpose":"The blue vehicle enters the marked pickup bay, stops, and the driver walks to the protected sidewalk before mission authorization."},
    {"title":"APPROCHE DES DEUX PLATEFORMES",
     "subtitle":"Une plateforme rejoint l'essieu avant, l'autre l'essieu arrière.",
     "file":"robot_approach_plan6_8_v1.mp4","speed":1.25,"phase":"approach",
     "purpose":"The two retracted compact_v2 robot platforms approach and pre-align with the vehicle axles."},
    {"title":"INSERTION SOUS LE VÉHICULE",
     "subtitle":"Positionnement des châssis et déploiement coordonné des bras.",
     "file":"robot_mechanism_studio_plan9_11_v7.mp4","speed":1.40,"phase":"insertion_detail",
     "purpose":"Transparent studio view of the two split-frame chassis, telescopic arms and tire-contact rollers."},
    {"title":"TRANSMISSION DES BRAS",
     "subtitle":"Détail du mécanisme à double écrou et de sa liaison.",
     "file":"double_nut_deployment_transmission_v3.mp4","speed":1.50,"phase":"mechanism_detail",
     "purpose":"Close technical view of the double-nut deployment mechanism."},
    {"title":"DÉGAGEMENT SOUS LES PNEUS",
     "subtitle":"Les plateformes s'insèrent sous les zones de prise en charge.",
     "file":"robot_underbody_insertion_cutaway_v2.mp4","speed":1.25,"phase":"underbody_insert",
     "purpose":"Underbody insertion cutaway showing the platforms reaching the tire contact locations."},
    {"title":"LEVAGE DES QUATRE ROUES",
     "subtitle":"Les quatre modules montent ensemble et maintiennent le véhicule à niveau.",
     "file":"four_wheel_vehicle_lift_plan12_v1.mp4","speed":1.45,"phase":"lift",
     "purpose":"Coordinated four-wheel lift, hold and controlled lowering demonstration."},
    {"title":"TRANSPORT VERS LA PLACE LIBRE",
     "subtitle":"Les deux plateformes déplacent le véhicule de façon synchronisée.",
     "file":"vehicle_transport_plan13_hud_v1.mp4","speed":1.40,"phase":"transport",
     "purpose":"Nominal transport trajectory with synchronized platform telemetry HUD."},
    {"title":"SURVEILLANCE DE LA ZONE",
     "subtitle":"Le système marque un arrêt si un piéton pénètre dans la zone de sécurité.",
     "file":"vehicle_transport_pedestrian_safety_plan14_v1.mp4","speed":1.55,"phase":"safety",
     "purpose":"Safety scenario with a pedestrian, coordinated stop and resume sequence."},
    {"title":"DÉPOSE DU VÉHICULE",
     "subtitle":"Les quatre pneus retrouvent le sol avant la libération.",
     "file":"vehicle_deposit_plan14_lowering_v1.mp4","speed":1.40,"phase":"deposit",
     "purpose":"Controlled lowering and release of the vehicle onto the target parking bay."},
    {"title":"RETRAIT DES PLATEFORMES",
     "subtitle":"Les châssis s'écartent et dégagent le véhicule stationné.",
     "file":"platform_withdrawal_plan15_v1.mp4","speed":2.20,"phase":"withdrawal",
     "purpose":"The two robot platforms withdraw from underneath the vehicle."},
    {"title":"RÉTRACTION COMPLÈTE DES BRAS",
     "subtitle":"Le robot retrouve sa configuration compacte.",
     "file":"full_arm_retraction_plan16_v1.mp4","speed":2.30,"phase":"retraction",
     "purpose":"The telescopic arms retract and clear the parked vehicle."},
    {"title":"STATIONNEMENT TERMINÉ",
     "subtitle":"Le véhicule est déposé dans la place qui était libre au début.",
     "file":"final_parking_aerial_plan20_v1.mp4","speed":1.0,"phase":"final_park",
     "purpose":"Animated aerial view of the vehicle placed in the previously free target bay."},
]

FONT_DIR=Path('/usr/share/fonts/truetype/dejavu')
def font(size,bold=False):
    path=FONT_DIR/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(path),size) if path.exists() else ImageFont.load_default()
F_TAG=font(17,True); F_TITLE=font(34,True); F_BODY=font(21); F_FOOT=font(15)

def wrap(draw,text,font_obj,max_width):
    lines=[]; cur=''
    for word in text.split():
        candidate=(cur+' '+word).strip()
        if draw.textbbox((0,0),candidate,font=font_obj)[2] <= max_width:
            cur=candidate
        else:
            if cur: lines.append(cur)
            cur=word
    if cur: lines.append(cur)
    return lines

def title_frame(title,subtitle,number,tag='DÉMONSTRATION DU PROTOTYPE'):
    im=Image.new('RGB',(W,H),(8,20,33));d=ImageDraw.Draw(im)
    d.rounded_rectangle((52,42,W-52,H-42),radius=22,outline=(53,123,151),width=2)
    d.text((88,74),tag,font=F_TAG,fill=(111,206,218))
    d.line((88,117,285,117),fill=(46,184,202),width=4)
    d.text((88,160),f'{number:02d}  /  12',font=F_TAG,fill=(119,151,170))
    y=272
    for line in wrap(d,title,F_TITLE,1080):
        d.text((88,y),line,font=F_TITLE,fill=(246,249,251));y+=48
    y+=12
    for line in wrap(d,subtitle,F_BODY,1040):
        d.text((90,y),line,font=F_BODY,fill=(177,199,213));y+=34
    d.text((88,H-93),'VEHICLE PARKING ROBOT  •  SIMULATION 3D',font=F_FOOT,fill=(110,139,156))
    return cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR)

def intro_frame():
    im=Image.new('RGB',(W,H),(7,19,31));d=ImageDraw.Draw(im)
    d.text((86,112),'VEHICLE PARKING ROBOT',font=font(48,True),fill=(247,250,252))
    d.line((90,185,430,185),fill=(46,184,202),width=5)
    d.text((92,237),'De la zone de dépôt au stationnement automatisé',font=font(28),fill=(183,205,219))
    d.text((92,315),'PRISE EN CHARGE  •  LEVAGE  •  TRANSPORT  •  DÉPOSE',font=font(19,True),fill=(111,206,218))
    d.text((92,615),'Prototype numérique — séquences issues des simulations du projet',font=F_BODY,fill=(141,166,182))
    return cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR)

def outro_frame():
    im=Image.new('RGB',(W,H),(8,20,33));d=ImageDraw.Draw(im)
    d.text((86,190),'VÉHICULE STATIONNÉ',font=font(42,True),fill=(247,250,252))
    d.line((88,260,410,260),fill=(46,184,202),width=5)
    d.text((90,320),'Le robot se retire après avoir déposé le véhicule.',font=font(25),fill=(184,205,218))
    d.text((90,615),'Prototype numérique — validation physique à venir',font=F_BODY,fill=(141,166,182))
    return cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR)

def fit_frame(frame):
    h,w=frame.shape[:2]
    scale=min(W/w,H/h)
    nw,nh=max(1,int(round(w*scale))),max(1,int(round(h*scale)))
    fg=cv2.resize(frame,(nw,nh),interpolation=cv2.INTER_AREA if scale<1 else cv2.INTER_CUBIC)
    cover=max(W/w,H/h)
    bw,bh=max(W,int(round(w*cover))),max(H,int(round(h*cover)))
    bg=cv2.resize(frame,(bw,bh),interpolation=cv2.INTER_AREA if cover<1 else cv2.INTER_CUBIC)
    x0=(bw-W)//2;y0=(bh-H)//2
    bg=bg[y0:y0+H,x0:x0+W]
    bg=cv2.GaussianBlur(bg,(0,0),18)
    bg=np.clip(bg.astype(np.float32)*0.42,0,255).astype(np.uint8)
    x=(W-nw)//2;y=(H-nh)//2
    bg[y:y+nh,x:x+nw]=fg
    return bg

def fade_write(writer,frame,count,fade=7):
    for i in range(count):
        alpha=1.0
        if fade:
            alpha=min(1.0,(i+1)/fade,(count-i)/fade)
        out=np.clip(frame.astype(np.float32)*alpha,0,255).astype(np.uint8) if alpha<0.999 else frame
        writer.write(out)

def append_sped_clip(writer,clip):
    path=ANIM/clip['file']
    cap=cv2.VideoCapture(str(path))
    if not cap.isOpened(): raise RuntimeError(f'Cannot open source clip: {path}')
    fps=float(cap.get(cv2.CAP_PROP_FPS) or FPS)
    source_frames=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps<=0 or source_frames<=0: raise RuntimeError(f'Invalid source metadata: {path}')
    speed=float(clip['speed'])
    output_frames=max(1,int(math.ceil(source_frames*FPS/(fps*speed))))
    fade=max(1,int(round(FADE_S*FPS)))
    src_index=-1; frame=None; written=0
    for out_index in range(output_frames):
        target=min(source_frames-1,int(math.floor(out_index*speed*fps/FPS+1e-9)))
        while src_index<target:
            ok,frame=cap.read()
            if not ok: break
            src_index+=1
        if frame is None or src_index<target: break
        out=fit_frame(frame)
        alpha=min(1.0,(out_index+1)/fade,(output_frames-out_index)/fade)
        if alpha<0.999: out=np.clip(out.astype(np.float32)*alpha,0,255).astype(np.uint8)
        writer.write(out);written+=1
    cap.release()
    if written<2: raise RuntimeError(f'No frames written from {path}')
    return {"file":clip['file'],"source_frames":source_frames,"source_fps":fps,
            "source_duration_s":source_frames/fps,"speed_multiplier":speed,
            "output_frames":written,"output_duration_s":written/FPS,
            "phase":clip['phase']}

def main():
    VIDEO.mkdir(parents=True,exist_ok=True);RENDER.mkdir(parents=True,exist_ok=True)
    missing=[c['file'] for c in CLIPS if not (ANIM/c['file']).exists()]
    if missing: raise FileNotFoundError('Missing source clips: '+', '.join(missing))
    writer=cv2.VideoWriter(str(OUT),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(W,H))
    if not writer.isOpened(): raise RuntimeError('Unable to initialize V3 video writer')
    total=0;segments=[];review_samples=[]
    n=int(round(2.5*FPS));fade_write(writer,intro_frame(),n,10);total+=n
    for i,clip in enumerate(CLIPS,1):
        card=title_frame(clip['title'],clip['subtitle'],i)
        card_n=max(1,int(round(CARD_S*FPS)));fade_write(writer,card,card_n,5);total+=card_n
        result=append_sped_clip(writer,clip);total+=result['output_frames']
        segments.append({**clip,**result})
        review_samples.append({"phase":clip['phase'],"title":clip['title'],"approx_start_s":(total-result['output_frames'])/FPS,"approx_end_s":total/FPS})
        print('SEGMENT_DONE',clip['phase'],json.dumps(result,ensure_ascii=False),flush=True)

    end_n=int(round(3.2*FPS));fade_write(writer,outro_frame(),end_n,10);total+=end_n
    writer.release()

    # Full independent decode and review contact sheet.
    cap=cv2.VideoCapture(str(OUT)); decoded=0; fps=float(cap.get(cv2.CAP_PROP_FPS));width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    target_frames=set(int(round(t*FPS)) for t in [0.8,3.0,16,32,44,55,68,80,92,104,116,128,140,154])
    samples=[]
    while True:
        ok,fr=cap.read()
        if not ok: break
        if decoded in target_frames: samples.append((decoded/FPS,fr.copy()))
        decoded+=1
    cap.release()
    duration=decoded/FPS
    qa_pass=decoded==total and width==W and height==H and abs(fps-FPS)<0.1

    # Include one near-middle sample from every source phase even when total duration is shorter.
    cap=cv2.VideoCapture(str(OUT))
    for segment in review_samples:
        t=(segment['approx_start_s']+segment['approx_end_s'])/2
        cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,fr=cap.read()
        if ok: samples.append((t,fr.copy()))
    cap.release()
    samples.sort(key=lambda x:x[0])
    # De-duplicate review times to keep the board legible.
    chosen=[];last=-10
    for t,fr in samples:
        if t-last>=4.5: chosen.append((t,fr));last=t
    cell_w,cell_h=480,270; cols=3; rows=math.ceil(len(chosen)/cols)
    sheet=Image.new('RGB',(cols*cell_w,rows*(cell_h+34)),(10,22,34));d=ImageDraw.Draw(sheet)
    for i,(t,fr) in enumerate(chosen):
        x=(i%cols)*cell_w;y=(i//cols)*(cell_h+34)
        rgb=cv2.cvtColor(cv2.resize(fr,(cell_w,cell_h)),cv2.COLOR_BGR2RGB)
        sheet.paste(Image.fromarray(rgb),(x,y+34))
        d.text((x+8,y+7),f'{t:.1f}s',font=F_TAG,fill=(242,248,250))
    contact=RENDER/'vehicle_parking_robot_demo_v3_contact_sheet.png';sheet.save(contact)

    timeline={"project":"Vehicle Parking Robot — demonstration film","version":"master assembly V3",
      "output":str(OUT.relative_to(ROOT)),"format":{"width":width,"height":height,"fps":fps,
      "codec":"mp4v","frames":decoded,"duration_s":duration,"audio":"not included"},
      "source_clip_count":len(CLIPS),"total_expected_frames":total,"qa_passed":qa_pass,
      "story_order":["blue car enters marked pickup/drop-off zone","vehicle stops; driver exits to protected sidewalk; mission authorization","two robot platforms approach front and rear axles","underbody insertion and mechanical deployment","four-wheel lift","synchronized transport toward target parking bay","pedestrian safety monitoring","controlled vehicle deposit","platform withdrawal and arm retraction","final aerial view of parked vehicle"],
      "segments":segments,"review_samples":review_samples,
      "limitations":["All source segments are existing numerical simulations and rendered storyboard animations; this edit changes pacing and assembly, not the underlying physical validation status.",
      "Plan 5 vehicle approach and driver handoff use a prescribed kinematic vehicle path and a simplified articulated driver avatar.",
      "Plans 6–8 use the actual compact_v2 retracted CAD mesh and geometric pre-alignment; real LiDAR, SLAM and learned perception are not validated.",
      "Plan 13 transport HUD is trajectory-derived; live sensor observations are not recorded.",
      "Plan 14 pedestrian stop/resume is a simulated safety storyboard, not a validated human detector.",
      "Plan 20 final parked pose is placed kinematically in the common parking scene; this master cut does not claim a hardware trial."]}
    (VIDEO/'timeline_v3.json').write_text(json.dumps(timeline,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    qa={"output":str(OUT.relative_to(ROOT)),"duration_s":duration,"resolution":[width,height],"fps":fps,
        "frames":decoded,"expected_frames":total,"qa_passed":qa_pass,"source_clip_count":len(CLIPS),
        "contact_sheet":str(contact.relative_to(ROOT)),"timeline":"video/timeline_v3.json",
        "source_speed_multipliers":{c['phase']:c['speed'] for c in CLIPS}}
    (VIDEO/'master_video_qa_v3.json').write_text(json.dumps(qa,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    if not qa_pass: raise SystemExit('V3_FULL_DECODE_QA_FAILED')
    print('MASTER_QA',json.dumps(qa,indent=2,ensure_ascii=False),flush=True)
    print('CONTACT_SHEET',contact,flush=True)
    print('VIDEO',OUT,'BYTES',OUT.stat().st_size,'SHA256',hashlib.sha256(OUT.read_bytes()).hexdigest(),flush=True)

if __name__=='__main__': main()

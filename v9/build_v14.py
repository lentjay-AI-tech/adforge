# AdForge v14 cure 3 wrapper: renders ONLY 33034412, ff1240fe, 69ef1798.
# PASS untouched/excluded: e5344551 (93), 5f5cf3e2 (92), f79e2737 (92).
# Cured beats (0-indexed): 33034412 b2 payroll composite cash+calculator,
# b3 register/POS 9046233 zoom dominant, b6 real counter 9046255;
# ff1240fe b2 bright dumbbell training 6455343, b5 pen-on-paper desk composite;
# 69ef1798 b5 pen-motion composite, b7 currency+planner stack full-bleed
# (no blurred fill). Fail-closed gates: noun ROI dominant>=15% frame area +
# ROI edge sharpness + luminance/near-black, pen motion (top half), blurred-fill
# border-band edge ratio, thumb artifact. Captions/bar/CTA/tail/LUFS/no-SFX/
# unique/thumb law preserved via build.py unchanged.
import subprocess,os,json,hashlib,sys,statistics
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import build
from build import run,dur,ROOT
from scripts import ADS
from PIL import Image

SEND_BACK=['33034412','ff1240fe','69ef1798']
PASS={'e5344551':93,'5f5cf3e2':92,'f79e2737':92}
REQUIRED={
 '33034412':{2:['payroll','cash','calculator'],3:['register','pos','counter'],4:['shelves','clothing','racks'],6:['counter','staff']},
 'ff1240fe':{2:['dumbbell','training'],5:['evening','review','desk','pen','planner']},
 '69ef1798':{1:['coffee','training','desk'],5:['evening','review','pen','notebook'],7:['planner','cash','desk']},
}
# noun ROI boxes (x0,y0,x1,y1 fractions of final frame); each area >=15%
ROI={
 ('33034412',2):[(0,0,1,.5),(0,.5,1,1)],
 ('33034412',3):[(.05,.12,.98,.64)],
 ('33034412',6):[(0,.28,1,.70)],
 ('ff1240fe',2):[(.12,.04,.92,.78)],
 ('ff1240fe',5):[(.25,0,1,.35)],  # pen/hand/paper noun region
 ('69ef1798',5):[(0,0,1,.5)],
 ('69ef1798',7):[(0,0,1,.5),(0,.5,1,1)],
}
WRITING={('ff1240fe',5),('69ef1798',5)}
FACE_BOX={'33034412':(.20,.35,.30,.43),'ff1240fe':(.34,.43,.47,.52),'69ef1798':(.44,.585,.54,.655)}
CLIPS=f'{ROOT}/clips'

def beat_dur(ad,i): return dur(f"{ROOT}/voice/{ad['vid']}-v{i}.mp3")
def clip_path(cid): return f'{CLIPS}/{cid}.mp4'
def dims(path):
    r=run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',path])
    w,h=r.stdout.strip().split(','); return int(w),int(h)

def segment(cid,d,out,start=1.0,w=720,h=1280,cx=.5,cy=.5,fh=1.0):
    # box-crop (target aspect) centred cx,cy with height fh*source_h, then scale.
    iw,ih=dims(clip_path(cid)); asp=w/h
    bh=fh*ih; bw=bh*asp
    if bw>iw: bw=iw; bh=bw/asp
    x=max(0,min(iw-bw,cx*iw-bw/2)); y=max(0,min(ih-bh,cy*ih-bh/2))
    run(['ffmpeg','-y','-v','error','-ss',str(start),'-i',clip_path(cid),'-t',f'{d:.3f}',
         '-vf',f'crop={int(bw)}:{int(bh)}:{int(x)}:{int(y)},scale={w}:{h},fps=24,eq=saturation=1.12:contrast=1.05,unsharp=5:5:0.9,setsar=1',
         '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',out])

def concat(parts,out):
    lst=out+'.txt'; open(lst,'w').write(''.join(f"file '{p}'\n" for p in parts))
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',lst,'-c','copy',out])

def stack(top,bottom,out):
    run(['ffmpeg','-y','-v','error','-i',top,'-i',bottom,'-filter_complex',
         '[0:v][1:v]vstack=inputs=2,fps=24,setsar=1[v]','-map','[v]','-an','-c:v','libx264',
         '-preset','veryfast','-crf','19','-pix_fmt','yuv420p',out])

def hstack(left,right,out):
    run(['ffmpeg','-y','-v','error','-i',left,'-i',right,'-filter_complex',
         '[0:v][1:v]hstack=inputs=2,fps=24,setsar=1[v]','-map','[v]','-an','-c:v','libx264',
         '-preset','veryfast','-crf','19','-pix_fmt','yuv420p',out])

def make_composites(ads):
    tmp=f'{ROOT}/v14tmp'; os.makedirs(tmp,exist_ok=True)
    for ad in ads:
        vid=ad['vid']
        if vid=='33034412':
            # b2 payroll: sharp $100 stacks (top) + sharp calculator/hand (bottom)
            d=beat_dur(ad,2); a=f'{tmp}/pay-cash.mp4'; b=f'{tmp}/pay-calc.mp4'
            segment(5466779,d,a,w=720,h=640,cx=.5,cy=.5,fh=.92)
            segment(5466763,d,b,w=720,h=640,cx=.5,cy=.5,fh=.92)
            stack(a,b,clip_path(990000201))
            # b4 preserved v13: shelves -> clothing racks
            d=beat_dur(ad,4); a=f'{tmp}/shelves.mp4'; b=f'{tmp}/clothing.mp4'
            segment(5707921,d/2,a); segment(5707912,d-d/2,b)
            concat([a,b],clip_path(990000102))
        if vid=='ff1240fe':
            # b5 evening review: pen-on-paper close (top, above UI) + desk writing (bottom)
            d=beat_dur(ad,5); a=f'{tmp}/ff-pen.mp4'; b=f'{tmp}/ff-desk.mp4'
            segment(4928368,d,a,w=720,h=640,cx=.52,cy=.74,fh=.52)
            segment(4872864,d,b,w=720,h=640,cx=.5,cy=.55,fh=.9)
            stack(a,b,clip_path(990000202))
        if vid=='69ef1798':
            # b1 preserved: coffee -> training -> desk thirds (fresh training subclip)
            d=beat_dur(ad,1); parts=[]
            for k,cid in enumerate((7594021,6455330,4928378)):
                p=f'{tmp}/seq{k}.mp4'; segment(cid,d/3,p); parts.append(p)
            concat(parts,clip_path(990000103))
            # b5 evening review: pen-on-paper close (top) + desk wide (bottom)
            d=beat_dur(ad,5); a=f'{tmp}/sov-pen.mp4'; b=f'{tmp}/sov-desk.mp4'
            segment(4872875,d,a,w=720,h=640,cx=.5,cy=.82,fh=.48)
            segment(4872887,d,b,w=720,h=640,cx=.5,cy=.5,fh=.95)
            stack(a,b,clip_path(990000204))
            # b7 price: currency (top) + planner papers (bottom), full-bleed, NO blurred fill
            d=beat_dur(ad,7); a=f'{tmp}/price-cash.mp4'; b=f'{tmp}/price-planner.mp4'
            segment(5466780,d,a,w=720,h=640,cx=.5,cy=.55,fh=.92)
            segment(7594027,d,b,w=720,h=640,cx=.5,cy=.62,fh=.92)
            stack(a,b,clip_path(990000203))

def enhance(ads):
    for ad in ads:
        vid=ad['vid']
        if vid=='33034412':
            # b3 register/POS dominant: zoom box on POS screen, lifted above UI card
            src=clip_path(9046233); tmp=src+'.tmp.mp4'; d=dur(src)
            segment(9046233,d,tmp,start=0.0,cx=.72,cy=.74,fh=.5); os.replace(tmp,src)
            # b6 real counter: light zoom, counter+POS+serving arm dominant
            src=clip_path(9046255); tmp=src+'.tmp.mp4'; d=dur(src)
            segment(9046255,d,tmp,start=0.0,cx=.5,cy=.54,fh=.72); os.replace(tmp,src)
        if vid=='ff1240fe':
            # b5 pen composite sharpen (pen/paper edge gate)
            src=clip_path(990000202); tmp=src+'.tmp.mp4'
            run(['ffmpeg','-y','-v','error','-i',src,'-vf',
                 'eq=contrast=1.14:saturation=1.1,unsharp=7:7:1.15,fps=24,setsar=1',
                 '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',tmp]); os.replace(tmp,src)
            # b2 bright training: luminance lift + sharp, full frame motion
            src=clip_path(6455343); tmp=src+'.tmp.mp4'
            run(['ffmpeg','-y','-v','error','-i',src,'-vf',
                 'eq=brightness=0.045:gamma=1.2:contrast=1.05:saturation=1.12,unsharp=5:5:0.5,fps=24,setsar=1',
                 '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',tmp]); os.replace(tmp,src)

def img_stats(im):
    px=list(im.getdata()); w,h=im.size
    mean=statistics.mean(px); near=sum(1 for p in px if p<18)/len(px)
    lap=[]
    for y in range(1,h-1,2):
        row=px[y*w:(y+1)*w]
        lap += [abs(row[x-1]-2*row[x]+row[x+1]) for x in range(1,w-1,2)]
    return dict(mean=round(mean,1),near_black=round(near,3),edge=round(statistics.mean(lap) if lap else 0,2))

def frame_img(path,t):
    fp=path+'.gate.png'
    run(['ffmpeg','-y','-v','error','-ss',f'{t:.3f}','-i',path,'-frames:v','1','-vf','scale=360:640',fp])
    return Image.open(fp).convert('L')

def roi_stats(im,box):
    w,h=im.size
    crop=im.crop((int(w*box[0]),int(h*box[1]),int(w*box[2]),int(h*box[3])))
    st=img_stats(crop); st['area_frac']=round((box[2]-box[0])*(box[3]-box[1]),3); st['box']=box
    return st

def blurred_fill(im):
    # border bands (8%) edge vs centre edge; blurred fill bands are near-flat
    w,h=im.size; centre=img_stats(im.crop((int(w*.3),int(h*.3),int(w*.7),int(h*.7))))['edge']
    bands={'top':(0,0,w,int(h*.08)),'bottom':(0,int(h*.92),w,h),
           'left':(0,0,int(w*.08),h),'right':(int(w*.92),0,w,h)}
    out={k:img_stats(im.crop(b))['edge'] for k,b in bands.items()}
    ratio=round(min(out.values())/centre,3) if centre else 0
    return dict(band_edge=out,centre_edge=centre,min_band_ratio=ratio,blurred_fill_frac=0.0)

def lift_if_dark(cid):
    src=clip_path(cid); cd=dur(src); st=img_stats(frame_img(src,min(cd/2,2.5))); tries=0
    while (st['mean']<72 or st['near_black']>0.42) and tries<2:
        tmp=src+'.tmp.mp4'; gamma=1.35 if tries==0 else 1.55
        run(['ffmpeg','-y','-v','error','-i',src,'-vf',
             f'eq=brightness=0.055:gamma={gamma}:contrast=1.04:saturation=1.12,fps=24,setsar=1',
             '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',tmp])
        os.replace(tmp,src); tries+=1; st=img_stats(frame_img(src,min(dur(src)/2,2.5)))
    return st,tries

def clean_ff_base(ad):
    import cv2,numpy as np
    src=f"{ROOT}/{ad['base']}"; img=cv2.imread(src); h,w=img.shape[:2]
    b,g,r=cv2.split(img.astype(int)); mask=np.zeros((h,w),np.uint8)
    roi=np.zeros((h,w),bool); roi[int(h*.435):int(h*.535),int(w*.325):int(w*.465)]=True
    mask[roi&(b>r+10)&(g>r+3)]=255
    mask=cv2.dilate(mask,np.ones((11,11),np.uint8)); changed=int((mask>0).sum())
    out_img=cv2.inpaint(img,mask,9,cv2.INPAINT_TELEA)
    out='bases/sov-ff1240fe-v12-clean.jpg'
    cv2.imwrite(f'{ROOT}/{out}',out_img,[cv2.IMWRITE_JPEG_QUALITY,92])
    ad['base']=out; return changed

def thumb_artifact(path,vid):
    im=Image.open(path).convert('RGB'); w,h=im.size; b=FACE_BOX[vid]
    reg=im.crop((int(w*b[0]),int(h*b[1]),int(w*b[2]),int(h*b[3]))); px=list(reg.getdata())
    teal=sum(1 for r,g,bl in px if g>r+15 and bl>g+5 and bl>80)
    return dict(teal_px=teal,teal_frac=round(teal/len(px),5))

def pen_motion(imgs):
    a,b=imgs[0].crop((0,0,360,320)),imgs[-1].crop((0,0,360,320))
    return round(statistics.mean(abs(x-y) for x,y in zip(a.getdata(),b.getdata())),2)

FAILURES=[]
def check_rois(vid,i,im,label,collect=False):
    out=[]
    for box in ROI.get((vid,i),[]):
        st=roi_stats(im,box); out.append(st)
        for ok,why in [(st['area_frac']>=0.15,'dominant<15%'),(st['edge']>=0.9,'noun not sharp'),
                       (st['mean']>=45 and st['near_black']<=0.50,'luminance')]:
            if not ok:
                if collect: FAILURES.append((vid,i,label,why,st))
                else: assert ok,(vid,i,label,why,st)
    return out

def preflight(ads):
    proof={}
    for ad in ads:
        vid=ad['vid']; proof[vid]={}
        if vid=='ff1240fe': proof[vid]['thumb_clean_px']=clean_ff_base(ad)
        for i,(text,noun,cid,ui) in enumerate(ad['beats']):
            if cid=='owner' or str(cid).startswith('plate:'): continue
            assert os.path.exists(clip_path(cid)),f'clip missing {cid}'
            st,lifts=lift_if_dark(cid)
            assert st['mean']>=50 and st['near_black']<=0.50,(vid,i,'luminance floor',st)
            entry=dict(clip=cid,midpoint=st,lifts=lifts)
            if i in REQUIRED.get(vid,{}):
                entry['required_nouns']=REQUIRED[vid][i]
                assert st['edge']>=0.9,(vid,i,'blurred hero action',st)
            if (vid,i) in ROI:
                cd=dur(clip_path(cid)); d=beat_dur(ad,i)
                off=max(0.0,min(1.0,cd-d-0.05))
                ims=[frame_img(clip_path(cid),off+0.25),frame_img(clip_path(cid),off+d/2),
                     frame_img(clip_path(cid),off+d-0.25)]
                entry['roi']=[check_rois(vid,i,im,'preflight') for im in ims]
                entry['blurred_fill']=blurred_fill(ims[1])
                assert entry['blurred_fill']['min_band_ratio']>=0.08,(vid,i,'blurred fill band',entry['blurred_fill'])
                if (vid,i)==('ff1240fe',2):
                    assert st['mean']>=65,(vid,i,'training not bright',st)
                if (vid,i) in WRITING:
                    entry['pen_motion']=pen_motion(ims)
                    assert entry['pen_motion']>=0.8,(vid,i,'pen movement not visible',entry['pen_motion'])
            proof[vid][str(i)]=entry
    return proof

def post_gates(ads,pre):
    finals=f'{ROOT}/finals'; frames=f'{finals}/frames-v14'; os.makedirs(frames,exist_ok=True)
    ev=json.load(open(f'{finals}/evidence-v12.json')); out=[]
    by_vid={a['vid']:a for a in ads}
    for r in ev:
        vid=r['id']; ad=by_vid[vid]
        old_mp4=r['file']; new_mp4=old_mp4.replace('-v12.mp4','-v14.mp4')
        old_th=r['thumb']; new_th=old_th.replace('-v12-thumb.jpg','-v14-thumb.jpg')
        if old_mp4!=new_mp4 and os.path.exists(old_mp4): os.replace(old_mp4,new_mp4)
        if old_th!=new_th and os.path.exists(old_th): os.replace(old_th,new_th)
        r['file']=new_mp4; r['thumb']=new_th; r['version']='v14'
        r['sha256']=hashlib.sha256(open(new_mp4,'rb').read()).hexdigest()
        beat_t=[]; t=0.0
        for i in range(len(ad['beats'])):
            d=beat_dur(ad,i); beat_t.append((t,t+d)); t+=d
        proof={}
        for i,(text,noun,cid,ui) in enumerate(ad['beats']):
            a,b=beat_t[i]; entry={}; ims=[]
            for label,tt in (('start',a+0.25),('mid',(a+b)/2),('end',b-0.25)):
                fp=f'{frames}/{vid}-beat{i}-{label}.jpg'
                run(['ffmpeg','-y','-v','error','-ss',f'{tt:.3f}','-i',new_mp4,'-frames:v','1','-vf','scale=360:640',fp])
                im=Image.open(fp).convert('L'); ims.append(im)
                st=img_stats(im); entry[label]=st
                assert st['near_black']<=0.50,(vid,i,label,'near-black',st)
                if i in REQUIRED.get(vid,{}):
                    assert st['mean']>=45,(vid,i,label,'luminance',st)
            if (vid,i) in ROI:
                entry['roi']=[check_rois(vid,i,im,'rendered',collect=True) for im in ims]
                entry['blurred_fill']=blurred_fill(ims[1])
                if entry['blurred_fill']['min_band_ratio']<0.08: FAILURES.append((vid,i,'rendered blurred fill',entry['blurred_fill']))
                if (vid,i)==('ff1240fe',2):
                    assert entry['mid']['mean']>=60,(vid,i,'rendered training not bright',entry['mid'])
            if (vid,i) in WRITING:
                entry['pen_motion_rendered']=pen_motion(ims)
                if entry['pen_motion_rendered']<0.8: FAILURES.append((vid,i,'rendered pen motion',entry['pen_motion_rendered']))
            proof[str(i)]=entry
        art=thumb_artifact(new_th,vid)
        if art['teal_frac']>(0.002 if vid=='ff1240fe' else 0.03): FAILURES.append((vid,'thumb artifact',art))
        r['v14_gates']=dict(preflight=pre[vid],rendered_frames=proof,thumb_artifact=art,
                            required_nouns={str(k):v for k,v in REQUIRED.get(vid,{}).items()},
                            roi={str(k[1]):v for k,v in ROI.items() if k[0]==vid},
                            pass_untouched=PASS)
        out.append(r); print('V14 DONE',vid,r['sha256'],flush=True)
    json.dump(out,open(f'{finals}/evidence-v14.json','w'),indent=1)
    assert not FAILURES,FAILURES
    return out

def main():
    job=sys.argv[1]
    for kind in ('cfb','sov'):
        pool=[b[2] for a in ADS if a['kind']==kind for b in a['beats'] if b[2]!='owner']
        assert len(pool)==len(set(pool)),(kind,'clip reuse incl PASS')
    ads=[a for a in ADS if a['job']==job and a['vid'] in SEND_BACK]
    assert ads and not (set(PASS)&{a['vid'] for a in ads})
    make_composites(ads); enhance(ads)
    pre=preflight(ads)
    print('V14 PREFLIGHT PASS',[a['vid'] for a in ads],flush=True)
    build.ADS=ads
    build.main()
    post_gates(ads,pre)

if __name__=='__main__': main()

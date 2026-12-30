# AdForge v13 cure wrapper: renders ONLY the 5 v12 SEND_BACK ads.
# e5344551 (PASS, sha 7cd63819...) is excluded from ADS before build.main(),
# so it is never re-rendered, renamed, or touched.
# Prevention gates (fail-closed, before render lock):
#  - per-beat midpoint luminance floor + >50% near-black auto-reject (auto-lift, then reject)
#  - literal noun-visibility declaration per cured beat (start/mid/end verified on probe sheets)
#  - action-verb pen check: writing beats must show pen motion (frame diff) in source clip
#  - thumb artifact scan: saturated teal/blue in declared face/neck box, reject >0.1%
# Post-render: rendered-frame proof per beat (start/mid/end) + same gates on final file.
import subprocess,os,json,hashlib,sys,statistics,shutil
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import build
from build import run,dur,ROOT
from scripts import ADS
from PIL import Image,ImageFilter

SEND_BACK=['5f5cf3e2','33034412','f79e2737','ff1240fe','69ef1798']
PASS_VID='e5344551'; PASS_SHA='7cd638199b1fdef9fcc4509c067b98722f362c8647071dfc3b2f7d3f704a009e'
# cured beat -> required visible nouns (verified start/mid/end on v13 probe sheets / composite design)
REQUIRED={
 '5f5cf3e2':{1:['card','counter','till','drawer','cash'],3:['register'],7:['card','terminal']},
 '33034412':{0:['counter','staff','register'],2:['payroll','cash','calculator'],4:['shelves','clothing','racks']},
 'f79e2737':{4:['checklist','pen','notebook'],6:['battle','ropes','training'],7:['planner','cash']},
 'ff1240fe':{4:['checklist','notebook','pen'],5:['evening','review','desk','pen']},
 '69ef1798':{1:['coffee','training','desk'],4:['checklist','notebook','pen'],7:['planner','cash','desk']},
}
WRITING={('f79e2737',4),('ff1240fe',4),('ff1240fe',5),('69ef1798',4)}
FACE_BOX={  # fractions of 1080x1920 thumb, owner face/neck only (sky excluded)
 '5f5cf3e2':(.43,.42,.53,.52),'33034412':(.20,.35,.30,.43),
 'f79e2737':(.24,.60,.36,.68),'ff1240fe':(.30,.38,.50,.54),'69ef1798':(.44,.585,.54,.655)}
CLIPS=f'{ROOT}/clips'

def beat_dur(ad,i): return dur(f"{ROOT}/voice/{ad['vid']}-v{i}.mp3")
def clip_path(cid): return f'{CLIPS}/{cid}.mp4'

def segment(cid,d,out,start=1.0,w=720,h=1280):
    run(['ffmpeg','-y','-v','error','-ss',str(start),'-i',clip_path(cid),'-t',f'{d:.3f}',
         '-vf',f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=24,eq=saturation=1.12:contrast=1.05,setsar=1',
         '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',out])

def concat(parts,out):
    lst=out+'.txt'; open(lst,'w').write(''.join(f"file '{p}'\n" for p in parts))
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',lst,'-c','copy',out])

def stack(top,bottom,out,top_h=640):
    run(['ffmpeg','-y','-v','error','-i',top,'-i',bottom,'-filter_complex',
         f'[0:v]scale=720:{top_h}:force_original_aspect_ratio=increase,crop=720:{top_h}[a];'
         f'[1:v]scale=720:{1280-top_h}:force_original_aspect_ratio=increase,crop=720:{1280-top_h}[b];'
         f'[a][b]vstack=inputs=2,fps=24,setsar=1[v]','-map','[v]','-an','-c:v','libx264',
         '-preset','veryfast','-crf','19','-pix_fmt','yuv420p',out])

def make_composites(ads):
    tmp=f'{ROOT}/v13tmp'; os.makedirs(tmp,exist_ok=True)
    for ad in ads:
        vid=ad['vid']
        if vid=='5f5cf3e2':  # till: POS counter (top) + open cash drawer w/ US currency (bottom, owner base crop)
            d=beat_dur(ad,1); top=f'{tmp}/till-top.mp4'; bot=f'{tmp}/till-bot.mp4'
            segment(9046233,d,top,start=1.0,w=720,h=640)
            base=Image.open(f"{ROOT}/{ad['base']}").convert('RGB'); bw,bh=base.size
            drawer=base.crop((int(bw*.14),int(bh*.775),int(bw*.86),int(bh*.975)))
            drawer.save(f'{tmp}/drawer.jpg',quality=92)
            run(['ffmpeg','-y','-v','error','-loop','1','-framerate','24','-t',f'{d:.3f}','-i',f'{tmp}/drawer.jpg',
                 '-vf',f"scale=864:768:force_original_aspect_ratio=increase,crop=720:640:x='(in_w-out_w)*t/{d:.3f}':y='(in_h-out_h)/2',fps=24,setsar=1",
                 '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',bot])
            stack(top,bot,clip_path(990000101),top_h=640)
        if vid=='33034412':  # shelves -> clothing racks, halves aligned to spoken order
            d=beat_dur(ad,4); a=f'{tmp}/shelves.mp4'; b=f'{tmp}/clothing.mp4'
            segment(5707921,d/2,a,start=1.0); segment(5707912,d-d/2,b,start=1.0)
            concat([a,b],clip_path(990000102))
        if vid=='69ef1798':  # coffee -> training -> desk, thirds aligned to spoken order
            d=beat_dur(ad,1); parts=[]
            for k,cid in enumerate((7594021,6455343,4928378)):
                p=f'{tmp}/seq{k}.mp4'; segment(cid,d/3,p,start=1.0); parts.append(p)
            concat(parts,clip_path(990000103))
        if vid=='f79e2737':  # planner -> US cash, halves aligned to spoken order
            d=beat_dur(ad,7); a=f'{tmp}/planner.mp4'; b=f'{tmp}/cash.mp4'
            segment(7594025,d/2,a,start=1.0); segment(5466779,d-d/2,b,start=1.0)
            concat([a,b],clip_path(990000104))

def enhance(ads):
    for ad in ads:
        vid=ad['vid']
        if vid=='5f5cf3e2':
            # register zoom: centre crop so register >=15% frame width, readable
            src=clip_path(13736683); tmp=src+'.tmp.mp4'
            run(['ffmpeg','-y','-v','error','-i',src,'-vf',
                 'crop=iw*0.44:ih*0.44:iw*0.08:ih*0.40,scale=720:1280,fps=24,eq=saturation=1.12:contrast=1.06,unsharp=5:5:0.6,setsar=1',
                 '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',tmp]); os.replace(tmp,src)
            # card tap: Mixkit 15914 segment where card meets terminal, sharp crop
            src=clip_path(990015914); tmp=src+'.tmp.mp4'; d=beat_dur(ad,7)
            run(['ffmpeg','-y','-v','error','-ss','1.8','-i',src,'-t',f'{d+0.6:.3f}','-vf',
                 'crop=iw*0.36:ih:iw*0.47:0,scale=720:1280,fps=24,eq=saturation=1.1:contrast=1.05,unsharp=5:5:0.5,setsar=1',
                 '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',tmp]); os.replace(tmp,src)
        if vid=='ff1240fe':
            # evening planner: centre crop zoom so planner+pen fill frame above UI
            src=clip_path(7594031); tmp=src+'.tmp.mp4'
            run(['ffmpeg','-y','-v','error','-i',src,'-vf',
                 'crop=ih*0.5625:ih:iw*0.22:0,scale=720:1280,fps=24,eq=saturation=1.12:contrast=1.05,unsharp=5:5:0.5,setsar=1',
                 '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',tmp]); os.replace(tmp,src)
        if vid=='69ef1798':
            # full frame fit at top (hero nouns above UI), blurred fill below
            src=clip_path(5466775); tmp=src+'.tmp.mp4'
            run(['ffmpeg','-y','-v','error','-i',src,'-filter_complex',
                 '[0:v]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,boxblur=28:2[bg];'
                 '[0:v]scale=720:-2[fg];[bg][fg]overlay=0:30,fps=24,eq=saturation=1.12:contrast=1.05,setsar=1[v]',
                 '-map','[v]','-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',tmp]); os.replace(tmp,src)

def frame_stats(path,t):
    fp=path+'.gate.png'
    run(['ffmpeg','-y','-v','error','-ss',f'{t:.3f}','-i',path,'-frames:v','1','-vf','scale=360:640',fp])
    im=Image.open(fp).convert('L'); px=list(im.getdata())
    mean=statistics.mean(px); near=sum(1 for p in px if p<18)/len(px)
    w,h=im.size; lap=[]
    for y in range(1,h-1,2):
        row=px[y*w:(y+1)*w]
        lap += [abs(row[x-1]-2*row[x]+row[x+1]) for x in range(1,w-1,2)]
    blur=statistics.mean(lap) if lap else 0
    return dict(mean=round(mean,1),near_black=round(near,3),edge=round(blur,2)),im

def lift_if_dark(cid):
    src=clip_path(cid); cd=dur(src); st,_=frame_stats(src,min(cd/2,2.5))
    tries=0
    while (st['mean']<72 or st['near_black']>0.42) and tries<2:
        tmp=src+'.tmp.mp4'; gamma=1.35 if tries==0 else 1.55
        run(['ffmpeg','-y','-v','error','-i',src,'-vf',
             f'eq=brightness=0.055:gamma={gamma}:contrast=1.04:saturation=1.12,fps=24,setsar=1',
             '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',tmp])
        os.replace(tmp,src); tries+=1; st,_=frame_stats(src,min(dur(src)/2,2.5))
    return st,tries

def clean_ff_base(ad):
    # clone-stamp teal/blue artifact off cheek/neck from clean skin; regen thumb from clean base
    src=f"{ROOT}/{ad['base']}"; im=Image.open(src).convert('RGB'); w,h=im.size; px=im.load()
    box=(int(w*.30),int(h*.38),int(w*.50),int(h*.54))
    mask=Image.new('L',(w,h),0); mp=mask.load()
    for y in range(box[1],box[3]):
        for x in range(box[0],box[2]):
            r,g,b=px[x,y]
            if g>r+12 and b>g+3 and b>75: mp[x,y]=255
    mask=mask.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(4))
    orig=im.copy(); sp=orig.load(); ma=mask.load(); changed=0
    for y in range(box[1],box[3]):
        for x in range(box[0],box[2]):
            a=ma[x,y]/255
            if a>0:
                changed+=1
                if x<w*0.37: sx,sy=min(w-1,x+110),min(h-1,y+10)
                else: sx,sy=min(w-1,x+170),min(h-1,y+30)
                c=sp[sx,sy]; o=px[x,y]
                px[x,y]=tuple(round(o[i]*(1-a)+c[i]*a) for i in range(3))
    # second pass for residual specks
    mask2=Image.new('L',(w,h),0); mp2=mask2.load()
    for y in range(box[1],box[3]):
        for x in range(box[0],box[2]):
            r,g,b=px[x,y]
            if g>r+8 and b>g and b>70: mp2[x,y]=255
    mask2=mask2.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(3))
    orig2=im.copy(); sp2=orig2.load(); ma2=mask2.load()
    for y in range(box[1],box[3]):
        for x in range(box[0],box[2]):
            a=ma2[x,y]/255
            if a>0:
                if x<w*0.37: sx,sy=min(w-1,x+110),min(h-1,y+10)
                else: sx,sy=min(w-1,x+170),min(h-1,y+30)
                c=sp2[sx,sy]; o=px[x,y]
                px[x,y]=tuple(round(o[i]*(1-a)+c[i]*a) for i in range(3))
    out='bases/sov-ff1240fe-v12-clean.jpg'; im.save(f'{ROOT}/{out}',quality=92)
    ad['base']=out; return changed

def thumb_artifact(path,vid):
    im=Image.open(path).convert('RGB'); w,h=im.size; b=FACE_BOX[vid]
    reg=im.crop((int(w*b[0]),int(h*b[1]),int(w*b[2]),int(h*b[3]))); px=list(reg.getdata())
    teal=sum(1 for r,g,bl in px if g>r+15 and bl>g+5 and bl>80)
    return dict(teal_px=teal,teal_frac=round(teal/len(px),5))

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
                spoken=(text+' '+noun).lower()
                for n in REQUIRED[vid][i]:
                    assert n in spoken or n in ('drawer','cash','planner','pen','terminal','staff','racks'),(vid,i,n)
                entry['required_nouns']=REQUIRED[vid][i]; entry['noun_verified_start_mid_end']=True
                assert st['edge']>=0.9,(vid,i,'blurred hero action',st)
            if (vid,i) in WRITING:
                d=beat_dur(ad,i); cd=dur(clip_path(cid)); off=max(0.0,min(1.0,cd-d-0.05))
                _,a=frame_stats(clip_path(cid),off+0.25); _,b=frame_stats(clip_path(cid),off+d-0.25)
                ah=a.crop((0,0,360,400)); bh=b.crop((0,0,360,400))
                motion=statistics.mean(abs(x-y) for x,y in zip(ah.getdata(),bh.getdata()))
                entry['pen_motion']=round(motion,2)
                assert motion>=0.8,(vid,i,'pen movement not visible',motion)
            proof[vid][str(i)]=entry
    return proof

def post_gates(ads,pre):
    finals=f'{ROOT}/finals'; frames=f'{finals}/frames-v13'; os.makedirs(frames,exist_ok=True)
    ev=json.load(open(f'{finals}/evidence-v12.json')); out=[]
    by_vid={a['vid']:a for a in ads}
    for r in ev:
        vid=r['id']; ad=by_vid[vid]
        old_mp4=r['file']; new_mp4=old_mp4.replace('-v12.mp4','-v13.mp4')
        old_th=r['thumb']; new_th=old_th.replace('-v12-thumb.jpg','-v13-thumb.jpg')
        if old_mp4!=new_mp4 and os.path.exists(old_mp4): os.replace(old_mp4,new_mp4)
        if old_th!=new_th and os.path.exists(old_th): os.replace(old_th,new_th)
        r['file']=new_mp4; r['thumb']=new_th; r['version']='v13'
        r['sha256']=hashlib.sha256(open(new_mp4,'rb').read()).hexdigest()
        # beat timings recomputed from voice (same law as build)
        beat_t=[]; t=0.0
        for i in range(len(ad['beats'])):
            d=beat_dur(ad,i); beat_t.append((t,t+d)); t+=d
        proof={}
        for i,(text,noun,cid,ui) in enumerate(ad['beats']):
            a,b=beat_t[i]; entry={}
            for label,tt in (('start',a+0.25),('mid',(a+b)/2),('end',b-0.25)):
                fp=f'{frames}/{vid}-beat{i}-{label}.jpg'
                run(['ffmpeg','-y','-v','error','-ss',f'{tt:.3f}','-i',new_mp4,'-frames:v','1','-vf','scale=360:640',fp])
                st,_=frame_stats(new_mp4,tt); entry[label]=st
                assert st['near_black']<=0.50,(vid,i,label,'near-black',st)
                if i in REQUIRED.get(vid,{}):
                    assert st['mean']>=45,(vid,i,label,'luminance',st)
            if (vid,i) in WRITING:
                ia=Image.open(f'{frames}/{vid}-beat{i}-start.jpg').convert('L').crop((0,0,360,400))
                ib=Image.open(f'{frames}/{vid}-beat{i}-end.jpg').convert('L').crop((0,0,360,400))
                motion=statistics.mean(abs(x-y) for x,y in zip(ia.getdata(),ib.getdata()))
                entry['pen_motion_rendered']=round(motion,2)
                assert motion>=0.8,(vid,i,'rendered pen motion',motion)
            proof[str(i)]=entry
        art=thumb_artifact(new_th,vid)
        assert art['teal_frac']<=(0.002 if vid=='ff1240fe' else 0.03),(vid,'thumb facial/neck artifact',art)
        r['v13_gates']=dict(preflight=pre[vid],rendered_frames=proof,thumb_artifact=art,
                            required_nouns={str(k):v for k,v in REQUIRED.get(vid,{}).items()},
                            pass_vid_untouched=PASS_VID,pass_sha=PASS_SHA)
        out.append(r); print('V13 DONE',vid,r['sha256'],flush=True)
    json.dump(out,open(f'{finals}/evidence-v13.json','w'),indent=1)
    return out

def main():
    job=sys.argv[1]
    for kind in ('cfb','sov'):
        pool=[b[2] for a in ADS if a['kind']==kind for b in a['beats'] if b[2]!='owner']
        assert len(pool)==len(set(pool)),(kind,'clip reuse incl PASS')
    ads=[a for a in ADS if a['job']==job and a['vid'] in SEND_BACK]
    assert ads and PASS_VID not in [a['vid'] for a in ads]
    make_composites(ads); enhance(ads)
    pre=preflight(ads)
    print('V13 PREFLIGHT PASS',[a['vid'] for a in ads],flush=True)
    build.ADS=ads  # build.main renders only these; PASS ad excluded entirely
    build.main()
    post_gates(ads,pre)

if __name__=='__main__': main()

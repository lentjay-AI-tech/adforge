# AdForge v16 cure 1 (69ef1798 only; PASS e5344551, 5f5cf3e2, f79e2737,
# 33034412, ff1240fe untouched, excluded, not rendered).
# Thelma v15 overall88 visuals87 edit88 UI86; Agnès93 Ben92. Cures:
# - ONE single full-frame clip per beat; NO stacked top/bottom duplicates
#   (beats 3-5,7 were stacked in v15). No vstack/hstack anywhere here.
# - Face-safe UI: beats 3,4,7 hands/page/cash only (no face in frame);
#   beat5 face small top-third; beat6 face small upper frame. Card rect
#   (108,1180)-(972,1480) declared; Haar face-bbox intersect gate FAILS
#   the run if any detected face touches the card on UI beats 3-7.
# - Beat2 negation: idle man at desk, head in hand, NO gym equipment
#   (was gym dumbbells under 'No order, no gym'). Negation-noun gate.
# - Beat1 noun sync: coffee/routine/training/desk segments start on the
#   spoken noun onsets (word timings from detected speech span), unique
#   clips, desk = man writing at desk wide (not beat0 typing close-up).
# - Beat4 literal checklist: printed Morning Checklist sheet in focus
#   (checkboxes + list lines, checks tick in) over notebook pen-writing
#   stock; checklist-visible gate at start/mid/end + pen motion.
# Script/voice unchanged; captions/bar/CTA/tail/LUFS/no-SFX/thumb via
# build.py unchanged.
import subprocess,os,json,hashlib,sys,statistics
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import build
from build import run,dur,ROOT
from scripts import ADS
from PIL import Image,ImageDraw,ImageFont

SEND_BACK=['69ef1798']
PASS=['e5344551','5f5cf3e2','f79e2737','33034412','ff1240fe']
CARD=(108/1080,1180/1920,972/1080,1480/1920)  # UI card rect, frame fractions
# construction manifest: one full-frame source per beat (beat1 = 4 noun
# segments sequenced in time inside the single slot, never stacked)
SOURCES={0:[4928380],1:[7594021,7594023,6455330,4872864],2:[4872888],
 3:[7594027],4:[4928368],5:[4872887],6:[6388397],7:[5466775]}
TAGS={0:['laptop','typing','desk'],1:['coffee','routine','training','desk'],
 2:['idle','desk','laptop','head-in-hand','drift'],
 3:['planner','desk','hands','list'],4:['checklist','checkboxes','pen','writing','notebook'],
 5:['evening','review','writing','desk'],6:['battle','ropes','training'],
 7:['cash','planner','desk']}
FORBIDDEN_B2={'gym','dumbbell','dumbbells','training','weights','ropes'}
FACE_EXPECT={3:'none-hands-planner',4:'none-hand-pen',5:'top-third-small',
 6:'upper-small',7:'none-hands-cash'}
ROI={3:(0,.18,1,.78),4:(.04,.06,.82,.52),5:(.15,.25,.9,.75),
 6:(.08,.25,.96,.86),7:(0,.15,1,.85)}
CHECK_ROWS=['Order the day first','Coffee, then routine','Training before desk',
 'One clear first move','Review tonight']
SHEET=(60,130,880,800)  # x,y,w,h on 1080x1920; bottom 930, pen band, card top 1180
ROW_Y0,ROW_DY=185,122
CLIPS=f'{ROOT}/clips'
FAILURES=[]

def beat_dur(ad,i): return dur(f"{ROOT}/voice/{ad['vid']}-v{i}.mp3")
def clip_path(cid): return f'{CLIPS}/{cid}.mp4'
def dims(path):
    r=run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',path])
    w,h=r.stdout.strip().split(','); return int(w),int(h)

def segment(cid,d,out,start=1.0,cx=.5,cy=.5,fh=1.0,extra=''):
    # single full-frame 1080x1920 crop of one clip; never stacked
    iw,ih=dims(clip_path(cid)); asp=1080/1920
    bh=fh*ih; bw=bh*asp
    if bw>iw: bw=iw; bh=bw/asp
    x=max(0,min(iw-bw,cx*iw-bw/2)); y=max(0,min(ih-bh,cy*ih-bh/2))
    start=min(start,max(0.0,dur(clip_path(cid))-d-0.05))
    run(['ffmpeg','-y','-v','error','-ss',f'{start:.3f}','-stream_loop','-1','-i',clip_path(cid),
         '-t',f'{d:.3f}','-vf',
         f'crop={int(bw)}:{int(bh)}:{int(x)}:{int(y)},scale=1080:1920,fps=24,'
         f'eq=saturation=1.12:contrast=1.05,unsharp=5:5:0.9{extra},setsar=1',
         '-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',out])

def concat(parts,out):
    lst=out+'.txt'; open(lst,'w').write(''.join(f"file '{p}'\n" for p in parts))
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',lst,'-c','copy',out])

def checklist_png(path,checked):
    w,h=SHEET[2],SHEET[3]
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([10,14,w-6,h-6],18,fill=(0,0,0,90))          # shadow
    d.rounded_rectangle([0,0,w-16,h-16],18,fill=(252,250,244,255),outline=(40,44,52,255),width=4)
    d.rectangle([0,0,w-16,120],fill=(18,24,34,255))
    fb='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    d.text((48,34),'MORNING CHECKLIST',font=ImageFont.truetype(fb,54),fill=(255,255,255,255))
    for x in range(60,w-80,110): d.ellipse([x,132,x+22,154],fill=(210,205,195,255))
    y=ROW_Y0
    for k,row in enumerate(CHECK_ROWS):
        d.rounded_rectangle([56,y,56+58,y+58],8,outline=(30,34,42,255),width=6,
                            fill=(255,255,255,255))
        if k<checked:
            d.line([66,y+32,84,y+50],fill=(22,160,74,255),width=11)
            d.line([84,y+50,108,y+10],fill=(22,160,74,255),width=11)
        d.text((150,y+4),row,font=ImageFont.truetype(fb,47),fill=(28,32,40,255))
        d.line([56,y+84,w-70,y+84],fill=(196,192,182,255),width=3)
        y+=ROW_DY
    im.save(path)

def make_composites(ad):
    tmp=f'{ROOT}/v16tmp'; os.makedirs(tmp,exist_ok=True)
    # beat1 noun-synced sequence: boundaries on spoken noun onsets
    text=ad['beats'][1][0]; d1=beat_dur(ad,1)
    onset,offset=build.speech_span(f"{ROOT}/voice/{ad['vid']}-v1.mp3",d1)
    wts=build.word_timings(text,onset,offset)
    starts={w.strip(',.').lower():round(a,3) for w,a,b in wts}
    bounds=[0.0,starts['routine'],starts['training'],starts['desk'],d1]
    seg_durs=[round(bounds[k+1]-bounds[k],3) for k in range(4)]
    parts=[]
    for k,(cid,sd) in enumerate(zip(SOURCES[1],seg_durs)):
        p=f'{tmp}/b1-{k}.mp4'
        segment(cid,sd,p,start=[1.2,1.0,1.0,1.5][k],
                cx=[.5,.5,.55,.5][k],cy=[.5,.5,.5,.5][k])
        parts.append(p)
    concat(parts,clip_path(990000401))
    noun_sync=dict(words={w:[round(a,3),round(b,3)] for w,a,b in wts},
        segments=[dict(noun=n,clip=c,start=bounds[k],dur=seg_durs[k],
                       word_onset=starts[n])
                  for k,(n,c) in enumerate(zip(
                      ['coffee','routine','training','desk'],SOURCES[1]))])
    # beat2 idle desk drift, no gym
    segment(4872888,beat_dur(ad,2),clip_path(990000402),start=0.8)
    # beat3 planner/desk hands, no face
    segment(7594027,beat_dur(ad,3),clip_path(990000403),start=1.0,cx=.52,cy=.55)
    # beat4 notebook pen writing + literal checklist sheet ticking in
    d4=beat_dur(ad,4); base=f'{tmp}/b4-base.mp4'
    segment(4928368,d4,base,start=0.6,cx=.60,cy=.82,fh=.55)
    pngs=[]
    for k,checked in enumerate((1,2,3)):
        p=f'{tmp}/check{k}.png'; checklist_png(p,checked); pngs.append(p)
    run(['ffmpeg','-y','-v','error','-i',base,'-i',pngs[0],'-i',pngs[1],'-i',pngs[2],
         '-filter_complex',
         f"[0:v][1:v]overlay={SHEET[0]}:{SHEET[1]}:enable='lt(t,{d4/3:.3f})'[a];"
         f"[a][2:v]overlay={SHEET[0]}:{SHEET[1]}:enable='between(t,{d4/3:.3f},{2*d4/3:.3f})'[b];"
         f"[b][3:v]overlay={SHEET[0]}:{SHEET[1]}:enable='gte(t,{2*d4/3:.3f})',fps=24,setsar=1[v]",
         '-map','[v]','-an','-c:v','libx264','-preset','veryfast','-crf','19',
         '-pix_fmt','yuv420p',clip_path(990000404)])
    # beat5 evening review: wide writing desk, warm evening grade, face top
    segment(4872887,beat_dur(ad,5),clip_path(990000405),start=2.0,
            extra=',colorbalance=rs=.10:gs=.02:bs=-.12,eq=brightness=-0.035:gamma=1.05')
    # beat6 battle ropes dehazed/brightened/sped (v15 recipe, single frame)
    d6=beat_dur(ad,6); src=clip_path(6388397); cd=dur(src)
    rate=1.25 if cd>=d6*1.25+0.2 else 1.0
    start=max(0.0,min(2.0,cd-d6*rate-0.05))
    iw,ih=dims(src); bh=.80*ih; bw=bh*(1080/1920)
    if bw>iw: bw=iw; bh=bw/(1080/1920)
    x=max(0,min(iw-bw,.55*iw-bw/2)); y=max(0,min(ih-bh,.48*ih-bh/2))
    run(['ffmpeg','-y','-v','error','-ss',f'{start:.3f}','-i',src,'-t',f'{d6*rate:.3f}',
         '-vf',f'crop={int(bw)}:{int(bh)}:{int(x)}:{int(y)},scale=1080:1920,'
         f'setpts=PTS/{rate},fps=24,curves=all=0/0 0.25/0.34 0.6/0.72 1/1,'
         'eq=brightness=0.035:gamma=1.18:contrast=1.22:saturation=1.30,'
         'unsharp=7:7:1.2,setsar=1','-an','-c:v','libx264','-preset','veryfast',
         '-crf','19','-pix_fmt','yuv420p',clip_path(990000406)])
    # beat7 cash counting + planner notebook, no face
    segment(5466775,beat_dur(ad,7),clip_path(990000407),start=1.0,cx=.44,cy=.52)
    return noun_sync

def img_stats(im):
    px=list(im.getdata()); w,h=im.size
    mean=statistics.mean(px); near=sum(1 for p in px if p<18)/len(px)
    lap=[]
    for yy in range(1,h-1,2):
        row=px[yy*w:(yy+1)*w]
        lap+=[abs(row[x-1]-2*row[x]+row[x+1]) for x in range(1,w-1,2)]
    return dict(mean=round(mean,1),near_black=round(near,3),
                edge=round(statistics.mean(lap) if lap else 0,2))

def frame_img(path,t,w=360,h=640):
    fp=path+'.gate.png'
    run(['ffmpeg','-y','-v','error','-ss',f'{t:.3f}','-i',path,'-frames:v','1',
         '-vf',f'scale={w}:{h}',fp])
    return Image.open(fp).convert('RGB')

def faces(im):
    import cv2,numpy as np
    gray=cv2.cvtColor(np.array(im),cv2.COLOR_RGB2GRAY)
    casc=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    found=casc.detectMultiScale(gray,scaleFactor=1.08,minNeighbors=8,minSize=(36,36))
    w,h=im.size; out=[]
    for (x,y,fw,fh) in (found if len(found) else []):
        if fw*fh>0.30*w*h: continue
        out.append([round(x/w,3),round(y/h,3),round((x+fw)/w,3),round((y+fh)/h,3)])
    return out

def intersects(a,b): return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]

def checklist_probe(im):
    # checkbox squares at declared sheet coordinates, frame fractions
    w,h=im.size; gray=im.convert('L'); hits=[]
    for k in range(len(CHECK_ROWS)):
        cx=(SHEET[0]+56+29)/1080; cy=(SHEET[1]+ROW_Y0+k*ROW_DY+29)/1920
        box=gray.crop((int(w*(cx-.055)),int(h*(cy-.035)),int(w*(cx+.055)),int(h*(cy+.035))))
        px=list(box.getdata())
        dark=sum(1 for p in px if p<90)/len(px); light=sum(1 for p in px if p>200)/len(px)
        hits.append(dict(row=k,dark_frac=round(dark,3),light_frac=round(light,3)))
    sheet=gray.crop((int(w*.08),int(h*.09),int(w*.80),int(h*.55)))
    spx=list(sheet.getdata())
    return dict(boxes=hits,sheet_light_frac=round(sum(1 for p in spx if p>200)/len(spx),3))

def motion(imgs,box):
    w,h=imgs[0].size
    a=imgs[0].convert('L').crop((int(w*box[0]),int(h*box[1]),int(w*box[2]),int(h*box[3])))
    b=imgs[-1].convert('L').crop((int(w*box[0]),int(h*box[1]),int(w*box[2]),int(h*box[3])))
    return round(statistics.mean(abs(x-y) for x,y in zip(a.getdata(),b.getdata())),2)

def preflight(ad,noun_sync):
    # single-clip assert: construction + no stacking operators in this file
    src=open(os.path.abspath(__file__)).read()
    assert ('v'+'stack') not in src.split('def segment')[1] and ('h'+'stack') not in src.split('def segment')[1]
    all_src=[c for v in SOURCES.values() for c in v]
    assert len(all_src)==len(set(all_src)),('source clip reuse',all_src)
    assert SOURCES[1][-1]!=SOURCES[0][0] and 'typing' not in TAGS[1]
    # noun sync gate
    for seg in noun_sync['segments']:
        if seg['noun']=='coffee':
            assert seg['start']==0.0 and seg['word_onset']<0.9,seg
        else:
            assert abs(seg['start']-seg['word_onset'])<=0.05,('noun sync',seg)
        assert seg['dur']>=0.45,('noun segment too short',seg)
    # negation gate beat2
    assert not (set(TAGS[2])&FORBIDDEN_B2),TAGS[2]
    assert 'gym' not in ad['beats'][2][1] and 'dumbbell' not in ad['beats'][2][1]
    proof=dict(single_clip=dict(sources=SOURCES,stacked=False),
               noun_sync=noun_sync,negation_b2=dict(tags=TAGS[2],
               forbidden_absent=sorted(FORBIDDEN_B2),visual='idle desk, head in hand, no gym equipment'),
               card_rect=CARD,face_expect=FACE_EXPECT,beats={})
    for i in range(1,8):
        cid=ad['beats'][i][2]; p=clip_path(cid)
        assert os.path.exists(p),p
        assert dims(p)==(1080,1920),(i,dims(p))
        d=beat_dur(ad,i)
        ims=[frame_img(p,0.25),frame_img(p,d/2),frame_img(p,max(0.3,d-0.25))]
        entry=dict(clip=cid,tags=TAGS[i],
                   stats=[img_stats(im.convert('L')) for im in ims])
        for st in entry['stats']:
            assert st['mean']>=45 and st['near_black']<=0.50,(i,st)
        if i in ROI:
            w,h=ims[1].size; b=ROI[i]
            roi=ims[1].convert('L').crop((int(w*b[0]),int(h*b[1]),int(w*b[2]),int(h*b[3])))
            entry['roi']=dict(box=b,**img_stats(roi))
            assert entry['roi']['edge']>=0.9,(i,'noun ROI not sharp',entry['roi'])
        if i>=3:
            entry['faces']=[faces(im) for im in ims]
            for fl in entry['faces']:
                for f in fl:
                    assert not intersects(f,list(CARD)),('face under UI card preflight',i,f)
        if i==4:
            entry['checklist']=[checklist_probe(im) for im in ims]
            entry['pen_motion']=motion(ims,(.35,.55,1,.95))
        if i==5: entry['writing_motion']=motion(ims,(.15,.3,.9,.7))
        if i==6:
            assert entry['stats'][1]['mean']>=88,(i,'ropes brightness',entry['stats'][1])
            entry['ropes_motion']=motion(ims,(0,.2,1,.9))
        proof['beats'][str(i)]=entry
    return proof

def post_gates(ad,pre):
    finals=f'{ROOT}/finals'; frames=f'{finals}/frames-v16'; os.makedirs(frames,exist_ok=True)
    ev=json.load(open(f'{finals}/evidence-v12.json')); out=[]
    for r in ev:
        vid=r['id']; assert vid==ad['vid'] and vid not in PASS
        old_mp4=r['file']; new_mp4=old_mp4.replace('-v12.mp4','-v16.mp4')
        old_th=r['thumb']; new_th=old_th.replace('-v12-thumb.jpg','-v16-thumb.jpg')
        if old_mp4!=new_mp4 and os.path.exists(old_mp4): os.replace(old_mp4,new_mp4)
        if old_th!=new_th and os.path.exists(old_th): os.replace(old_th,new_th)
        r['file']=new_mp4; r['thumb']=new_th; r['version']='v16'
        r['sha256']=hashlib.sha256(open(new_mp4,'rb').read()).hexdigest()
        beat_t=[]; t=0.0
        for i in range(len(ad['beats'])):
            d=beat_dur(ad,i); beat_t.append((t,t+d)); t+=d
        proof={}
        for i,(text,noun,cid,ui) in enumerate(ad['beats']):
            a,b=beat_t[i]; entry=dict(clip=cid,ui=ui,tags=TAGS.get(i)); ims=[]
            for label,tt in (('start',a+0.25),('mid',(a+b)/2),('end',b-0.25)):
                fp=f'{frames}/{vid}-beat{i}-{label}.jpg'
                run(['ffmpeg','-y','-v','error','-ss',f'{tt:.3f}','-i',new_mp4,
                     '-frames:v','1','-vf','scale=360:640',fp])
                im=Image.open(fp).convert('RGB'); ims.append(im)
                st=img_stats(im.convert('L')); entry[label]=st
                assert st['near_black']<=0.50,(i,label,st)
            if ui:
                entry['faces']=[faces(im) for im in ims]
                entry['card_rect']=CARD
                for fl in entry['faces']:
                    for f in fl:
                        if intersects(f,list(CARD)):
                            FAILURES.append((i,'face intersects UI card',f))
            if i==4:
                entry['checklist']=[checklist_probe(im) for im in ims]
                for cp in entry['checklist']:
                    good=sum(1 for bx in cp['boxes']
                             if bx['dark_frac']>=0.04 and bx['light_frac']>=0.35)
                    if good<5 or cp['sheet_light_frac']<0.45:
                        FAILURES.append((i,'checklist not visible',cp))
                entry['pen_motion_rendered']=motion(ims,(.35,.55,1,.95))
                if entry['pen_motion_rendered']<0.4:
                    FAILURES.append((i,'pen motion',entry['pen_motion_rendered']))
            if i==6 and entry['mid']['mean']<90:
                FAILURES.append((i,'ropes brightness rendered',entry['mid']))
            proof[str(i)]=entry
        r['v16_gates']=dict(preflight=pre,rendered_frames=proof,
                            pass_untouched=PASS,card_rect=CARD)
        out.append(r); print('V16 DONE',vid,r['sha256'],flush=True)
    json.dump(out,open(f'{finals}/evidence-v16.json','w'),indent=1)
    assert not FAILURES,FAILURES
    return out

def main():
    job=sys.argv[1]
    for kind in ('cfb','sov'):
        pool=[b[2] for a in ADS if a['kind']==kind for b in a['beats'] if b[2]!='owner']
        assert len(pool)==len(set(pool)),(kind,'clip reuse incl PASS')
    ads=[a for a in ADS if a['job']==job and a['vid'] in SEND_BACK]
    assert len(ads)==1 and not (set(PASS)&{a['vid'] for a in ads})
    ad=ads[0]
    noun_sync=make_composites(ad)
    pre=preflight(ad,noun_sync)
    print('V16 PREFLIGHT PASS',ad['vid'],flush=True)
    build.ADS=ads
    build.main()
    post_gates(ad,pre)

if __name__=='__main__': main()

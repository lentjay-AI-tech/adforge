import subprocess,os,json,hashlib,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scripts import ADS,CFB_CLIPS,SOV_CLIPS
from PIL import Image,ImageDraw,ImageFont
ROOT=os.path.dirname(os.path.abspath(__file__)); W,H=720,1280
PRES={'cfb':f'{ROOT}/presenter-cfb.jpg','sov':f'{ROOT}/presenter-sov.jpg'}
def run(c,**k):
 r=subprocess.run(c,capture_output=True,text=True,**k)
 if r.returncode: print('FAIL',c[:3],r.stderr[-800:]); raise SystemExit(1)
 return r
def dur(f): return float(run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]).stdout)
FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def ui_png(title,sub,path,accent):
 im=Image.new('RGBA',(940,430),(8,10,14,235)); d=ImageDraw.Draw(im)
 d.rounded_rectangle([4,4,936,426],36,outline=accent,width=6)
 d.text((48,42),sub,font=ImageFont.truetype(FB,44),fill=accent)
 words=title.split(); lines=[]; cur=''
 for w in words:
  if len(cur+' '+w)>18: lines.append(cur);cur=w
  else: cur=(cur+' '+w).strip()
 lines.append(cur)
 y=118
 for L in lines[:2]: d.text((48,y),L,font=ImageFont.truetype(FB,84),fill=(255,255,255)); y+=104
 for i in range(4):
  yy=330+i*0
 d.rounded_rectangle([48,352,892,386],17,fill=(50,55,65))
 d.rounded_rectangle([48,352,48+int(844*0.78),386],17,fill=accent)
 im.save(path)
def thumb(ad,path):
 im=Image.open(PRES[ad['kind']]).convert('RGB').resize((1080,1920)); d=ImageDraw.Draw(im,'RGBA')
 d.rectangle([0,0,1080,470],fill=(0,0,0,165))
 y=36
 for L in ad['thumb'].split('\n'):
  f=ImageFont.truetype(FB,118); tw=d.textlength(L,font=f)
  d.text(((1080-tw)/2,y),L,font=f,fill=(255,210,40),stroke_width=6,stroke_fill=(0,0,0)); y+=150
 d.rectangle([0,1920-150,1080,1920],fill=(0,0,0,200))
 lab='CLOSED FOR BUSINESS' if ad['kind']=='cfb' else 'THE SOVEREIGN SYSTEM'
 f=ImageFont.truetype(FB,62); tw=d.textlength(lab,font=f); d.text(((1080-tw)/2,1920-118),lab,font=f,fill=(255,255,255))
 im.save(path,quality=88)
def ass_time(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
results=[]
for ad in [a for a in ADS if a['job']==sys.argv[1]]:
 vid=ad['vid']; wd=f"{ROOT}/work-{vid}"; os.makedirs(wd,exist_ok=True)
 clips=CFB_CLIPS if ad['kind']=='cfb' else SOV_CLIPS
 # voice per beat
 beat_t=[]; t=0.0; audios=[]
 for i,(text,noun,ui) in enumerate(ad['beats']):
  a=f'{ROOT}/voice/{vid}-v{i}.mp3'
  if not os.path.exists(a):
   run(['/opt/hatch/bin/tts','speak','--voice','avocado_v2:vincent','--speed','138','--text',text,'--output',a])
  d=dur(a); beat_t.append((t,t+d)); audios.append(a); t+=d
 total=t+0.35
 words=sum(len(b[0].split()) for b in ad['beats'])
 print(vid,'words',words,'dur',round(total,2),'wpm',round(words/total*60),flush=True)
 # audio concat tight + pad
 lst=f'{wd}/alist.txt'; open(lst,'w').write(''.join(f"file '{a}'\n" for a in audios))
 run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',lst,'-af',f'apad=whole_dur={total:.3f},loudnorm=I=-14:TP=-1.5:LRA=11','-ar','48000',f'{wd}/voice.wav'])
 # visual slots 2.2s
 slots=[]; st=0.0; ci={}
 while st<total-0.1:
  # beat at st
  bi=max([i for i,(a,b) in enumerate(beat_t) if a<=st+0.01],default=0)
  noun=ad['beats'][bi][1]
  dur_s=min(2.4,total-st)
  if dur_s<1.2 and slots: slots[-1]=(*slots[-1][:2],slots[-1][2]+dur_s); break
  slots.append((st,noun,dur_s)); st+=dur_s
 slots=[(st,('presenter' if st<beat_t[0][1] or st+ds>beat_t[-1][0] else noun),ds) for st,noun,ds in slots]
 inputs=[]; filt=[]; ci2={}
 for si,(st,noun,ds) in enumerate(slots):
  if noun=='presenter':
   inputs+=['-i',PRES[ad['kind']]]
   filt.append(f"[{si}:v]scale=720:1280,zoompan=z='1+0.08*on/{int(ds*24)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(ds*24)}:s={W}x{H}:fps=24,setsar=1,trim=duration={ds:.3f},setpts=PTS-STARTPTS[v{si}]")
  else:
   pool=clips[noun]; k=ci2.get(noun,0); ci2[noun]=k+1; cid=pool[k%len(pool)]; off=1.0+(k*2.7)%5
   inputs+=['-ss',str(off),'-t',f'{ds:.3f}','-i',f'{ROOT}/clips/{cid}.mp4']
   filt.append(f"[{si}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=24,eq=saturation=1.12:contrast=1.05,setsar=1,setpts=PTS-STARTPTS[v{si}]")
   slots[si]=(st,noun,ds,cid)
 filt.append(''.join(f'[v{i}]' for i in range(len(slots)))+f'concat=n={len(slots)}:v=1:a=0[base]')
 # UI overlays + captions ASS
 accent=(255,190,40) if ad['kind']=='cfb' else (90,200,255)
 sub='CLOSED FOR BUSINESS SCORECARD' if ad['kind']=='cfb' else 'THE SOVEREIGN SYSTEM'
 last='base'; ui_used=[]; nslot=len(slots)
 for i,(text,noun,ui) in enumerate(ad['beats']):
  if ui:
   p=f'{wd}/ui{i}.png'; ui_png(ui,sub,p,accent); Image.open(p).resize((626,287)).save(p); inputs+=['-i',p]; idx=nslot+len(ui_used)
   a,b=beat_t[i]; filt.append(f"[{last}][{idx}:v]overlay=47:73:enable='between(t,{a:.2f},{b:.2f})'[u{i}]"); last=f'u{i}'; ui_used.append(ui)
 # captions 1-2 words lower third
 lines=['[Script Info]','ScriptType: v4.00+',f'PlayResX: {W}',f'PlayResY: {H}','[V4+ Styles]',
 'Style: Cap,DejaVu Sans,64,&H00FFFFFF,&H000000FF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,7,3,2,40,40,220,1',
 'Style: Cred,DejaVu Sans,30,&H00CCCCCC,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,1,1,24,24,24,1','[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
 for i,(text,noun,ui) in enumerate(ad['beats']):
  a,b=beat_t[i]; ws=text.split(); chunks=[' '.join(ws[j:j+3]) for j in range(0,len(ws),3)]
  tot=sum(len(c) for c in chunks); ct=a
  for c in chunks:
   cd=(b-a)*len(c)/tot
   lines.append(f"Dialogue: 0,{ass_time(ct)},{ass_time(ct+cd)},Cap,,0,0,0,,{c.upper()}")
   ct+=cd
 lines.append(f"Dialogue: 0,{ass_time(2.6)},{ass_time(total-2.6)},Cred,,0,0,0,,Footage: Pexels")
 open(f'{wd}/cap.ass','w').write('\n'.join(lines))
 os.makedirs(f'{ROOT}/finals',exist_ok=True); out=f"{ROOT}/finals/{ad['job']}-ad-{vid}-v9.mp4"
 filt.append(f"[{last}]ass={wd}/cap.ass[vout]")
 run(['ffmpeg','-y','-v','error']+inputs+['-i',f'{wd}/voice.wav','-filter_complex',';'.join(filt),'-map','[vout]','-map',f'{nslot+len(ui_used)}:a','-t',f'{total:.3f}','-c:v','libx264','-preset','ultrafast','-crf','23','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',out])
 th=f"{ROOT}/finals/{ad['job']}-ad-{vid}-v9-thumb.jpg"; thumb(ad,th)
 sha=hashlib.sha256(open(out,'rb').read()).hexdigest()
 # gates: occupancy/motion, FIT, silence, runtime, filler, price, thumb
 import re
 sil=run(['ffmpeg','-i',out,'-af','silencedetect=noise=-45dB:d=0.4','-f','null','-']).stderr
 sild=[float(x) for x in re.findall(r'silence_duration: ([0-9.]+)',sil)]
 fr=[]
 for tt in (total*0.3,total*0.3+1.0,total*0.7):
  fp=f'{wd}/gate{len(fr)}.png'; run(['ffmpeg','-y','-v','error','-ss',str(tt),'-i',out,'-frames:v','1','-vf','scale=72:128',fp]); fr.append(list(Image.open(fp).convert('L').getdata()))
 import statistics as st_
 occ=all(st_.pstdev(f)>12 and 8<st_.mean(f)<248 for f in fr)
 motion=sum(abs(a-b) for a,b in zip(fr[0],fr[1]))/len(fr[0])
 filler=sum((' '+b[0].lower()+' ').count(w) for b in ad['beats'] for w in (' honestly ',' um ',' uh ',' you know ',' like,'))
 gates=dict(occupancy=bool(occ),motion=round(motion,2),fit=all(n in [b[1] for b in ad['beats']] for _,n,_ in [(a,b,c) for a,b,c,*_ in slots]) and slots[0][1]=='presenter' and slots[-1][1]=='presenter',max_silence=round(max(sild) if sild else 0,2),runtime_le40=dur(out)<=40,filler=filler,price_ok=('$299' in ' '.join(b[0] for b in ad['beats'])) if ad['kind']=='sov' else True,thumb_presenter_pct=round((1920-470-150)/1920*100,1))
 gates['pass']=bool(gates['occupancy'] and motion>1.5 and gates['fit'] and gates['max_silence']<=1.5 and gates['runtime_le40'] and filler<=2 and gates['price_ok'] and gates['thumb_presenter_pct']>=60)
 print('GATES',vid,gates,flush=True); assert gates['pass'],gates
 results.append(dict(gates=gates,job=ad['job'],id=vid,file=out,thumb=th,sha256=sha,seconds=round(dur(out),2),words=words,wpm=round(words/total*60),slots=[list(s) for s in slots],ui=ui_used,script=' '.join(b[0] for b in ad['beats'])))
 print('DONE',vid,sha[:12],results[-1]['seconds'],flush=True)
json.dump(results,open(f'{ROOT}/finals/evidence-v9.json','w'),indent=1)
print(json.dumps([{k:r[k] for k in ('job','id','sha256','seconds','words','wpm')} for r in results],indent=1))

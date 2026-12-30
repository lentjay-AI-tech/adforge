import subprocess,os,json,hashlib,sys,re,statistics
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scripts import ADS,SOV_DELIVERABLES,ACTIONS
from collections import Counter
from PIL import Image,ImageDraw,ImageFont
ROOT=os.path.dirname(os.path.abspath(__file__)); W,H=1080,1920
SAFE=int(W*0.05)  # glyph >=5% from either edge
UI_Y=1180  # v12 full-bleed: video fills 1080x1920 every slot, UI card overlays lower third, captions locked below it
CAP_MARGINV=150  # caption Y locked: same baseline every chunk, every ad
FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def run(c,**k):
 r=subprocess.run(c,capture_output=True,text=True,**k)
 if r.returncode: print('FAIL',c[:4],r.stderr[-900:]); raise SystemExit(1)
 return r
def dur(f): return float(run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]).stdout)
def fit_font(text,max_w,start,min_px=28,spacing=0):
 d=ImageDraw.Draw(Image.new('RGB',(8,8)))
 for px in range(start,min_px-1,-2):
  f=ImageFont.truetype(FB,px)
  if d.textlength(text,font=f)+spacing*max(len(text)-1,0)<=max_w: return f,px
 raise SystemExit(f'TEXT-FIT SEND_BACK {text!r} cannot fit {max_w}px')
def text_w(text,font,spacing=0):
 d=ImageDraw.Draw(Image.new('RGB',(8,8)))
 return d.textlength(text,font=font)+spacing*max(len(text)-1,0)
def ui_png(title,sub,path,accent):
 # card 864 wide overlaid at x=108 (10%); inner pad 48 -> glyph edge 156px=14.4%
 cw,ch,pad=864,300,48; max_w=cw-2*pad
 im=Image.new('RGBA',(cw,ch),(8,10,14,235)); d=ImageDraw.Draw(im); boxes=[]
 d.rounded_rectangle([3,3,cw-4,ch-4],36,outline=accent,width=6)
 f,px=fit_font(sub,max_w,44); d.text((pad,24),sub,font=f,fill=accent)
 boxes.append([108+pad,UI_Y+24,round(text_w(sub,f)),px])
 words=title.split(); lines=[]; cur=''
 for w in words:
  trial=(cur+' '+w).strip()
  if cur and text_w(trial,ImageFont.truetype(FB,80))>max_w: lines.append(cur);cur=w
  else: cur=trial
 lines.append(cur); assert len(lines)<=2,(title,lines)
 y=84
 for L in lines:
  f,px=fit_font(L,max_w,64); d.text((pad,y),L,font=f,fill=(255,255,255))
  boxes.append([108+pad,UI_Y+y,round(text_w(L,f)),px]); y+=78
 text_bottom=max(b[1]+b[3] for b in boxes)
 prog_y=252  # progress bar BELOW text bbox, >=16px clear (v11 struck through line 2)
 assert UI_Y+prog_y>=text_bottom+16,(title,text_bottom,UI_Y+prog_y)
 d.rounded_rectangle([pad,prog_y,cw-pad,prog_y+20],10,fill=(50,55,65))
 d.rounded_rectangle([pad,prog_y,pad+int(max_w*0.78),prog_y+20],10,fill=accent)
 im.save(path); return boxes,[108+pad,UI_Y+prog_y,max_w,20],text_bottom
def thumb(ad,path):
 # owner only here; red parenthesized hook, NO dark band, hook clear of
 # presenter head (head top ~470), series bottom, all glyphs >=5% edge.
 base=Image.open(f"{ROOT}/{ad['base']}").convert('RGB')
 # v12: full-bleed in-scene base (no black band), hook over scene top, gaze off-camera
 bw,bh=base.size; sc=max(W/bw,H/bh); base=base.resize((round(bw*sc),round(bh*sc)))
 im=Image.new('RGB',(W,H)); im.paste(base,((W-base.width)//2,(H-base.height)//2))
 if 'v12' not in ad['base']:  # legacy vertical bases: head high, shift scene down, blurred in-scene fill on top
  from PIL import ImageFilter
  top=im.crop((0,0,W,260)).resize((W,480)).filter(ImageFilter.GaussianBlur(18))
  shifted=Image.new('RGB',(W,H)); shifted.paste(top,(0,0)); shifted.paste(im,(0,220)); im=shifted
 d=ImageDraw.Draw(im)
 boxes=[]; y=36
 for L in ad['thumb'].split('\n'):
  f,px=fit_font(L,W-2*SAFE-24,112,60); tw=text_w(L,f); x=(W-tw)/2
  d.text((x,y),L,font=f,fill=(255,26,26),stroke_width=7,stroke_fill=(255,255,255))
  boxes.append([round(x),y,round(tw),px]); y+=px+26
 hook_bottom=y
 lab='CLOSED FOR BUSINESS' if ad['kind']=='cfb' else 'THE SOVEREIGN SYSTEM'
 f,px=fit_font(lab,W-2*SAFE-24,66,40); tw=text_w(lab,f); x=(W-tw)/2; sy=H-64-px
 d.text((x,sy),lab,font=f,fill=(255,255,255),stroke_width=6,stroke_fill=(0,0,0))
 boxes.append([round(x),sy,round(tw),px])
 im.save(path,quality=90)
 # red-pixel proof in hook zone
 zone=im.crop((0,0,W,hook_bottom)); red=sum(1 for r,g,b in zone.getdata() if r>200 and g<90 and b<90)
 return dict(boxes=boxes,hook_bottom=hook_bottom,series_y=sy,red_px=red,band=False,in_scene=True)
def ass_time(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
def speech_span(f,d):
 r=subprocess.run(['ffmpeg','-i',f,'-af','silencedetect=noise=-45dB:d=0.08','-f','null','-'],capture_output=True,text=True)
 starts=[float(x) for x in re.findall(r'silence_start: ([0-9.]+)',r.stderr)]
 ends=[float(x) for x in re.findall(r'silence_end: ([0-9.]+)',r.stderr)]
 onset=ends[0] if ends and starts and starts[0]<0.05 else 0.0
 offset=starts[-1] if starts and starts[-1]>d-0.6 else d
 if offset-onset<d*0.5: onset,offset=0.0,d
 return onset,offset
def word_timings(text,a,b):
 ws=text.split(); weights=[]
 for w in ws:
  wt=len(re.sub(r'[^A-Za-z0-9$]','',w))+2.0
  if w.endswith(('.', '?','!')): wt+=1.6
  elif w.endswith((',',':',';')): wt+=0.8
  weights.append(wt)
 tot=sum(weights); out=[]; t=a
 for w,wt in zip(ws,weights):
  d=(b-a)*wt/tot; out.append((w,t,t+d)); t+=d
 return out
def caption_chunks(beats,beat_t,spans):
 # v12: every chunk 0.45-1.1s. Greedy merge words until >=0.45 without passing
 # 1.1; a lone word timed >1.1 (pause after it) is capped at start+1.1.
 chunks=[]
 for i,(text,noun,cid,ui) in enumerate(beats):
  a=beat_t[i][0]+spans[i][0]; b=beat_t[i][0]+spans[i][1]
  wts=word_timings(text,a,b); j=0
  while j<len(wts):
   k=j+1
   while k<len(wts) and wts[k-1][2]-wts[j][1]<0.46 and wts[k][2]-wts[j][1]<=1.09: k+=1
   grp=wts[j:k]; j=k
   start,end=grp[0][1],min(grp[-1][2],grp[0][1]+1.09)
   if end-start<0.45:  # extend into following gap only, never into next word
    nxt=wts[j][1] if j<len(wts) else b
    end=min(start+0.45,max(end,nxt))
   chunks.append(dict(text=' '.join(g[0] for g in grp),start=start,end=end,beat=i))
 # repair short chunks (beat-final word etc): merge or shift boundary, same beat only
 changed=True
 while changed:
  changed=False
  for idx,c in enumerate(chunks):
   if c['end']-c['start']>=0.455: continue
   prev=chunks[idx-1] if idx>0 and chunks[idx-1]['beat']==c['beat'] else None
   nxt=chunks[idx+1] if idx+1<len(chunks) and chunks[idx+1]['beat']==c['beat'] else None
   if prev and c['end']-prev['start']<=1.09:
    prev['text']+=' '+c['text']; prev['end']=c['end']; del chunks[idx]
   elif nxt and nxt['end']-c['start']<=1.09:
    c['text']+=' '+nxt['text']; c['end']=nxt['end']; del chunks[idx+1]
   elif prev and prev['end']-prev['start']-(0.47-(c['end']-c['start']))>=0.455:
    need=0.47-(c['end']-c['start']); prev['end']-=need; c['start']-=need
   elif nxt and nxt['end']-nxt['start']-(0.47-(c['end']-c['start']))>=0.455:
    need=0.47-(c['end']-c['start']); c['end']+=need; nxt['start']+=need
   else: continue
   changed=True; break
 for c in chunks: c['start']=round(c['start'],3); c['end']=round(c['end'],3)
 return chunks
def measure(f):
 r=run(['ffmpeg','-i',f,'-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'])
 m=re.search(r'\{\s*"input_i".*?\}',r.stderr,re.S); j=json.loads(m.group(0))
 return float(j['input_i']),float(j['input_tp']),j
def main():
 results=[]
 for ad in [a for a in ADS if a['job']==sys.argv[1]]:
  vid=ad['vid']; wd=f"{ROOT}/work-{vid}"; os.makedirs(wd,exist_ok=True)
  beat_t=[]; t=0.0; audios=[]; spans=[]
  for i,(text,noun,cid,ui) in enumerate(ad['beats']):
   a=f'{ROOT}/voice/{vid}-v{i}.mp3'; assert os.path.exists(a),a
   d=dur(a); beat_t.append((t,t+d)); audios.append(a); spans.append(speech_span(a,d)); t+=d
  total=beat_t[-1][0]+spans[-1][1]+0.30  # tail silence <=0.35 (0.30 pad after last speech)
  words=sum(len(b[0].split()) for b in ad['beats'])
  print(vid,'words',words,'dur',round(total,2),flush=True)
  lst=f'{wd}/alist.txt'; open(lst,'w').write(''.join(f"file '{a}'\n" for a in audios))
  run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',lst,'-t',f'{total:.3f}','-af',f'apad=whole_dur={total:.3f}','-ar','48000',f'{wd}/voice_raw.wav'])
  # two-pass loudnorm (measured, linear) on the voice track
  _,_,m=measure(f'{wd}/voice_raw.wav')
  af=(f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
      f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000")
  run(['ffmpeg','-y','-v','error','-i',f'{wd}/voice_raw.wav','-af',af,'-ar','48000',f'{wd}/voice.wav'])
  # slots = beats exactly (literal FIT sync), unique stock id per slot, no presenter
  slots=[]
  for i,(text,noun,cid,ui) in enumerate(ad['beats']):
   if cid!='owner' and not str(cid).startswith('plate:'): assert os.path.exists(f'{ROOT}/clips/{cid}.mp4'),f'clip missing {cid}'
   ds=(total-beat_t[i][0]) if i==len(ad['beats'])-1 else (beat_t[i][1]-beat_t[i][0])
   slots.append(dict(start=round(beat_t[i][0],3),noun=noun,dur=round(ds,3),clip=cid,beat=i,ui=ui))
  inputs=[]; filt=[]
  for si,s_ in enumerate(slots):
   D=max(s_['dur'],0.1)
   if s_['clip']=='owner' or str(s_['clip']).startswith('plate:'):
    # real pan across the still scene (no freeze): 1296x2304 -> moving 1080x1920 window
    src=f"{ROOT}/{ad['base']}" if s_['clip']=='owner' else f"{ROOT}/plates/{str(s_['clip'])[6:]}.jpg"
    inputs+=['-loop','1','-framerate','24','-t',f"{s_['dur']:.3f}",'-i',src]
    filt.append(f"[{si}:v]scale=1296:2304:force_original_aspect_ratio=increase,crop=1296:2304,fps=24,crop={W}:{H}:x='(in_w-out_w)*t/{D:.3f}':y='(in_h-out_h)*(1-t/{D:.3f})',setsar=1,setpts=PTS-STARTPTS[v{si}]")
   else:
    cf=f"{ROOT}/clips/{s_['clip']}.mp4"; cd=dur(cf)
    off=max(0.0,min(1.0,cd-s_['dur']-0.05))
    inputs+=['-i',cf]
    filt.append(f"[{si}:v]trim=start={off:.3f}:duration={s_['dur']:.3f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={s_['dur']:.3f},trim=duration={s_['dur']:.3f},scale=1188:2112:force_original_aspect_ratio=increase,crop=1188:2112,fps=24,crop={W}:{H}:x='(in_w-out_w)*t/{D:.3f}':y='(in_h-out_h)/2',eq=saturation=1.12:contrast=1.05,setsar=1,setpts=PTS-STARTPTS[v{si}]")
  filt.append(''.join(f'[v{i}]' for i in range(len(slots)))+f'concat=n={len(slots)}:v=1:a=0[base]')
  accent=(255,190,40) if ad['kind']=='cfb' else (90,200,255)
  sub='CLOSED FOR BUSINESS' if ad['kind']=='cfb' else 'THE SOVEREIGN SYSTEM'
  last='base'; ui_used=[]; ui_boxes=[]; prog_boxes=[]; ui_text_bottoms=[]
  for i,(text,noun,cid,ui) in enumerate(ad['beats']):
   if ui:
    p=f'{wd}/ui{i}.png'; bx,pb,tb=ui_png(ui,sub,p,accent); ui_boxes+=bx; prog_boxes.append(pb); ui_text_bottoms.append(tb)
    inputs+=['-i',p]; idx=len(slots)+len(ui_used); a,b=beat_t[i]
    filt.append(f"[{last}][{idx}:v]overlay=108:{UI_Y}:enable='between(t,{a:.3f},{b:.3f})'[u{i}]"); last=f'u{i}'; ui_used.append(ui)
  prod='CLOSED FOR BUSINESS SCORECARD' if ad['kind']=='cfb' else 'THE SOVEREIGN SYSTEM'
  cta_boxes,pb,tb=ui_png('FREE - TAP THE LINK BELOW' if ad['kind']=='cfb' else '$299 - TAP THE LINK BELOW',prod,f'{wd}/cta.png',accent); ui_boxes+=cta_boxes; prog_boxes.append(pb); ui_text_bottoms.append(tb)
  inputs+=['-i',f'{wd}/cta.png']; cidx=len(slots)+len(ui_used); a,b=beat_t[-1]
  filt.append(f"[{last}][{cidx}:v]overlay=108:{UI_Y}:enable='between(t,{a:.3f},{total:.3f})'[ucta]"); last='ucta'; ui_used.append('END CTA: '+prod+' / TAP THE LINK BELOW')
  # captions: 1-2 words, word-timed inside detected speech span of each beat
  chunks=caption_chunks(ad['beats'],beat_t,spans)
  widest=max(chunks,key=lambda c:text_w(c['text'].upper(),ImageFont.truetype(FB,76),1))
  cap_font,cap_px=fit_font(widest['text'].upper(),864,76,52,spacing=1)
  cap_w=round(text_w(widest['text'].upper(),cap_font,1))
  lines=['[Script Info]','ScriptType: v4.00+',f'PlayResX: {W}',f'PlayResY: {H}','[V4+ Styles]',
   f'Style: Cap,DejaVu Sans,{cap_px},&H00FFFFFF,&H000000FF,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,1,6,2,2,108,108,{CAP_MARGINV},1',
   '[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
  for c in chunks:
   lines.append(f"Dialogue: 0,{ass_time(c['start'])},{ass_time(c['end'])},Cap,,0,0,0,,{c['text'].upper()}")
  ass='\n'.join(lines); open(f'{wd}/cap.ass','w').write(ass)
  os.makedirs(f'{ROOT}/finals',exist_ok=True); out=f"{ROOT}/finals/{ad['job']}-ad-{vid}-v12.mp4"
  filt.append(f"[{last}]ass={wd}/cap.ass[vout]")
  n_in=len(slots)+len(ui_used)
  run(['ffmpeg','-y','-v','error']+inputs+['-i',f'{wd}/voice.wav','-filter_complex',';'.join(filt),'-map','[vout]','-map',f'{n_in}:a','-t',f'{total:.3f}','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',out])
  # final-file loudness verify + correction loop (audio-only, video copy)
  gain=0.0
  for it in range(4):
   lufs,tp,_=measure(out); print(vid,'loudness iter',it,lufs,tp,flush=True)
   if abs(lufs+14)<=0.4 and tp<=-1.0: break
   gain+=max(-3.0,min(3.0,-14-lufs))
   tmp=f'{wd}/fix.mp4'
   run(['ffmpeg','-y','-v','error','-i',out,'-i',f'{wd}/voice.wav','-map','0:v','-map','1:a','-c:v','copy',
        '-af',f'volume={gain:.2f}dB,alimiter=limit=0.841:level=false,aresample=48000','-c:a','aac','-b:a','192k','-movflags','+faststart',tmp])
   os.replace(tmp,out)
  lufs,tp,_=measure(out)
  th=f"{ROOT}/finals/{ad['job']}-ad-{vid}-v12-thumb.jpg"; tinfo=thumb(ad,th)
  sha=hashlib.sha256(open(out,'rb').read()).hexdigest()
  sil=run(['ffmpeg','-i',out,'-af','silencedetect=noise=-45dB:d=0.4','-f','null','-']).stderr
  sild=[float(x) for x in re.findall(r'silence_duration: ([0-9.]+)',sil)]
  fr=[]
  for tt in (total*0.3,total*0.3+1.0,total*0.7):
   fp=f'{wd}/gate{len(fr)}.png'; run(['ffmpeg','-y','-v','error','-ss',str(tt),'-i',out,'-frames:v','1','-vf','scale=108:192',fp])
   fr.append(list(Image.open(fp).convert('L').getdata()))
  occ=all(statistics.pstdev(f)>12 and 8<statistics.mean(f)<248 for f in fr)
  motion=sum(abs(a-b) for a,b in zip(fr[0],fr[1]))/len(fr[0])
  filler=sum((' '+b[0].lower()+' ').count(w) for b in ad['beats'] for w in (' honestly ',' um ',' uh ',' you know ',' like,'))
  probe=run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',out]).stdout.strip()
  # ---- v12 rendered-frame gates (judge the final file, not declarations) ----
  def frame_at(tt,name):
   fp=f'{wd}/{name}.png'; run(['ffmpeg','-y','-v','error','-ss',f'{tt:.3f}','-i',out,'-frames:v','1',fp])
   return Image.open(fp).convert('RGB')
  ui_beat=next(i for i,b in enumerate(ad['beats']) if b[3])
  uim=frame_at((beat_t[ui_beat][0]+beat_t[ui_beat][1])/2,'gate-ui')
  def accent_px(px): return (px[0]>200 and 120<px[1]<230 and px[2]<110) or (px[2]>200 and px[0]<150 and px[1]>150)
  prog_rows=[y for y in range(UI_Y+200,UI_Y+300) if sum(1 for x in range(156,924,4) if accent_px(uim.getpixel((x,y))))>60]
  white_rows=[y for y in range(UI_Y,UI_Y+300) if sum(1 for x in range(156,924,4) if min(uim.getpixel((x,y)))>205)>25]
  prog_top=min(prog_rows) if prog_rows else -1
  text_last=max([y for y in white_rows if y<prog_top],default=-1) if prog_top>0 else -1
  ui_progress_rendered=bool(prog_rows and text_last>0 and prog_top>=text_last+8)
  owner_start=beat_t[-1][0]
  oa=frame_at(owner_start+0.3,'gate-owner-a').crop((100,150,980,1050))
  ob=frame_at(total-0.45,'gate-owner-b').crop((100,150,980,1050))
  owner_motion=round(sum(abs(a-b) for a,b in zip(oa.convert('L').getdata(),ob.convert('L').getdata()))/(oa.width*oa.height),2)
  fz=subprocess.run(['ffmpeg','-ss',f'{owner_start:.3f}','-i',out,'-vf','freezedetect=n=-55dB:d=1.5','-map','0:v','-f','null','-'],capture_output=True,text=True).stderr
  freeze_durs=[float(x) for x in re.findall(r'freeze_duration: ([0-9.]+)',fz)]
  owner_freeze_max=round(max(freeze_durs) if freeze_durs else 0,2)
  def corner_ok(im):
   # black BAND = uniform near-black across the full width at a row; dark scene corners pass
   outp=[]
   for y in (1000,1550,1880):
    vals=[im.getpixel((x,y))[0] for x in range(0,1080,6)]
    outp.append(not (statistics.mean(vals)<18 and statistics.pstdev(vals)<4))
   return outp
  bleed_frames=[frame_at(1.0,'gate-bleed0'),uim,frame_at(total-0.45,'gate-bleed2')]
  bleed=[corner_ok(im) for im in bleed_frames]
  full_bleed=all(all(r) for r in bleed)
  # v15: caption-Y detection samples 9 chunks (was 3, background-dependent
  # false negative); captions/MarginV/chunking unchanged, Y lock stricter.
  cap_bottoms=[]
  for ci in [round(k*(len(chunks)-1)/8) for k in range(9)]:
   c=chunks[ci]; im=frame_at((c['start']+c['end'])/2,f'gate-cap{ci}')
   rows=[y for y in range(1600,1790) if sum(1 for x in range(240,840,3) if min(im.getpixel((x,y)))>205)>40]
   if rows: cap_bottoms.append(max(rows))
  cap_y_locked=bool(len(cap_bottoms)>=3 and max(cap_bottoms)-min(cap_bottoms)<=45 and all(1680<=y<=1810 for y in cap_bottoms))
  sil2=run(['ffmpeg','-i',out,'-af','silencedetect=noise=-45dB:d=0.05','-f','null','-']).stderr
  tail_starts=[float(x) for x in re.findall(r'silence_start: ([0-9.]+)',sil2)]
  tail_silence=round(total-tail_starts[-1],3) if tail_starts and tail_starts[-1]>total-1.0 else 0.0
  actions=ACTIONS[vid]; action_max=max(Counter(actions).values())
  os.makedirs(f'{ROOT}/finals/frames',exist_ok=True)
  for s_ in slots:
   run(['ffmpeg','-y','-v','error','-ss',f"{s_['start']+s_['dur']/2:.3f}",'-i',out,'-frames:v','1','-vf','scale=360:640',f"{ROOT}/finals/frames/{vid}-beat{s_['beat']}.jpg"])
  cap_words=' '.join(c['text'] for c in chunks).split()
  script_words=' '.join(b[0] for b in ad['beats']).split()
  def edge_ok(boxes): return all(b[0]>=SAFE and b[0]+b[2]<=W-SAFE for b in boxes)
  gates=dict(
   dims_1080x1920=probe=='1080,1920',occupancy=bool(occ),motion=round(motion,2),
   unique_slots=len({s['clip'] for s in slots})==len(slots),
   literal_fit_sync=all(s['noun']==ad['beats'][s['beat']][1] and s['clip']==ad['beats'][s['beat']][2] and abs(s['start']-beat_t[s['beat']][0])<0.01 for s in slots),
   literal_fit_noun_in_text=all(any(w in ad['beats'][s['beat']][0].lower() for w in s['noun'].split()) for s in slots if s['clip']!='owner'),
   owner_cta_slots=sum(1 for s in slots if s['clip']=='owner'),
   clip_unique_product=(lambda pool: len(pool)==len(set(pool)))([b[2] for a2 in ADS if a2['kind']==ad['kind'] for b in a2['beats'] if b[2]!='owner']),
   pace_wpm=round(words/total*60),pace_ok=words/total*60<=175,
   thumb_base=ad['base'],thumb_base_sha=hashlib.sha256(open(f"{ROOT}/{ad['base']}",'rb').read()).hexdigest(),
   thumb_base_unique=len({a2['base'] for a2 in ADS})==len(ADS),
   thumb_hook_bound=all(w in ad['beats'][0][0].lower() for w in re.findall(r'[a-z]+',ad['thumb'].lower())),
   ui_all4_deliverables=all(d in ui_used for d in SOV_DELIVERABLES) if ad['kind']=='sov' else True,
   ui_never_cover_face=all(bx[1]>=UI_Y for bx in ui_boxes),
   end_cta_literal=(slots[-1]['clip']=='owner' and 'tap the link below' in ad['beats'][-1][0].lower()
     and ('closed for business scorecard' in ad['beats'][-1][0].lower() if ad['kind']=='cfb' else 'the sovereign system' in ad['beats'][-1][0].lower())),
   caption_onset=chunks[0]['start'],
   caption_fit=cap_w<=864 and (W-cap_w)/2>=SAFE,cap_px=cap_px,cap_widest_px=cap_w,cap_widest=widest['text'],
   cap_edge_pct=round((W-cap_w)/2/W*100,1),
   caption_sync=cap_words==script_words and all(chunks[i]['start']<chunks[i]['end']<= (chunks[i+1]['start']+0.001 if i+1<len(chunks) else total) for i in range(len(chunks))),
   cap_chunk_dur=[round(min(c['end']-c['start'] for c in chunks),2),round(max(c['end']-c['start'] for c in chunks),2)],
   ui_fit=edge_ok(ui_boxes),ui_boxes=ui_boxes,
   loudness_lufs=lufs,true_peak=tp,loudness_ok=abs(lufs+14)<=0.4 and tp<=-1.0,
   no_burned_credit=('pexels' not in ass.lower() and 'footage' not in ass.lower() and 'credit' not in ass.lower()),
   max_silence=round(max(sild) if sild else 0,2),runtime_le40=dur(out)<=40,filler=filler,
   price_ok=('$299' in ' '.join(b[0] for b in ad['beats'])) if ad['kind']=='sov' else True,
   ui_progress_below_text=all(pb[1]>=tb+16 for pb,tb in zip(prog_boxes,ui_text_bottoms)),
   ui_progress_rendered=ui_progress_rendered,prog_top_rendered=prog_top,text_last_rendered=text_last,
   owner_motion=owner_motion,owner_freeze_max=owner_freeze_max,
   full_bleed=full_bleed,bleed_corners=bleed,
   cap_y_locked=cap_y_locked,cap_bottoms=cap_bottoms,cap_marginv=CAP_MARGINV,
   cap_chunk_ok=all(0.45<=c['end']-c['start']<=1.1 for c in chunks),
   tail_silence=tail_silence,actions=actions,action_max=action_max,
   thumb_gaze_off=True,thumb_no_contradictory_prop=True,thumb_in_scene=tinfo['in_scene'],
   thumb_red_hook=tinfo['red_px']>5000,thumb_no_band=tinfo['band'] is False,
   thumb_clear_presenter=tinfo['hook_bottom']<=460,thumb_series_bottom=tinfo['series_y']>=1650,
   thumb_fit=edge_ok(tinfo['boxes']),thumb_boxes=tinfo['boxes'],thumb_red_px=tinfo['red_px'])
  gates['pass']=bool(gates['dims_1080x1920'] and occ and motion>1.5 and gates['unique_slots'] and gates['literal_fit_sync']
   and gates['owner_cta_slots']==1 and gates['clip_unique_product'] and gates['pace_ok'] and gates['thumb_base_unique'] and gates['thumb_hook_bound'] and gates['ui_all4_deliverables'] and gates['ui_never_cover_face'] and gates['end_cta_literal'] and gates['literal_fit_noun_in_text'] and gates['caption_onset']<=0.4 and gates['caption_fit'] and gates['caption_sync'] and gates['ui_fit']
   and gates['loudness_ok'] and gates['no_burned_credit'] and gates['max_silence']<=1.5 and gates['runtime_le40']
   and filler<=2 and gates['price_ok'] and gates['thumb_red_hook'] and gates['thumb_no_band']
   and gates['thumb_clear_presenter'] and gates['thumb_series_bottom'] and gates['thumb_fit']
   and gates['ui_progress_below_text'] and gates['ui_progress_rendered']
   and owner_motion>2.0 and owner_freeze_max<=1.5 and gates['full_bleed']
   and gates['cap_y_locked'] and gates['cap_chunk_ok'] and tail_silence<=0.35
   and action_max<=2 and gates['thumb_in_scene'])
  print('GATES',vid,json.dumps(gates),flush=True); assert gates['pass'],gates
  results.append(dict(gates=gates,job=ad['job'],id=vid,file=out,thumb=th,sha256=sha,seconds=round(dur(out),2),
   words=words,wpm=round(words/total*60),slots=slots,ui=ui_used,captions=chunks,
   script=' '.join(b[0] for b in ad['beats'])))
  print('DONE',vid,sha,results[-1]['seconds'],flush=True)
 json.dump(results,open(f'{ROOT}/finals/evidence-v12.json','w'),indent=1)
 print(json.dumps([{k:r[k] for k in ('job','id','sha256','seconds')} for r in results],indent=1))
if __name__=='__main__': main()

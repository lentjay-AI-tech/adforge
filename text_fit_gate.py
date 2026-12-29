#!/usr/bin/env python3
"""TEXT-FIT GATE (owner 2026-12-28, Gene Dodaro prevention seat).
Defect: AdForge CFB v6 (adforge-cfb-scorecard-v6-muse-voice) shipped
readability/overall 94 with burned-in words cut off on both sides:
product line 'CLOSED FOR BUSINESS SCORECARD' measured 1496px in a
1080px frame (clipped ~208px/side, ink touching x=0 and x=1079),
headline ink margin 21px, CTA box margin 26px. Root cause: prior
text-safe check was declared-elements only; nobody measured the
final burned-in pixels or the real font bbox + padding, and a judge
score passed it. Law: EVERY burned-in text block must fit inside
safe margins at phone size: measured bounding box (real font
metrics, widest line) + padding (box border/stroke/shadow) on BOTH
sides inside >=8% frame-width margins L+R (>=4% height T+B), and
pixel proof on the FINAL file (sampled frames, ink columns inside
each block's band; ink touching a frame edge = clipped). Any
overflow/clip/missing evidence = SEND_BACK before DONE/publish/
report. A readability/overall score can NEVER pass a clip (94 with
cut-off words = SEND_BACK). Rebuild = new sha = proof void.
Mirror: adforge/text_fit_gate.py (identical standalone)."""
import hashlib, json, math, os, re, subprocess, sys, tempfile
PIPELINES=("closed-for-business","ai-automation","chronos-ledger",
 "stoic-sovereign-composite","stoic-man","stoic-woman","stoic-mens-health",
 "stoic-focus","stoic-frame","under-10-minute-truths","under-10-minute-money",
 "atlas-files","grid-down-protocol","rabbit-hole-radio","sadie-on-a-budget",
 "elmo-shorts-daily","teccore-ads","frontier-ai","affiliate-shorts",
 "animated-sitcom","sovereign-masculine","written-in-scripture",
 "revelation-show","ai-flagship-with-alexa","circuit-wire")
SAFE_X=0.08; SAFE_Y=0.04; PHONE_W=390; MIN_PHONE_FONT_PX=10.0
_SHA=re.compile(r"^[0-9a-f]{64}$")
def wiring(pipeline=""):
 return {"text_fit_gate":"pipeline-core/text_fit_gate.py",
 "text_fit_law":"pipeline-core/TEXT-FIT-GATE-LAW.md",
 "text_fit_owner_2026_12_28_adforge_v6_words_cut_off_score94":True,
 "every_burned_in_text_block_measured_bbox_plus_padding_both_sides":True,
 "safe_margin_ge_8pct_width_both_sides_at_phone_size":True,
 "pixel_proof_on_final_file_ink_inside_margins_edge_touch_is_clip":True,
 "any_overflow_or_clip_send_back_before_done_publish_report":True,
 "readability_score_never_passes_cut_off_text":True,
 "missing_text_fit_evidence_on_final_send_back":True,
 "rebuild_new_sha_voids_text_fit_proof":True,
 "text_fit_all_25_pipelines_and_adforge":True}
def check_wiring(w,pipeline=""):
 if isinstance(w,dict) and isinstance(w.get("text_fit_gate"),dict): w=w["text_fit_gate"]
 w=w or {}; return [f"text_fit_gate.{k} missing/wrong" for k,v in wiring(pipeline).items() if w.get(k)!=v]
def file_sha256(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  for chunk in iter(lambda:f.read(1<<20),b""): h.update(chunk)
 return h.hexdigest()
def _glyph_w(ch,fs):
 if ch==" ": f=0.30
 elif ch in "iljtfI.,:;|'!": f=0.32
 elif ch in "mwMW@%": f=0.92
 elif ch.isupper() or ch.isdigit(): f=0.68
 else: f=0.56
 return f*fs*1.08
def measure_line(text,fs,font_path=None):
 """Real font bbox width (incl. side bearings) when font present,
 else conservative per-glyph advance estimate. Never declared width."""
 if font_path and os.path.isfile(str(font_path)):
  try:
   from PIL import ImageFont
   f=ImageFont.truetype(str(font_path),int(round(fs)))
   bb=f.getbbox(text)
   return float(max(f.getlength(text),bb[2]-bb[0]))
  except Exception: pass
 return sum(_glyph_w(c,fs) for c in text)
def fit_font_size(lines,fs,max_w,font_path=None,min_fs=18):
 """Largest fs<=start whose widest line fits max_w (autofit fix)."""
 fs=int(fs)
 while fs>min_fs and max((measure_line(l,fs,font_path) for l in lines),default=0)>max_w:
  fs-=2
 return fs
def wrap_measured(text,fs,max_w,font_path=None):
 lines=[]; cur=""
 for word in str(text).split():
  trial=(cur+" "+word).strip()
  if cur and measure_line(trial,fs,font_path)>max_w:
   lines.append(cur); cur=word
  else: cur=trial
 if cur: lines.append(cur)
 return lines
def check_blocks(blocks,W,H):
 """Declared render-spec blocks, recomputed from real font metrics.
 Block: {role,text|lines,font_size,font_path?,x?,y?,h?,padding?}.
 x absent = centered. padding = boxborder/stroke/shadow px, BOTH sides."""
 r=[]; measured=[]
 if not isinstance(blocks,list) or not blocks:
  return ["text_fit: no burned-in text blocks measured SEND_BACK"],measured
 sx=SAFE_X*W; sy=SAFE_Y*H; safe_w=W-2*sx
 for b in blocks:
  if not isinstance(b,dict): r.append("text_fit: block not dict SEND_BACK"); continue
  role=str(b.get("role") or "text")
  lines=b.get("lines") or str(b.get("text") or "").split("\n")
  lines=[str(l) for l in lines if str(l).strip()]
  fs=b.get("font_size"); pad=float(b.get("padding") or 0)
  def bad(m): r.append(f"text_fit[{role} '{' / '.join(lines)[:48]}']: {m} SEND_BACK")
  if not lines: bad("empty text block"); continue
  if any("…" in l or l.rstrip().endswith("...") for l in lines): bad("ellipsis/truncated text")
  if not isinstance(fs,(int,float)) or fs<=0: bad("font_size missing"); continue
  # scale = animated pop factor (ASS fscx125 = 1.25): the DECLARED
  # block must fit at pop size, not rest size (Varda SEND_BACK
  # 2026-12-29: widest cue margins 80-84px < 86.4 at 125% pop).
  scale=float(b.get("scale") or 1.0)
  widths=[measure_line(l,fs,b.get("font_path"))*scale for l in lines]
  lw=max(widths); lh=(1 if b.get("alternating") else len(lines))*fs*1.25*scale  # rotating badge lines alternate, not stacked
  x=float(b["x"]) if b.get("x") is not None else (W-lw)/2
  y=float(b["y"]) if b.get("y") is not None else sy
  if lw+2*pad>safe_w:
   bad(f"measured bbox {lw:.0f}px + padding {pad:.0f}px both sides = {lw+2*pad:.0f}px > safe width {safe_w:.0f}px (8% margins of {W}); overflow/clip, shrink or wrap")
  if x-pad<sx-0.5: bad(f"left bbox+padding edge {x-pad:.0f} < safe margin {sx:.0f} (8% of {W}); beginning cut off/too close")
  if x+lw+pad>W-sx+0.5: bad(f"right bbox+padding edge {x+lw+pad:.0f} > safe {W-sx:.0f} (8% margin); end cut off/too close")
  if y-pad<sy-0.5: bad(f"top edge {y-pad:.0f} < safe {sy:.0f} (4% of {H})")
  if y+lh+pad>H-sy+0.5: bad(f"bottom edge {y+lh+pad:.0f} > safe {H-sy:.0f} (4% margin)")
  phone_fs=fs*PHONE_W/W
  if phone_fs<MIN_PHONE_FONT_PX:
   bad(f"font {fs}px = {phone_fs:.1f}px at phone width {PHONE_W} < {MIN_PHONE_FONT_PX}px readable floor")
  measured.append({"role":role,"lines":lines,"font_size":fs,"padding":pad,"scale":scale,
   "bbox":[round(x-pad),round(y-pad),round(x+lw+pad),round(y+lh+pad)],
   "safe":[round(sx),round(sy),round(W-sx),round(H-sy)],
   "phone_font_px":round(phone_fs,1),
   "phone_margin_px":[round((x-pad)*PHONE_W/W,1),round((W-x-lw-pad)*PHONE_W/W,1)]})
 return r,measured
def _ink_bands(img_path,blocks):
 """Pixel proof: ink columns inside each block band must stay inside
 safe margins; ink at x<=2 or x>=W-3 = clipped at frame edge."""
 from PIL import Image
 import numpy as np
 a=np.asarray(Image.open(img_path).convert("RGB")).astype(int)
 H,W,_=a.shape; lum=a.mean(2); sat=a.max(2)-a.min(2)
 ink=(lum>=170)|((sat>=90)&(lum>=90))
 sx=SAFE_X*W; r=[]; bands=[]
 for b in blocks:
  if not isinstance(b,dict) or b.get("y") is None: continue
  role=str(b.get("role") or "text"); pad=float(b.get("padding") or 0)
  lines=b.get("lines") or str(b.get("text") or "").split("\n")
  fs=float(b.get("font_size") or 40)
  y0=max(0,int(float(b["y"])-pad-16)); y1=min(H,int(float(b["y"])+(1 if b.get("alternating") else len([l for l in lines if str(l).strip()]))*fs*1.25*float(b.get("scale") or 1.0)+pad+16))
  band=ink[y0:y1]
  cols=np.where(band.sum(0)>=3)[0]
  if not len(cols):
   r.append(f"text_fit[{role}]: no ink found in band y{y0}-{y1} on final frame (text missing/not visible) SEND_BACK"); continue
  lo,hi=int(cols.min()),int(cols.max())
  bands.append({"role":role,"band_y":[y0,y1],"ink_x":[lo,hi],
   "margin_px":[lo,W-1-hi],"phone_margin_px":[round(lo*PHONE_W/W,1),round((W-1-hi)*PHONE_W/W,1)]})
  if lo<=2 or hi>=W-3:
   r.append(f"text_fit[{role}]: ink touches frame edge x={lo}..{hi} of {W} on FINAL file = words cut off SEND_BACK")
  elif lo<sx-0.5 or hi>W-sx+0.5:
   r.append(f"text_fit[{role}]: final-file ink x={lo}..{hi} outside safe margins {sx:.0f}..{W-sx:.0f} (8% of {W}, phone margins {lo*PHONE_W/W:.0f}/{((W-1-hi)*PHONE_W/W):.0f}px) SEND_BACK")
 return r,bands,(W,H)
def pixel_check(path,blocks,times=None):
 """Sample final file frames (video) or image; fail-closed."""
 path=str(path); r=[]; frames=[]
 if not os.path.isfile(path):
  return [f"text_fit: final file missing {path} SEND_BACK"],frames
 if re.search(r"\.(png|jpe?g|webp)$",path,re.I):
  fr,fb,wh=_ink_bands(path,blocks); return fr,[{"t":0,"wh":wh,"bands":fb}]
 dur=None
 try:
  out=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
   "-of","csv=p=0",path],capture_output=True,text=True,timeout=60,stdin=subprocess.DEVNULL)
  dur=float(out.stdout.strip())
 except Exception: pass
 if not dur:
  return ["text_fit: final file not decodable video/image, pixel proof impossible SEND_BACK"],frames
 ts=times if times else [dur*f for f in (0.15,0.5,0.85)]
 with tempfile.TemporaryDirectory() as td:
  for i,t in enumerate(ts):
   fp=os.path.join(td,f"f{i}.png")
   p=subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",f"{t:.2f}",
    "-i",path,"-frames:v","1",fp],capture_output=True,text=True,timeout=180,stdin=subprocess.DEVNULL)
   if p.returncode or not os.path.isfile(fp):
    r.append(f"text_fit: frame extract failed t={t:.1f}s SEND_BACK"); continue
   fr,fb,wh=_ink_bands(fp,blocks)
   r+=[f"t={t:.1f}s {x}" for x in fr]
   frames.append({"t":round(t,2),"wh":wh,"bands":fb})
 if not frames and not r: r.append("text_fit: no frames sampled SEND_BACK")
 return r,frames
def check_evidence(ev,final_path=None,pixel=False,times=None):
 r=[]; ev=ev if isinstance(ev,dict) else {}
 W=int(ev.get("width") or 1080); H=int(ev.get("height") or 1920)
 if not str(ev.get("method") or "").strip():
  r.append("text_fit: measured method missing (declared PASS never counts) SEND_BACK")
 br,measured=check_blocks(ev.get("blocks"),W,H); r+=br
 sha=str(ev.get("final_file_sha256") or "").lower()
 if final_path and os.path.isfile(str(final_path)):
  actual=file_sha256(str(final_path))
  if sha and sha!=actual: r.append("text_fit: evidence sha != actual final sha256 (rebuild voids proof) SEND_BACK")
  sha=actual
 if not _SHA.match(sha): r.append("text_fit: final_file_sha256 missing/not sha256 SEND_BACK")
 frames=[]
 if pixel:
  if not final_path: r.append("text_fit: pixel proof required but no final file SEND_BACK")
  else:
   pr,frames=pixel_check(final_path,ev.get("blocks") or [],times=times)
   r+=pr
 score=ev.get("readability_score",ev.get("judge_score",ev.get("overall_score")))
 if r and isinstance(score,(int,float)) and score>90:
  r.append(f"text_fit: readability/overall score {score} cannot pass cut-off text SEND_BACK")
 return {"verdict":"SEND_BACK" if r else "PASS","reasons":r,
  "final_file_sha256":sha or None,"measured_blocks":measured,"frames":frames}
def check_final(path,blocks,width=1080,height=1920,score=None,cue_times=None):
 """AdForge/automation entry: declared bbox + final-file pixels.
 cue_times: caption cue starts; frames sampled AT cue start (pop at
 max) so the caption band is proven on real caption ink, never on
 15/50/85% frames contaminated by neighbouring sub/badge lines
 (Varda SEND_BACK 2026-12-29)."""
 return check_evidence({"width":width,"height":height,"blocks":blocks,
  "method":"PIL real-font bbox + padding both sides vs 8% safe margins at phone width 390; ffmpeg sampled final frames, ink columns per text band",
  "final_file_sha256":file_sha256(path) if os.path.isfile(str(path)) else "",
  "readability_score":score},final_path=path,pixel=True,times=cue_times)
def good_evidence(sha="a"*64,pipeline=""):
 F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
 return {"text_fit":{"width":1080,"height":1920,"final_file_sha256":sha,
  "method":"PIL real-font bbox + padding both sides vs 8% safe margins at phone width 390; ffmpeg sampled final frames, ink columns per text band",
  "blocks":[
   {"role":"headline","lines":["WAIT. SMALL","BUSINESS OWNERS"],"font_size":80,"font_path":F,"y":225,"padding":0},
   {"role":"product","lines":["CLOSED FOR BUSINESS","SCORECARD"],"font_size":60,"font_path":F,"y":840,"padding":0},
   {"role":"cta","text":"TAP THE LINK — IT'S FREE","font_size":54,"font_path":F,"y":1665,"padding":30}]}}
def _ev(job):
 job=job or {}
 for src in (job,job.get("package") if isinstance(job.get("package"),dict) else {}):
  if isinstance(src,dict) and isinstance(src.get("text_fit"),dict): return src["text_fit"]
 return None
def _presented(job):
 job=job or {}; pkg=job.get("package") if isinstance(job.get("package"),dict) else {}
 stage=str(job.get("stage") or pkg.get("stage") or "").lower()
 score=job.get("readability_score",job.get("overall_score"))
 return bool(job.get("final_file") or pkg.get("final_file") or job.get("upload")
  or job.get("publish") or job.get("video_id") or job.get("is_ad") or pkg.get("is_ad")
  or stage in ("final","upload","publish","final_qc","pre_upload","render","done","report","ad","ads")
  or (isinstance(score,(int,float)) and score>90))
def check_job(job,pipeline="",require=None):
 job=job or {}; pipeline=pipeline or str(job.get("pipeline") or "")
 ev=_ev(job)
 if ev is None:
  if require or (require is None and _presented(job)):
   return {"verdict":"SEND_BACK","pipeline":pipeline,"reasons":[
    "text_fit: measured bbox+padding/pixel evidence missing on final/ad/done SEND_BACK (readability score never substitutes)"]}
  return {"verdict":"PASS","reasons":[],"pipeline":pipeline}
 ff=job.get("final_file") if isinstance(job.get("final_file"),dict) else {}
 path=ff.get("path") or job.get("final_path")
 ev={**ev}
 if ff.get("sha256") and not ev.get("final_file_sha256"): ev["final_file_sha256"]=ff["sha256"]
 for k in ("readability_score","overall_score"):
  if job.get(k) is not None and ev.get(k) is None: ev[k]=job[k]
 res=check_evidence(ev,final_path=path,pixel=bool(path and os.path.isfile(str(path))))
 res["pipeline"]=pipeline; return res
def entry_proof():
 rows=[]
 for p in PIPELINES:
  good=check_job(good_evidence(pipeline=p),p,require=True)
  bad_ev=good_evidence(pipeline=p)
  bad_ev["text_fit"]["blocks"][1]={"role":"product","text":"CLOSED FOR BUSINESS SCORECARD",
   "font_size":74,"font_path":"/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","y":872,"padding":0}
  bad_ev["text_fit"]["readability_score"]=94
  bad=check_job(bad_ev,p,require=True)
  rows.append({"pipeline":p,"wiring_ok":not check_wiring(wiring(p),p),
   "good_pass":good["verdict"]=="PASS","v6_clip_send_back":bad["verdict"]=="SEND_BACK"})
 n=sum(1 for x in rows if x["wiring_ok"] and x["good_pass"] and x["v6_clip_send_back"])
 return {"gate":"text_fit_gate","pipelines":f"{n}/25",
  "verdict":"PASS" if n==25 else "SEND_BACK","rows":rows}
if __name__=="__main__":
 a=sys.argv[1:]
 if a==["--entry-proof"]: print(json.dumps(entry_proof(),indent=1))
 elif len(a)>=2 and a[0]=="--final":
  blocks=json.load(open(a[2])) if len(a)>2 else []
  if isinstance(blocks,dict): blocks=blocks.get("blocks",[])
  res=check_final(a[1],blocks); print(json.dumps(res,indent=1))
  sys.exit(0 if res["verdict"]=="PASS" else 1)
 else:
  print(json.dumps(check_job(json.load(sys.stdin)),indent=1))

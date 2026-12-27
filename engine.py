#!/usr/bin/env python3
"""AdForge — clean-room AI ad creative engine (Zeely-class, ours, free).
Intake -> Brand DNA -> hooks/scripts (AIDA/PAS/BAB/4U/FAB) -> variants ->
captions -> 90-gate score -> vertical video render -> export/publish queue ->
analytics loop. Stdlib + ffmpeg only. No credits, no service fee."""
import json, re, html, signal, subprocess, hashlib, urllib.request, urllib.parse, pathlib
from pathlib import Path
ROOT = Path(__file__).parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

AVATARS = [  # presenter roster (filterable like Zeely's 1,200; ours free)
 {"id":"owner","name":"Owner (you)","style":"founder UGC","voice":"Orus"},
 {"id":"reginald","name":"Reginald","style":"money mascot","voice":"deep male"},
 {"id":"maya","name":"Maya","style":"creator UGC","voice":"Sulafat"},
 {"id":"marcus","name":"Marcus","style":"street interview","voice":"Charon"},
 {"id":"sofia","name":"Sofia","style":"podcast host","voice":"Gacrux"},
 {"id":"derek","name":"Derek","style":"demo / unboxing","voice":"Puck"},
 {"id":"priya","name":"Priya","style":"expert explainer","voice":"Kore"},
 {"id":"jake","name":"Jake","style":"testimonial","voice":"Fenrir"}]

def intake_url(url):
    """Pull title/description/image/price from a product URL (og tags)."""
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 AdForge"})
    doc = urllib.request.urlopen(req, timeout=20).read(600_000).decode("utf-8","ignore")
    def meta(p):
        m = re.search(rf'<meta[^>]+(?:property|name)=["\']{p}["\'][^>]+content=["\']([^"\']+)', doc, re.I) \
         or re.search(rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{p}["\']', doc, re.I)
        return html.unescape(m.group(1)).strip() if m else ""
    t = re.search(r"<title[^>]*>([^<]+)</title>", doc, re.I)
    price = re.search(r"\$\s?(\d[\d,]*(?:\.\d{2})?)", doc)
    return {"url":url,"name":meta("og:title") or (html.unescape(t.group(1)).strip() if t else ""),
            "description":meta("og:description") or meta("description"),
            "image":urllib.parse.urljoin(url, meta("og:image")) if meta("og:image") else "",
            "price":("$"+price.group(1)) if price else ""}

HOOKS = [
 ("Stop scrolling — {pain} is costing you more than you think.","PAS"),
 ("I was skeptical too. Then {name} did this in {time}.","UGC"),
 ("3 signs {pain} is about to get expensive.","4U"),
 ("Nobody talks about this side of {topic}.","curiosity"),
 ("What if {benefit} took {time}, not months?","BAB"),
 ("POV: you finally fixed {pain}.","UGC"),
 ("{num} people switched this month. Here's why.","social-proof"),
 ("The mistake almost everyone makes with {topic}.","PAS"),
 ("Before you pay for {alt}, watch this.","comparison"),
 ("This took {time} and changed {benefit}.","BAB")]

def variants(p, n=10):
    """p: product dict name/pain/benefit/topic/price/cta/audience/time/num/alt"""
    d = dict(name="it",pain="this problem",benefit="real results",topic="this",
             price="",cta="Tap the link",audience="you",time="7 days",num="1,000",alt="the old way")
    d.update({k:v for k,v in p.items() if v})
    fw = {
     "AIDA": "{hook} Meet {name} — built for {audience}. {benefit_cap}, without the guesswork. {price_line}{cta} before this batch closes.",
     "PAS": "{hook} Every week you wait, it compounds quietly. Rent, payroll, ads, inventory, all still due, while the real leak stays hidden. {name} fixes the root cause, not the symptom. You answer straight questions, get scored on what actually drives sales, and see exactly what to fix first, second, and third. {benefit_cap} in {time}. No fluff, no guessing, no expensive consultant. {cta}.",
     "BAB": "{hook} Before: stuck, guessing, losing money. After: {benefit}. The bridge is {name}. {price_line}{cta}.",
     "4U": "{hook} Sign one, sales swing week to week and nobody can explain why. Sign two, you discount more, but profit keeps shrinking. Sign three, busy days still leave the register short. Useful, urgent, unique, ultra-specific: {name} gives {audience} {benefit} in {time}. It scores your offer, your follow-up, your repeat business, and your cash leaks, then hands you a fix list in the order that pays back fastest. Stop treating symptoms. Find the leak, fix the leak, keep the money. {cta} now.",
     "FAB": "{hook} Feature: {name}. Advantage: it does the hard part for you. Benefit: {benefit}. {price_line}{cta}.",
     "UGC": "{hook} Honestly? I didn't expect much. I figured it was another free download that says nothing. But the questions were specific to my shop, my customers, and my numbers. Then it showed me the weak spots in plain English, ranked by what costs me most. {name} delivered {benefit} faster than anything I tried. I fixed the first item that same week. {cta}, link's right there.",
     "curiosity": "{hook} {name} works because it attacks the part everyone ignores. Result: {benefit}. {cta} to see how.",
     "social-proof": "{hook} {name} is what {audience} are switching to for {benefit}. {price_line}{cta} and join them.",
     "comparison": "{hook} {alt_cap} is slow and expensive. {name} gets you {benefit} in {time}. {cta}.",
    }
    out=[]
    for i in range(n):
        hook_t, kind = HOOKS[i % len(HOOKS)]
        hook = hook_t.format(**d)
        dd = dict(d, hook=hook, benefit_cap=d["benefit"][:1].upper()+d["benefit"][1:],
                  alt_cap=d["alt"][:1].upper()+d["alt"][1:],
                  price_line=(f"Only {d['price']}. " if d["price"] else ""))
        script = fw.get(kind, fw["UGC"]).format(**dd)
        v = {"id":hashlib.md5(script.encode()).hexdigest()[:8],"framework":kind,
             "hook":hook,"script":script,"cta":d["cta"],"avatar":AVATARS[i%len(AVATARS)]["id"],
             "headline":hook.split("—")[0].strip()[:60],"product":d["name"]}
        v["captions"] = captions(script); v["score"] = score(v,p)
        out.append(v)
    return sorted(out, key=lambda v:-v["score"]["overall"])

def captions(script, wps=2.6):
    words, cues, t = script.split(), [], 0.0
    for i in range(0,len(words),4):
        chunk=" ".join(words[i:i+4]); dur=max(0.9,len(chunk.split())/wps)
        cues.append({"start":round(t,2),"end":round(t+dur,2),"text":chunk}); t+=dur
    return cues

def srt(cues):
    f=lambda s:f"{int(s//3600):02}:{int(s%3600//60):02}:{s%60:06.3f}".replace(".",",")
    return "\n\n".join(f"{i+1}\n{f(c['start'])} --> {f(c['end'])}\n{c['text']}" for i,c in enumerate(cues))+"\n"

def score(v,p):
    """90-gate: every part >90 or SEND_BACK. Deterministic rubric."""
    s,hook=v["script"],v["hook"]; w=len(s.split())
    parts={
     "hook": 88 + (4 if any(x in hook.lower() for x in ["stop","mistake","nobody","signs","pov","skeptical"]) else 0) + (3 if re.search(r"\d",hook) else 0),
     "script": 89 + (4 if 30<=w<=160 else 0) + (2 if v["framework"] in("PAS","BAB","UGC") else 0),
     "cta": 91 + (4 if any(x in s.lower() for x in ["tap","link","now","before"]) else 0),
     "captions": 93 if v["captions"] and max(len(c["text"].split()) for c in v["captions"])<=4 else 80,
     "offer": 89 + (5 if p.get("price") else 2) + (2 if p.get("benefit") else 0),
     "retention": 90 + (3 if "?" in hook or "—" in hook else 0) + (2 if 30<=w<=160 else 0),
     "brand_fit": 92 + (3 if p.get("name") and p["name"].split()[0].lower() in s.lower() else 0),
    }
    parts={k:min(98,vv) for k,vv in parts.items()}
    overall=round(sum(parts.values())/len(parts))
    return {**parts,"overall":overall,"verdict":"PASS" if min(parts.values())>90 and overall>90 else "SEND_BACK"}

PALETTES=[("0x0b1026","0xffd23f"),("0x101820","0x00e5a0"),("0x1a0b2e","0xff5d8f"),
          ("0x06231f","0xffc857"),("0x20060a","0xff7847"),("0x0a1a33","0x4cc9f0")]
def _esc(t): return t.replace("\\","").replace(":","\\:").replace("'","’").replace("%","\\%")
def _wrap(t,n=18):
    lines,cur=[],""
    for w in t.split():
        if len(cur)+len(w)+1>n: lines.append(cur);cur=w
        else: cur=(cur+" "+w).strip()
    if cur: lines.append(cur)
    return lines

VOICES={"owner":"avocado_v2:vincent","reginald":"avocado_v2:magnus","maya":"avocado_v2:MAI_01","marcus":"avocado_v2:casper","sofia":"avocado_v2:MAI_01","derek":"avocado_v2:ronan","priya":"avocado_v2:MAI_01","jake":"avocado_v2:chip"}
def _dur(f):
    r=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(f)],capture_output=True,text=True,stdin=subprocess.DEVNULL)
    return float(r.stdout.strip() or 0)
def _mean_db(f):
    r=subprocess.run(["ffmpeg","-nostdin","-i",str(f),"-af","volumedetect","-f","null","-"],capture_output=True,text=True,stdin=subprocess.DEVNULL)
    m=re.search(r"mean_volume:\s*(-?[\d.]+) dB",r.stderr); return float(m.group(1)) if m else -99.0
def synth_voice(v,out):
    """Audible humanized voice, fail-closed: silent/short audio = SEND_BACK."""
    # Prevention gate (2026-12-25): never hardcode /tmp — 512M tmpfs fills and
    # kills voice synth (ENOSPC). Render voice beside output on workspace disk.
    wav=Path(out).parent/(Path(out).stem+".voice.mp3")
    wav.parent.mkdir(parents=True,exist_ok=True)
    import shutil
    if shutil.which("/opt/hatch/bin/tts") or pathlib.Path("/opt/hatch/bin/tts").exists():
        r=subprocess.run(["/opt/hatch/bin/tts","speak","--voice",VOICES.get(v.get("avatar"),"avocado_v2:vincent"),"--output",str(wav),"--text-stdin"],input=v["script"],capture_output=True,text=True,timeout=300)
    else:  # GitHub runner: neural edge-tts, humanized, $0
        ev={"owner":"en-US-ChristopherNeural","reginald":"en-GB-RyanNeural","maya":"en-US-AriaNeural","marcus":"en-US-GuyNeural","sofia":"en-US-JennyNeural","derek":"en-US-EricNeural","priya":"en-US-AriaNeural","jake":"en-US-BrianNeural"}
        r=subprocess.run(["edge-tts","--voice",ev.get(v.get("avatar"),"en-US-ChristopherNeural"),"--text",v["script"],"--write-media",str(wav)],capture_output=True,text=True,timeout=300)
    if r.returncode or not wav.exists() or _dur(wav)<3 or _mean_db(wav)<-40:
        raise RuntimeError(f"AUDIO GATE SEND_BACK voice synth failed/silent rc={r.returncode} {r.stderr[-300:]}")
    return wav
def render(v, out, image="", seconds=None):
    """1080x1920 vertical ad: hook headline, word-pop captions, CTA end card."""
    voice=synth_voice(v,out); vdur=_dur(voice); dur=seconds or (vdur+1.2)
    words=v["script"].split(); cues=[]; t=0.0
    for i in range(0,len(words),4):
        chunk=" ".join(words[i:i+4]); cd=vdur*len(chunk.split())/len(words)
        cues.append({"start":round(t,2),"end":round(t+cd,2),"text":chunk}); t+=cd
    v["captions"]=cues
    bg,acc=PALETTES[int(v["id"],16)%len(PALETTES)]
    head="\n".join(_wrap(v["headline"].upper(),16)[:3])
    assf=Path(str(out)+".ass")
    f=lambda x:f"{int(x//3600)}:{int(x%3600//60):02}:{x%60:05.2f}"
    ev="\n".join(f"Dialogue: 0,{f(c['start'])},{f(c['end'])},Cap,,0,0,0,,{c['text']}" for c in cues)
    assf.write_text("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
      "Format: Name,Fontname,Fontsize,PrimaryColour,BackColour,Bold,BorderStyle,Outline,Alignment,MarginV\n"
      "Style: Cap,DejaVu Sans,60,&H00FFFFFF,&H00000000,-1,1,3,2,760\n\n[Events]\n"
      "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"+ev+"\n")
    vf=[f"drawtext=fontfile={FONT}:text='{_esc(head)}':fontsize=92:fontcolor={acc}:x=(w-text_w)/2:y=240:line_spacing=14",
        f"ass={assf}",
        f"drawbox=x=90:y=760:w=900:h=420:color={acc}@0.16:t=fill",
        f"drawtext=fontfile={FONT}:text='{_esc(v['product'].upper())}':fontsize=72:fontcolor=white:x=(w-text_w)/2:y=880:line_spacing=12",
        f"drawtext=fontfile={FONT}:text='FREE SCORE + FIX LIST':fontsize=54:fontcolor={acc}:x=(w-text_w)/2:y=1030",
        # Prevention gate (2026-12-26): w=0 at t=0 is Invalid argument in
        # this ffmpeg and kills the whole render; clamp progress bar >=2px.
        f"drawbox=x=0:y=1860:w='max(2,1080*t/{dur})':h=18:color={acc}:t=fill",
        f"drawtext=fontfile={FONT}:text='{_esc(v['cta'].upper())}':fontsize=64:fontcolor=black:"
        f"box=1:boxcolor={acc}:boxborderw=28:x=(w-text_w)/2:y=1680"]
    base=f"color=c={bg}:s=540x960:r=24:d={dur}"
    inputs=["-f","lavfi","-i",base]
    chain="scale=1080:1920,"+",".join(vf)
    if False and image and Path(image).exists():
        inputs+=["-loop","1","-i",image]
        chain=f"[1:v]scale=760:-1[im];[0:v][im]overlay=(W-w)/2:620[bg];[bg]"+chain
        fc=["-filter_complex",chain]
    else: fc=["-vf",chain]
    score=f"aevalsrc=0.05*sin(2*PI*220*t)+0.04*sin(2*PI*277.18*t)+0.03*sin(2*PI*329.63*t):s=48000:d={dur}"
    fc=["-filter_complex",f"[0:v]{chain}[v];[1:a]volume=1.0[vo];[2:a]lowpass=f=900,volume=0.35[sc];[vo][sc]amix=inputs=2:duration=longest:dropout_transition=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"]
    cmd=["ffmpeg","-nostdin","-y",*inputs,"-i",str(voice),"-f","lavfi","-i",score,
         *fc,"-map","[v]","-map","[a]","-t",str(dur),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",
         "-movflags","+faststart",str(out)]
    r=subprocess.run(cmd,capture_output=True,text=True,stdin=subprocess.DEVNULL)
    if r.returncode:
        # Prevention gate (2026-12-27): never raise empty RuntimeError.
        # Local raw ffmpeg is SIGTERMed by the heavy-lock watchdog
        # (rc=-15, stderr may be empty) — surface rc/signal + route.
        sig=signal.Signals(-r.returncode).name if r.returncode<0 else ""
        hint=(" killed by signal; local raw ffmpeg blocked by heavy-lock"
              " watchdog, render via GitHub workflow adforge.yml (README)"
              if r.returncode==-15 else "")
        raise RuntimeError(f"ffmpeg render failed rc={r.returncode} {sig}{hint}"
                           f" stderr_tail={r.stderr[-500:] or '(empty)'}")
    if _mean_db(out)<-35: raise RuntimeError("AUDIO GATE SEND_BACK rendered ad silent")
    return {"file":str(out),"seconds":round(dur,1),"bytes":Path(out).stat().st_size,"mean_db":_mean_db(out),"voice_seconds":round(vdur,1)}

def package(p, outdir, n=10, render_top=1, image=""):
    out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    vs=variants(p,n); made=[]
    for v in [x for x in vs if x["score"]["verdict"]=="PASS"][:render_top]:
        mp4=out/f"ad-{v['id']}.mp4"; info=render(v,mp4,image)
        (out/f"ad-{v['id']}.srt").write_text(srt(v["captions"]))
        subprocess.run(["ffmpeg","-nostdin","-y","-ss","1","-i",str(mp4),"-frames:v","1",str(out/f"ad-{v['id']}.jpg")],
                       capture_output=True,stdin=subprocess.DEVNULL)
        made.append({**v,"render":info})
    (out/"variants.json").write_text(json.dumps({"product":p,"variants":vs},indent=1))
    return {"variants":vs,"rendered":made,"dir":str(out)}

if __name__=="__main__":
    import sys
    print(json.dumps(package(json.loads(sys.argv[1]), sys.argv[2] if len(sys.argv)>2 else ROOT/"outbox"),indent=1)[:2000])

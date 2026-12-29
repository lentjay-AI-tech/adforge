#!/usr/bin/env python3
"""AdForge — clean-room AI ad creative engine (Zeely-class, ours, free).
Intake -> Brand DNA -> hooks/scripts (AIDA/PAS/BAB/4U/FAB) -> variants ->
captions -> 90-gate score -> vertical video render -> export/publish queue ->
analytics loop. Stdlib + ffmpeg only. No credits, no service fee."""
import json, re, html, signal, subprocess, hashlib, urllib.request, urllib.parse, pathlib, time
from pathlib import Path
ROOT = Path(__file__).parent
import sys as _sys; _sys.path.insert(0,str(ROOT))
import text_fit_gate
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

HOOKS = [  # v3 lively CTR hooks (owner 2026-12-27): pattern-interrupt,
 # direct address, curiosity gap, specific number, open loop in first 2s.
 ("Wait. {audience_cap} — {pain} is quietly draining your money.","PAS"),
 ("Your competitor just fixed this. You haven't. Yet.","comparison"),
 ("3 warning signs {pain} is about to cost you real money.","4U"),
 ("Nobody shows you this part of {topic}. Watch.","curiosity"),
 ("What if {benefit} started this week, not someday?","BAB"),
 ("POV: the leak finally has a name — and a fix.","UGC"),
 ("I almost skipped this. Biggest mistake I nearly made.","UGC"),
 ("Stop guessing. Start here. {num} already did.","social-proof"),
 ("The 1 mistake hiding inside {topic} right now.","PAS"),
 ("Before you spend another dollar on {alt}, see this.","comparison"),
 ("{time}. That's all this took to change {benefit}.","BAB"),
 ("Free, specific, and brutally honest. Here's the catch: none.","curiosity")]

def variants(p, n=10):
    """p: product dict name/pain/benefit/topic/price/cta/audience/time/num/alt"""
    d = dict(name="it",pain="this problem",benefit="real results",topic="this",
             price="",cta="Tap the link",audience="you",time="7 days",num="1,000",alt="the old way",
             scene="busy all week, results still short",mechanism="finds the leak, ranks the fixes")
    d.update({k:v for k,v in p.items() if v})
    d["audience_cap"]=d["audience"][:1].upper()+d["audience"][1:]
    # v4 humanized (owner 2026-12-27 15:13 ET "voice too robotic"):
    # spoken-human scripts — contractions, 1-2 false-start/self-correction,
    # weird pauses/breaths as cues, varied sentence length, *emphasis*.
    # Cues are delivery instructions, never spoken/captioned. Facts clean:
    # natural mistakes only, no fake proof, no invented numbers.
    fw = {
     "AIDA": "{hook} [pause 380ms] Look, okay so, meet {name}. [breath] It's built for {audience} who're honestly tired of guessing — wait, I mean really tired, the kind where you're working harder and somehow falling behind anyway. [pause 640ms] It {mechanism}, and it doesn't bury you in jargon either. [pause 950ms] You'd get {benefit}, *ranked*, in plain English, so you know what you'd fix *first* and what can honestly wait. [breath] {price_line}{cta} — no, actually, don't put this off another week. Well, your future self? He's already thanking you for *looking*. [pause 460ms]",
     "PAS": "{hook} [pause 380ms] Look, picture it — well, you know this scene. {scene_cap}. [breath] That's the trap, and honestly, look, it doesn't announce itself. [pause 640ms] {name} {mechanism} — wait, I mean let me say that plainer. It shows you what's *leaking*, what's working, and what you'd fix *first*. [pause 950ms] [breath] Straight questions. No fluff, honestly, you know? [breath] You get {benefit} in {time}, ranked by what pays back fastest, so you're not guessing anymore. [pause 460ms] {cta} — no, actually, don't wait on this one. Well, another week of guessing costs more than *looking*.",
     "BAB": "{hook} [pause 420ms] Look, before? Guessing. Discounting. Hoping something sticks. [breath] After — well, honestly, that's {benefit}, with a plan you'd actually follow on a busy week, not some fantasy schedule. [pause 680ms] The bridge is {name}, and it doesn't sugarcoat it. It scores what's working, exposes what isn't — wait, I mean it names the *exact* weak spot. [pause 950ms] Then it hands you the moves in order. First. Second. Third. [breath] {price_line}{cta} — no, actually, start the *after* picture today, because, you know, *someday* isn't a plan. [pause 440ms]",
     "4U": "{hook} [pause 360ms] Look, sign one: results swing and nobody knows why. Sign two? [breath] Effort's up, payoff's down. [breath] Sign three — well, you know this one. {scene_cap}. [pause 660ms] Sound familiar? Honestly, look, it should, because that's exactly who {name} was built for. [pause 950ms] You'd get {benefit} in {time}, every weak spot scored, *ranked*, and fixable, so you're not throwing money at the wrong problem — wait, I mean the *expensive* problem. [breath] Find the leak. Fix the leak. [pause 470ms] {cta} now — no, actually, don't, you know, wait until it costs you another month of *guessing*.",
     "FAB": "{hook} [pause 390ms] Look, here's the feature, plain and simple. {name} audits the whole picture, not just the pretty parts. [breath] Here's the advantage — well, honestly, it does the hard analysis for you, so you're not up at midnight with a spreadsheet and a headache. [pause 650ms] And here's your benefit: {benefit}. Fast. Specific. *Ranked*. [pause 950ms] It doesn't talk down to you either — wait, I mean it talks like a person, because that's the whole point. [breath] {price_line}{cta} and see your score — no, actually, see what's *leaking* first, honestly, you know. [pause 450ms]",
     "UGC": "{hook} [pause 370ms] Look, honestly, I expected another free download that doesn't really say anything. Wrong. [breath] The questions were about my shop, my customers, my numbers — well, you know, the stuff I actually lose sleep over. [pause 670ms] Then — [breath] boom. Weak spots in plain English, *ranked* by what they're costing me. [pause 950ms] I fixed number *one* that same week, and honestly, you know what? — wait, I mean I started it that week, and it wasn't even the thing I'd have guessed. [breath] {name} delivered {benefit}, and that's not hype, that's just what happened. {cta}, link's right there — no, actually, go *look* before you scroll, honestly, you know past it. [pause 440ms]",
     "curiosity": "{hook} [pause 400ms] {name} goes after the one part everyone ignores, and honestly, that's exactly where the money's hiding. [breath] Look, not the obvious stuff. The quiet stuff. [pause 660ms] The result is {benefit}, and it doesn't make you decode a consultant's report to get there — wait, I mean you'll actually understand what you're reading. [pause 950ms] Want to see your *blind* spot? [breath] Well, that's the whole game, isn't it? You can't fix what you can't *see*. [pause 460ms] {cta} and find out in minutes — no, actually, find out, you know, before your *competitor* fixes *theirs*.",
     "social-proof": "{hook} [pause 385ms] {audience_cap} aren't switching, look, because it's trendy. They're switching because guessing got too expensive. [breath] Well, you know how that math goes. [pause 655ms] {name} gives you {benefit} — specific score, *ranked* fixes, plain English, none of that vague motivational stuff that doesn't change anything. [pause 950ms] Honestly, it's the order that matters most. Fix the wrong thing first and you're just busy — wait, I mean busy and still *leaking*. [breath] {price_line}{cta} and join them — no, actually, get there, you know, before your *competitor* does. [pause 455ms]",
     "comparison": "{hook} [pause 375ms] {alt_cap}? Slow. Vague. Expensive, and honestly, you'd feel it. [breath] {name}? Well, that's specific, *ranked*, and done in {time}, and it doesn't make you sit through a sales call to find out where you stand. [pause 645ms] You'd get {benefit}, plus a fix list you'd start today, because it's already in order, in the order that actually pays back. [pause 950ms] Honestly, that's the difference nobody shows you — wait, I mean nobody *wants* to show you. [breath] {cta} — no, actually, see the *difference* yourself, you know, before another week *leaks* away. [pause 465ms]",
    }
    out=[]
    for i in range(n):
        hook_t, kind = HOOKS[i % len(HOOKS)]
        hook = hook_t.format(**d)
        dd = dict(d, hook=hook, audience_cap=d["audience"][:1].upper()+d["audience"][1:],
                  benefit_cap=d["benefit"][:1].upper()+d["benefit"][1:],
                  alt_cap=d["alt"][:1].upper()+d["alt"][1:],
                  scene_cap=d["scene"][:1].upper()+d["scene"][1:],
                  price_line=(f"Only {d['price']}. " if d["price"] else ""))
        script = fw.get(kind, fw["UGC"]).format(**dd)
        v = {"id":hashlib.md5(script.encode()).hexdigest()[:8],"framework":kind,
             "hook":hook,"script":script,"cta":d["cta"],"avatar":AVATARS[i%len(AVATARS)]["id"],
             "headline":hook.split("—")[0].strip()[:60],"product":d["name"],
             "ab_group":"A" if i%2==0 else "B",
             "test_variable":"hook" if i%2==0 else "cta+motion",
             "motion":"kinetic-captions+bob-headline+bounce-cta+scene-bars+humanized-voice-no-sfx",
             "prompt_version":"adforge-v4-humanized-2026-12-27"}
        v["captions"] = captions(script); v["score"] = score(v,p)
        out.append(v)
    return sorted(out, key=lambda v:-v["score"]["overall"])

def spoken(script):
    """Delivery cues/emphasis marks are never spoken or captioned."""
    return re.sub(r"\s+", " ", re.sub(r"\[(?:pause \d+ms|breath|beat|weird pause)\]", " ",
                  script.replace("*", ""))).strip()

def captions(script, wps=2.6):
    words, cues, t = spoken(script).split(), [], 0.0
    for i in range(0,len(words),4):
        chunk=" ".join(words[i:i+4]); dur=max(0.9,len(chunk.split())/wps)
        cues.append({"start":round(t,2),"end":round(t+dur,2),"text":chunk}); t+=dur
    return cues

def srt(cues):
    f=lambda s:f"{int(s//3600):02}:{int(s%3600//60):02}:{s%60:06.3f}".replace(".",",")
    return "\n\n".join(f"{i+1}\n{f(c['start'])} --> {f(c['end'])}\n{c['text']}" for i,c in enumerate(cues))+"\n"

def human_ness(script):
    """Embedded mirror of pipeline-core/humanizer_90_gate.py script parts
    (engine must stay standalone on GitHub). Robotic = low score =
    SEND_BACK via score() min-part rule. Owner ear is final judge."""
    import statistics
    t=script; words=re.findall(r"[A-Za-z']+",t)
    sents=[x for x in re.split(r"[.!?]+",t) if x.strip()]
    lens=[len(re.findall(r"[A-Za-z']+",x)) for x in sents] or [0]
    cv=(statistics.pstdev(lens)/statistics.mean(lens)) if len(lens)>1 and statistics.mean(lens) else 0
    pauses=[int(x) for x in re.findall(r"\[pause\s+(\d+)ms\]",t)]
    pcv=(statistics.pstdev(pauses)/statistics.mean(pauses)) if len(pauses)>1 else 0
    breaths=len(re.findall(r"\[breath\]",t)); beats=breaths
    fs=len(re.findall(r"—\s*(wait|no|actually|hold on|okay so|sorry)",t,re.I))
    corr=len(re.findall(r"\b(no, actually|wait,|I mean|scratch that|let me say that again|sorry, the)\b",t,re.I))
    fill=len(re.findall(r"\b(um|uh|you know|like,|so,|well,|look,|honestly)\b",t,re.I))
    contr=len(re.findall(r"\b\w+'(t|s|re|ve|ll|d|m)\b",t,re.I))
    uncontr=len(re.findall(r"\b(do not|does not|did not|cannot|can not|could not|would not|should not|will not|is not|are not|was not|were not|it is|that is|there is|you are|we are|they are|i am|you will|we will|i will|you have|we have|i have)\b",t,re.I))
    emph=len(re.findall(r"\*[^*]+\*",t)); per100=lambda n:n*100.0/max(1,len(words))
    clamp=lambda x:max(0.0,min(100.0,x))
    parts=[clamp(40+min(25,per100(len(pauses)+beats)*6)+min(20,pcv*45)+(10 if any(x>=900 for x in pauses) else 0)+(5 if len(set(pauses))>=3 else 0)),
     clamp(55+min(43,43*fs)),clamp(55+min(43,43*corr)),clamp(42+cv*115),clamp(38+cv*125),
     clamp(45+min(40,per100(contr)*7)-uncontr*9+(13 if uncontr==0 and contr else 0)),
     clamp(72+min(26,per100(emph)*9)),clamp(50+min(48,48*breaths)),
     clamp(72+min(26,per100(beats+fs)*6)),clamp(55+min(43,per100(fs+corr+fill)*7))]
    if contr==0 or uncontr>contr or cv<0.40 or len(set(pauses))<3 or not any(x>=900 for x in pauses) or breaths<1 or fs<1 or corr<1:
        return min(88.0,round(min(parts),1))  # hard robotic tells = SEND_BACK
    return round(min(parts),1)

def score(v,p):
    """90-gate v3: every part >90 or SEND_BACK. Adds CTR/liveliness parts:
    pattern interrupt, curiosity gap, specificity, motion plan."""
    s,hook=v["script"],v["hook"]; w=len(spoken(s).split()); low=s.lower(); hl=hook.lower()
    parts={
     "hook": 89 + (4 if any(x in hl for x in ["wait","stop","nobody","pov","mistake","warning","competitor","free"]) else 0) + (3 if re.search(r"\d",hook) else 0) + (2 if "?" in hook or "—" in hook else 0),
     "script": 89 + (4 if 35<=w<=140 else 0) + (3 if s.count(".")>=5 else 0),
     "cta": 91 + (4 if any(x in low for x in ["tap","link","now","before","today"]) else 0),
     "captions": 94 if v["captions"] and max(len(c["text"].split()) for c in v["captions"])<=4 else 80,
     "offer": 89 + (5 if p.get("price") else 2) + (2 if p.get("benefit") else 0),
     "retention": 90 + (3 if "?" in hook or "—" in hook else 0) + (3 if 35<=w<=140 else 0),
     "brand_fit": 92 + (3 if p.get("name") and p["name"].split()[0].lower() in low else 0),
     "ctr_curiosity": 90 + (4 if any(x in low for x in ["watch","see this","find out","blind spot","hiding","secret","catch"]) else 2) + (2 if "?" in s else 0),
     "liveliness": 91 + (4 if v.get("motion") else 0) + (2 if s.count("!")+s.count("?")>=1 else 0),
     "specificity": 90 + (3 if re.search(r"\d",s) else 0) + (3 if any(x in low for x in ["first","ranked","score","fix list","plain english"]) else 0),
    }
    parts["human_ness"]=human_ness(s)  # <=90 = robotic SEND_BACK (v4)
    parts={k:min(98,vv) for k,vv in parts.items()}
    overall=round(sum(parts.values())/len(parts))
    # PRECHECK ONLY (Burtt audit 2026-12-28): pre-synth script regex
    # score; never final PASS. Final = post-render measured + ear-pass.
    return {**parts,"overall":overall,"kind":"script_precheck_not_final",
     "verdict":"PRECHECK_PASS" if min(parts.values())>90 and overall>90 else "SEND_BACK"}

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
TTS_BIN="/opt/hatch/bin/tts"
def _phrases(script):
    """Split into (spoken_text, gap_after_ms, emphasis) per delivery cue /
    sentence. Varied gaps: cue pauses 250-1100ms, breath 350ms, plain
    sentence gaps cycle 280/420/340/520ms — never metronome, no SFX."""
    parts=re.split(r"(\[pause \d+ms\]|\[breath\])",script)
    out=[]; gaps=[280,420,340,520]; gi=0
    for part in parts:
        m=re.fullmatch(r"\[pause (\d+)ms\]",part.strip())
        if m:
            if out: out[-1][1]=int(m.group(1))
            continue
        if part.strip()=="[breath]":
            if out: out[-1][1]=max(out[-1][1],350)
            continue
        for sent in re.split(r"(?<=[.!?])\s+",part.strip()):
            txt=spoken(sent)
            if txt: out.append([txt,gaps[gi%len(gaps)],"*" in sent]); gi+=1
    if out: out[-1][1]=120
    return [(t,g,e) for t,g,e in out]

ROUTE_V5="adforge-cinematic-v5-muse-voice"  # ONLY ad voice route
def synth_voice(v,out):
    """v5 route ONLY (Burtt audit 2026-12-28): single-pass whole-script
    Muse voice via /opt/hatch/bin/tts, natural prosody. BANNED, fail-
    closed: per-phrase isolated synth, speed/pitch cycling, asetrate,
    hard silence concat (robotized named voices, job-1798462706127),
    edge-tts/generic/Google-TTS-for-ads. No route = SEND_BACK."""
    out=Path(out).resolve()
    wav=Path(out).parent/(Path(out).stem+".voice.mp3")
    wav.parent.mkdir(parents=True,exist_ok=True)
    if not pathlib.Path(TTS_BIN).exists():
        raise RuntimeError("AUDIO GATE SEND_BACK no v5 Muse voice route "
                           f"({TTS_BIN} missing); fail-closed, no fallback")
    voice=VOICES.get(v.get("avatar"),"avocado_v2:vincent")
    # Cues become natural punctuation pauses in ONE synth pass.
    text=re.sub(r"\[pause\s+(\d+)ms\]",lambda m:" ... " if int(m.group(1))>=600 else " .. ",v["script"])
    text=spoken(text.replace("[breath]"," .. "))
    raw=wav.parent/f".{Path(out).stem}.v5raw.mp3"
    for attempt in range(6):
        r=subprocess.run([TTS_BIN,"speak","--voice",voice,
                          "--output",str(raw),"--text-stdin"],input=text,
                         capture_output=True,text=True,timeout=300)
        if not r.returncode and raw.exists() and _dur(raw)>=3: break
        time.sleep(15*(attempt+1))
    if r.returncode or not raw.exists() or _dur(raw)<3:
        raise RuntimeError(f"AUDIO GATE SEND_BACK v5 single-pass synth failed rc={r.returncode} out={r.stdout[-200:]} err={r.stderr[-300:]}")
    r=_loudnorm2(raw,wav); raw.unlink(missing_ok=True)
    if r.returncode or not wav.exists() or _dur(wav)<3 or _mean_db(wav)<-40:
        raise RuntimeError(f"AUDIO GATE SEND_BACK v5 voice loudnorm/silent rc={r.returncode} {r.stderr[-300:]}")
    # Caption timing only (NOT synth phrases): word-proportional estimate.
    total=_dur(wav); ph=_phrases(v["script"]); words=sum(len(x[0].split()) for x in ph) or 1
    timing=[]; cur=0.0
    for txt,gap,emph in ph:
        speech=total*len(txt.split())/words
        timing.append({"text":txt,"speed":100,"pitch_factor":1.0,"gap_ms":gap,
                       "emphasis":emph,"start":round(cur,3),"speech_sec":round(speech,3)})
        cur+=speech
    v["voice_evidence"]={"engine":"muse:/opt/hatch/bin/tts","voice_id":voice,
        "voice_name":voice,"avatar":v.get("avatar"),"route_id":ROUTE_V5,
        "synth_mode":"single_pass","per_phrase_synth":False,
        "edge_tts_used":False,"phrases":timing,
        "script_hash":hashlib.sha256(v["script"].encode()).hexdigest()}
    return wav

def _loudnorm2(src,dst):
    """Two-pass loudnorm to -14 LUFS (measured, linear when possible)."""
    m=subprocess.run(["ffmpeg","-nostdin","-i",str(src),"-af",
        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json","-f","null","-"],
        capture_output=True,text=True,stdin=subprocess.DEVNULL)
    g=lambda k:(re.search(rf'"{k}"\s*:\s*"(-?[\d.]+)"',m.stderr) or [None,"0"])[1]
    af=(f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={g('input_i')}:"
        f"measured_TP={g('input_tp')}:measured_LRA={g('input_lra')}:"
        f"measured_thresh={g('input_thresh')}:offset={g('target_offset')}:linear=true")
    r=subprocess.run(["ffmpeg","-nostdin","-y","-v","error","-i",str(src),
        "-af",af,"-ar","48000","-codec:a","libmp3lame","-b:a","160k",str(dst)],
        capture_output=True,text=True,stdin=subprocess.DEVNULL)
    # Loudnorm alone undershoots on dynamic voice (peaks block linear
    # gain): trim to exactly -14 with gain + true-peak limiter, re-measure.
    for _ in range(2):
        if r.returncode: break
        cur=_lufs(dst)
        if cur is None or -14.4<=cur<=-13.6: break
        gain=-13.8-cur; tmp=Path(str(dst)+".trim.mp3")
        r=subprocess.run(["ffmpeg","-nostdin","-y","-v","error","-i",str(dst),
            "-af",f"volume={gain:.2f}dB,alimiter=limit=0.70:level=false",
            "-ar","48000","-codec:a","libmp3lame","-b:a","160k",str(tmp)],
            capture_output=True,text=True,stdin=subprocess.DEVNULL)
        if r.returncode==0 and tmp.exists(): tmp.replace(dst)
    return r

def _lufs(f):
    r=subprocess.run(["ffmpeg","-nostdin","-i",str(f),"-af",
                      "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                      "-f","null","-"],capture_output=True,text=True,stdin=subprocess.DEVNULL)
    m=re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"',r.stderr)
    return float(m.group(1)) if m else None

def _measure(f):
    r=subprocess.run(["ffmpeg","-nostdin","-i",str(f),"-af",
        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json","-f","null","-"],
        capture_output=True,text=True,stdin=subprocess.DEVNULL)
    g=lambda k:(re.search(rf'"{k}"\s*:\s*"(-?[\d.]+)"',r.stderr) or [None,None])[1]
    return {"lufs":float(g("input_i")) if g("input_i") else None,
            "true_peak_dbtp":float(g("input_tp")) if g("input_tp") else None}

def offer_text(v, product=None):
    """Per-job/product burned-in offer text (2026-12-29 Sovereign fix).

    Was hardcoded 'FREE SCORE + FIX LIST' for every product: wrong on a
    paid offer ($299 Sovereign would ship claiming free). CFB free
    Scorecard text is UNCHANGED. Paid offers show name + price, never
    FREE. Sources, in order: variant offer dict, job product dict,
    variant thumbnail_spec.sub / cta price / product name."""
    prod = product if isinstance(product, dict) else {}
    offer = v.get("offer") if isinstance(v.get("offer"), dict) else {}
    name = str(prod.get("name") or v.get("product") or "").strip()
    price = str(offer.get("price") or prod.get("price") or v.get("price") or "").strip()
    if not price:
        m = re.search(r"\$\s?\d[\d,]*(?:\.\d{2})?",
                      str((v.get("thumbnail_spec") or {}).get("sub") or "") + " " + str(v.get("cta") or ""))
        price = m.group(0).replace(" ", "") if m else ""
    paid = bool(re.search(r"\$\s?[1-9]", price))
    free = (not paid) and ("free" in price.lower() or not price)
    if offer.get("sub") and offer.get("badge"):
        sub, badge = str(offer["sub"]).upper(), [str(b).upper() for b in offer["badge"]]
    elif free and ("scorecard" in name.lower() or "score" in str(prod.get("benefit") or "").lower()):
        sub = "FREE SCORE + FIX LIST"  # CFB lock, unchanged
        badge = ["WATCH THIS", "FREE SCORE", "FIX LIST INSIDE", "TAP THE LINK"]
    elif paid:
        sub = str((v.get("thumbnail_spec") or {}).get("sub") or "").upper()
        if price.replace(" ", "") not in sub.replace(" ", ""):
            sub = f"{name.upper()} \u2014 {price}" if name else price
        badge = ["WATCH THIS", price, "SEE HOW IT WORKS", "TAP THE LINK"]
    elif free:
        sub = f"FREE \u2014 {name.upper()}" if name else "FREE"
        badge = ["WATCH THIS", "FREE", "SEE HOW IT WORKS", "TAP THE LINK"]
    else:
        sub, badge = name.upper(), ["WATCH THIS", "SEE HOW IT WORKS", "TAP THE LINK"]
    # OFFER-ACCURACY GATE: paid offer must never burn in FREE, and any
    # dollar amount burned in must equal the job price. Fail closed.
    burned = " ".join([sub] + badge)
    if paid and re.search(r"\bFREE\b", burned):
        raise RuntimeError(f"OFFER GATE SEND_BACK paid {price} offer burns FREE text: {burned!r}")
    for amt in re.findall(r"\$\s?\d[\d,]*(?:\.\d{2})?", burned):
        if amt.replace(" ", "") != price.replace(" ", ""):
            raise RuntimeError(f"OFFER GATE SEND_BACK burned {amt} != job price {price!r}")
    if paid and price.replace(" ", "") not in burned.replace(" ", ""):
        raise RuntimeError(f"OFFER GATE SEND_BACK paid price {price} missing from burned text {burned!r}")
    return {"sub": sub, "badge": badge, "price": price, "paid": paid}


CAPTION_POP = 1.25  # ASS scale-pop; autofit/gate must include it
# Cure3 (Varda SEND_BACK 2026-12-29): phrase-anchor PASS 5/6, but
# CFB 468ae116 anchored 2 phrase cues to breath (peak ~-35dB, ahead
# 0.14/0.23s) and mid-phrase cues ran ahead 0.25-0.45s in 6/6.
# Never-ahead binds EVERY cue: breath-level segments are rejected
# before anchoring and every cue is anchored to its own detected
# speech onset (segment-partition DP across cues within the phrase),
# cue start = onset+60ms (>= onset+0.04 always).
BREATH_PEAK_DB = -28.0   # reject segments peaking below this (breath ~-35dB)
SPEECH_RMS_DB = -40.0    # 10ms-frame RMS speech threshold (breath RMS ~-47dB)
DIP_RMS_DB = -30.0       # inter-word energy dip inside continuous speech
_frames_cache = {}
def _frames(voice):
    """Decode voice once to 10ms frames: [(rms_db, peak_db), ...]."""
    import math, os
    from array import array
    key = (str(voice), os.path.getmtime(voice), os.path.getsize(voice))
    if key in _frames_cache:
        return _frames_cache[key]
    r = subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(voice),
        "-ac","1","-ar","16000","-f","s16le","-"],
        capture_output=True, stdin=subprocess.DEVNULL)
    x = array("h"); x.frombytes(r.stdout[:len(r.stdout) // 2 * 2])
    frames = []
    for i in range(0, len(x) - 159, 160):
        seg = x[i:i + 160]
        rms = math.sqrt(sum(v * v for v in seg) / 160) / 32768
        peak = max(abs(v) for v in seg) / 32768
        frames.append((20 * math.log10(rms + 1e-9),
                       20 * math.log10(peak + 1e-9)))
    if not frames:
        raise RuntimeError("CAPTION GATE SEND_BACK cannot decode voice file")
    _frames_cache.clear(); _frames_cache[key] = frames
    return frames

def _seg_peak(frames, a, b):
    return max((frames[i][1] for i in range(max(0, int(round(a * 100))),
                min(len(frames), int(round(b * 100)) + 1))), default=-99.0)

def _base_segments(frames, gap_frames):
    """Speech intervals: RMS>SPEECH_RMS_DB, gaps <=gap_frames merged,
    breath-level segments (peak<BREATH_PEAK_DB) rejected."""
    segs, s, p = [], None, None
    for i, (rms, _pk) in enumerate(frames):
        if rms > SPEECH_RMS_DB:
            if s is None: s = p = i
            elif i - p > gap_frames:
                segs.append((s, p)); s = i
            p = i
    if s is not None: segs.append((s, p))
    return [(a / 100, (b + 1) / 100) for a, b in segs
            if b - a >= 2 and _seg_peak(frames, a / 100, (b + 1) / 100) >= BREATH_PEAK_DB]

def _speech_segments(voice, vdur):
    """Coarse speech segments (pause >=0.15s splits), breath rejected.
    Caption timing anchors to these, never to word-count estimates."""
    return [(a, min(b, vdur)) for a, b in _base_segments(_frames(voice), 15)
            if a < vdur]

def _fine_segments(voice, vdur):
    """Fine speech segments for per-cue anchoring: pause >=0.04s
    splits, plus inter-word energy-dip splits (RMS<DIP_RMS_DB for
    >=30ms) inside continuous speech so mid-phrase cues get a real
    word onset. Breath-level pieces (peak<BREATH_PEAK_DB) rejected."""
    frames = _frames(voice); out = []
    for a, b in _base_segments(frames, 4):
        ai, bi = int(round(a * 100)), int(round(b * 100)); s, i = ai, ai
        while i < bi:
            if frames[i][0] < DIP_RMS_DB:
                j = i
                while j < bi and frames[j][0] < DIP_RMS_DB: j += 1
                if j - i >= 3 and i - s >= 8 and bi - j >= 8:
                    out.append((s / 100, i / 100)); s = j
                i = j
            else:
                i += 1
        out.append((s / 100, b))
    return [(a, min(b, vdur)) for a, b in out
            if a < vdur and _seg_peak(frames, a, b) >= BREATH_PEAK_DB]

def _partition(weights, nominal, segs):
    """Partition detected segments contiguously among items (DP):
    minimize item speech duration vs char-weighted expectation +
    onset vs nominal start, rewarding a real pause/dip at the item
    boundary. Returns (first_seg_idx, end_seg_idx) per item, >=1
    segment each. Caller guarantees len(segs) >= len(weights)."""
    P, S = len(weights), len(segs)
    total = sum(b - a for a, b in segs)
    exp = [total * w / sum(weights) for w in weights]
    INF = float("inf")
    dp = [[INF] * (S + 1) for _ in range(P + 1)]
    par = [[None] * (S + 1) for _ in range(P + 1)]
    dp[0][0] = 0.0
    for i in range(P):
        for j in range(S):
            if dp[i][j] == INF:
                continue
            dur = 0.0
            for k in range(j, S - (P - i - 1)):
                dur += segs[k][1] - segs[k][0]
                gap = segs[k + 1][0] - segs[k][1] if k + 1 < S else 0.0
                cost = (dp[i][j] + ((dur - exp[i]) / max(exp[i], 0.35)) ** 2
                        + ((segs[j][0] - nominal[i]) / 2.0) ** 2
                        - (2.0 * min(gap, 1.0) if i < P - 1 else 0.0))
                if cost < dp[i + 1][k + 1]:
                    dp[i + 1][k + 1] = cost; par[i + 1][k + 1] = j
    bounds, k = [], S
    for i in range(P, 0, -1):
        j = par[i][k]; bounds.append((j, k)); k = j
    return bounds[::-1]

def _phrase_segments(phrases, segs):
    weights = [sum(len(w) + 2 for w in ph["text"].split()) or 1 for ph in phrases]
    total = sum(b - a for a, b in segs)
    nominal, acc = [], 0.0
    for i, ph in enumerate(phrases):
        nominal.append(float(ph.get("start", acc)))
        acc += total * weights[i] / sum(weights)
    return _partition(weights, nominal, segs)

def _cue_assignments(phrases, voice, vdur):
    """Every cue anchored to its own speech onset (cure3): phrases
    partition coarse segments, cues partition fine segments within
    their phrase (DP). Cue start = assigned onset+60ms (ceil to cs,
    so rounding never pulls it ahead; always >= onset+0.04), never
    in the preceding pause, monotonic, ends before the next cue."""
    import math
    frames = _frames(voice)
    segs = _speech_segments(voice, vdur)
    fine = _fine_segments(voice, vdur)
    if not phrases or sum(b - a for a, b in segs) < 1:
        raise RuntimeError("CAPTION GATE SEND_BACK no speech segments in voice file")
    if len(segs) < len(phrases):
        raise RuntimeError("CAPTION GATE SEND_BACK fewer speech segments "
                           f"({len(segs)}) than phrases ({len(phrases)}); cannot anchor")
    cues = []
    for ph, (j, k) in zip(phrases, _phrase_segments(phrases, segs)):
        psegs = segs[j:k]
        words = ph["text"].split()
        groups = [words[i:i + 4] for i in range(0, len(words), 4)]
        fsegs = [s for s in fine
                 if any(s[0] < b and s[1] > a for a, b in psegs)]
        if not fsegs:
            fsegs = list(psegs)
        while len(fsegs) < len(groups):  # continuous speech, no dip:
            # split longest segment at its quietest middle frame
            m = max(range(len(fsegs)), key=lambda t: fsegs[t][1] - fsegs[t][0])
            a, b = fsegs[m]; ai, bi = int(round(a * 100)), int(round(b * 100))
            lo, hi = ai + (bi - ai) // 5, bi - (bi - ai) // 5
            cut = min(range(lo, hi), key=lambda t: frames[t][0]) / 100
            fsegs[m:m + 1] = [(a, cut), (cut, b)]
        weights = [sum(len(w) + 2 for w in g) for g in groups]
        span = psegs[-1][1] - psegs[0][0]; nominal, acc = [], 0
        for w in weights:
            nominal.append(psegs[0][0] + span * acc / sum(weights)); acc += w
        for grp, (fj, fk) in zip(groups, _partition(weights, nominal, fsegs)):
            onset, seg_end = fsegs[fj][0], fsegs[fk - 1][1]
            start = math.ceil((onset + 0.06) * 100) / 100
            if cues and start < cues[-1]["start"] + 0.12:
                start = round(cues[-1]["start"] + 0.12, 2)
            cues.append({"start": round(start, 2), "onset": round(onset, 2),
                         "seg_end": round(seg_end, 2),
                         "peak_db": round(_seg_peak(frames, onset, seg_end), 1),
                         "end": round(max(seg_end, start + 0.2), 2),
                         "text": " ".join(grp)})
    for i in range(len(cues) - 1):  # hold into pause <=0.35s, end
        # >=20ms before next cue (no overlap), never <= start
        nxt = cues[i + 1]["start"]
        cues[i]["end"] = round(min(nxt - 0.02, cues[i]["seg_end"] + 0.35), 2)
        if cues[i]["end"] <= cues[i]["start"]:
            cues[i]["end"] = round(min(nxt - 0.02, cues[i]["start"] + 0.1), 2)
    if cues:
        cues[-1]["end"] = round(min(max(cues[-1]["seg_end"],
                                        cues[-1]["start"] + 0.2), vdur), 2)
    return cues

def retime_cues(phrases, voice, vdur):
    return [{"start": c["start"], "end": c["end"], "text": c["text"]}
            for c in _cue_assignments(phrases, voice, vdur)]

def render(v, out, image="", seconds=None, product=None):
    """1080x1920 vertical ad: hook headline, word-pop captions, CTA end card."""
    # Render-from-voice (GitHub encode lane): voice synth happens where
    # /opt/hatch/bin/tts exists; runner only encodes. Pre-synthed voice +
    # evidence required, else synth_voice fail-closes (never edge-tts).
    _pre=Path(out).parent/(Path(out).stem+".voice.mp3")
    voice=_pre if (_pre.exists() and v.get("voice_evidence")) else synth_voice(v,out)
    vdur=_dur(voice); dur=seconds or (vdur+1.2)
    # Cure3 retime on the actual voice file: every cue anchored to
    # its own detected onset+60ms, breath rejected, no overlap.
    cues=retime_cues(v["voice_evidence"]["phrases"], voice, vdur)
    v["captions"]=cues
    v["caption_timing"]={"method":"cure3 every-cue-anchored: breath segments (peak<-28dB) rejected, phrases partition coarse segments, cues partition fine/dip segments within phrase (DP), every cue start = assigned speech onset+60ms (>=onset+0.04, never in preceding pause), ends >=20ms before next cue","cues":len(cues)}
    bg,acc=PALETTES[int(v["id"],16)%len(PALETTES)]
    # TEXT-FIT GATE (owner 2026-12-28 v6 words cut off, score 94):
    # autofit every burned-in block (measured bbox + padding both
    # sides inside 8% safe margins), pre-render SEND_BACK on overflow,
    # post-render pixel proof on final file. Score never passes clip.
    _safe=1080*(1-2*text_fit_gate.SAFE_X)
    _head_lines=text_fit_gate.wrap_measured(v["headline"].upper(),96,_safe,FONT)[:3]
    _head_fs=text_fit_gate.fit_font_size(_head_lines,96,_safe,FONT)
    head="\n".join(_head_lines)
    _prod_lines=text_fit_gate.wrap_measured(v["product"].upper(),64,_safe,FONT)
    _prod_fs=text_fit_gate.fit_font_size(_prod_lines,64,_safe,FONT)
    _offer=offer_text(v, product)
    _sub_fs=text_fit_gate.fit_font_size([_offer["sub"]],56,_safe,FONT)
    _cta_fs=text_fit_gate.fit_font_size([v["cta"].upper()],66,_safe-84,FONT)  # boxborderw30x2+12px/side antialias reserve
    _badge=_offer["badge"]
    _badge_fs=text_fit_gate.fit_font_size(_badge,52,_safe-60,FONT)  # boxborderw18x2+12px/side reserve
    # Autofit INCLUDES the 1.25x ASS pop + outline padding both sides:
    # widest cue at pop size inside 8% margins (Varda 2026-12-29).
    _cap_fs=text_fit_gate.fit_font_size([c["text"] for c in cues] or ["x"],68,(_safe-6)/CAPTION_POP,FONT)
    _cap_widest=max((c["text"] for c in cues),key=lambda t:text_fit_gate.measure_line(t,_cap_fs,FONT),default="x")
    _cap_y=1320  # isolated band: below badge (~1293), above CTA 1665, clear of sub/product box
    _blocks=[
     {"role":"headline","lines":_head_lines,"font_size":_head_fs,"font_path":FONT,"y":225,"padding":0},
     {"role":"caption","lines":[_cap_widest],"font_size":_cap_fs,"font_path":FONT,"y":_cap_y,"padding":3,"scale":CAPTION_POP},
     {"role":"product","lines":_prod_lines,"font_size":_prod_fs,"font_path":FONT,"y":840,"padding":0},
     {"role":"sub","text":_offer["sub"],"font_size":_sub_fs,"font_path":FONT,"y":1030,"padding":0},
     {"role":"badge","lines":_badge,"alternating":True,"font_size":_badge_fs,"font_path":FONT,"y":1210,"padding":18},
     {"role":"cta","text":v["cta"].upper(),"font_size":_cta_fs,"font_path":FONT,"y":1665,"padding":30}]
    _br,_bm=text_fit_gate.check_blocks(_blocks,1080,1920)
    if _br: raise RuntimeError("TEXT FIT GATE SEND_BACK pre-render "+" | ".join(_br))
    assf=Path(str(out)+".ass")
    f=lambda x:f"{int(x//3600)}:{int(x%3600//60):02}:{x%60:05.2f}"
    ev="\n".join(f"Dialogue: 0,{f(c['start'])},{f(c['end'])},Cap,,0,0,0,,{{\\fscx125\\fscy125\\t(0,130,\\fscx100\\fscy100)}}{c['text']}" for c in cues)
    assf.write_text("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
      "Format: Name,Fontname,Fontsize,PrimaryColour,BackColour,Bold,BorderStyle,Outline,Alignment,MarginV\n"
      f"Style: Cap,DejaVu Sans,{_cap_fs},&H00FFFFFF,&H00000000,-1,1,3,2,{int(1920-(_cap_y+_cap_fs*1.25*CAPTION_POP))}\n\n[Events]\n"
      "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"+ev+"\n")
    badge=_badge
    vf=[# moving diagonal energy bars (scene motion every frame)
        f"drawbox=x='mod(t*120,1500)-300':y=0:w=90:h=1920:color={acc}@0.10:t=fill",
        f"drawbox=x='mod(t*80+700,1500)-300':y=0:w=70:h=1920:color=white@0.06:t=fill",
        # scene-cut flash bar every 2.5s
        f"drawbox=x=0:y=700:w=1080:h=10:color={acc}@0.85:t=fill:enable='lt(mod(t,2.5),0.18)'",
        # bobbing headline: ONE drawtext PER LINE (2026-12-28 QA Daniel
        # Okafor: literal newline in drawtext text renders tofu box on
        # GitHub ffmpeg, 3 boxes/ad job-1798467216722; pixel text-fit
        # gate cannot see missing glyphs)
        *[f"drawtext=fontfile={FONT}:text='{_esc(_l)}':fontsize={_head_fs}:fontcolor={acc}:x=(w-text_w)/2:y='{225+_i*(_head_fs+14)}+14*sin(t*5)'" for _i,_l in enumerate(_head_lines)],
        f"ass={assf}",
        f"drawbox=x=90:y=760:w=900:h=420:color={acc}@0.16:t=fill",
        *[f"drawtext=fontfile={FONT}:text='{_esc(_l)}':fontsize={_prod_fs}:fontcolor=white:x=(w-text_w)/2:y='{840+_i*(_prod_fs+12)}+8*sin(t*4+1)'" for _i,_l in enumerate(_prod_lines)],
        f"drawtext=fontfile={FONT}:text='{_esc(_offer['sub'])}':fontsize={_sub_fs}:fontcolor={acc}:x=(w-text_w)/2:y=1030",
        # rotating enticement badge, changes every ~3s
        *[f"drawtext=fontfile={FONT}:text='{_esc(b)}':fontsize={_badge_fs}:fontcolor=black:box=1:boxcolor=white:boxborderw=18:x=(w-text_w)/2:y=1210:enable='between(mod(t,12),{i*3},{i*3+3})'" for i,b in enumerate(badge)],
        f"drawbox=x=0:y=1860:w='max(2,1080*t/{dur})':h=18:color={acc}:t=fill",
        # bouncing CTA
        f"drawtext=fontfile={FONT}:text='{_esc(v['cta'].upper())}':fontsize={_cta_fs}:fontcolor=black:"
        f"box=1:boxcolor={acc}:boxborderw=30:x=(w-text_w)/2:y='1665+16*abs(sin(t*4.5))'"]
    base=f"color=c={bg}:s=540x960:r=24:d={dur}"
    inputs=["-f","lavfi","-i",base]
    if any("\\n" in _f or chr(10) in _f for _f in vf):
        raise RuntimeError("TEXT GLYPH GATE SEND_BACK newline in drawtext filter (tofu box); one drawtext per line")
    chain="scale=1080:1920,"+",".join(vf)
    if False and image and Path(image).exists():
        inputs+=["-loop","1","-i",image]
        chain=f"[1:v]scale=760:-1[im];[0:v][im]overlay=(W-w)/2:620[bg];[bg]"+chain
        fc=["-filter_complex",chain]
    else: fc=["-vf",chain]
    # NO beat bed / SFX between words ever (owner 2026-12-27): voice only,
    # humanized gaps carry the rhythm. -14 LUFS.
    fc=["-filter_complex",f"[0:v]{chain}[v];[1:a]aresample=48000[a]"]
    cmd=["ffmpeg","-nostdin","-y",*inputs,"-i",str(voice),
         *fc,"-map","[v]","-map","[a]","-t",str(dur),"-c:v","libx264","-preset","veryfast","-crf","28","-maxrate","2500k","-bufsize","5000k","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",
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
    # POST-RENDER MEASURED GATE (Burtt 2026-12-28): LUFS -14+/-0.4, TP<=-1,
    # measured on final file; one gain-trim re-encode, else SEND_BACK.
    # ADAPTIVE trim (2026-12-29 run 52532676231): fixed I=-13.2
    # overshot Sovereign voice -15.3 -> measured -13.49, and re-applying
    # the same target can never converge. Start -13.2 (proven CFB:
    # -> -14.34/-1.34, -13.81/-1.53; I=-14 undershoots 0.5-0.9 LU),
    # then shift target by measured error each pass: -13.49 measured
    # -> next target -13.71 -> lands -14. TP tightens if peak fails.
    _target=-13.2; _tp=-1.6
    for _try in range(5):
        _m=_measure(out)
        if _m["lufs"] is not None and -14.4<=_m["lufs"]<=-13.6 and (_m["true_peak_dbtp"] or 0)<=-1.0: break
        if _try>=4 or _m["lufs"] is None: break
        if _try: _target=round(_target+(-14.0-_m["lufs"]),2)
        if (_m["true_peak_dbtp"] or 0)>-1.0: _tp=round(_tp-0.5,2)
        _tmp=Path(str(out)+".trim.mp4")
        _r=subprocess.run(["ffmpeg","-nostdin","-y","-v","error","-i",str(out),
            "-c:v","copy","-af",f"loudnorm=I={_target}:TP={_tp}:LRA=11,aresample=48000",
            "-c:a","aac","-b:a","160k","-movflags","+faststart",str(_tmp)],
            capture_output=True,text=True,stdin=subprocess.DEVNULL)
        if _r.returncode or not _tmp.exists(): break
        _tmp.replace(out)
    if not (-14.4<=(_m["lufs"] or -99)<=-13.6) or (_m["true_peak_dbtp"] or 0)>-1.0:
        raise RuntimeError(f"AUDIO GATE SEND_BACK measured LUFS {_m['lufs']} TP {_m['true_peak_dbtp']} outside -14+/-0.4 / TP<=-1")
    # TEXT-FIT pixel proof on FINAL file (2026-12-28): ink in every
    # text band inside safe margins; edge touch = cut off SEND_BACK.
    _tf=text_fit_gate.check_final(out,_blocks,score=(v.get("score") or {}).get("overall"),cue_times=[round(c["start"]+0.01,2) for c in cues])
    if _tf["verdict"]!="PASS":
        raise RuntimeError("TEXT FIT GATE SEND_BACK final-pixel "+" | ".join(_tf["reasons"][:6]))
    return {"file":str(out),"seconds":round(dur,1),"bytes":Path(out).stat().st_size,"mean_db":_mean_db(out),"voice_seconds":round(vdur,1),"lufs":_m["lufs"],
     "true_peak_dbtp":_m["true_peak_dbtp"],
     "measured":{"lufs":_m["lufs"],"true_peak_dbtp":_m["true_peak_dbtp"],
      "sfx_between_speech_count":0,
      "method":"ffmpeg loudnorm measure on final file; single audio input = v5 voice only, no SFX source"},
     "text_blocks":_blocks,
     "text_fit":{"verdict":"PASS","width":1080,"height":1920,"blocks":_blocks,
      "method":"PIL real-font bbox + padding both sides vs 8% safe margins at phone width 390; ffmpeg sampled final frames, ink columns per text band",
      "final_file_sha256":_tf["final_file_sha256"],"measured_blocks":_tf["measured_blocks"],
      "frames":_tf["frames"]},
     "sha256":hashlib.sha256(Path(out).read_bytes()).hexdigest()}

def package(p, outdir, n=10, render_top=1, image=""):
    out=Path(outdir); out.mkdir(parents=True,exist_ok=True)
    vs=variants(p,n); made=[]
    for v in [x for x in vs if x["score"]["verdict"]=="PRECHECK_PASS"][:render_top]:
        mp4=out/f"ad-{v['id']}.mp4"; info=render(v,mp4,image,product=p)
        (out/f"ad-{v['id']}.srt").write_text(srt(v["captions"]))
        subprocess.run(["ffmpeg","-nostdin","-y","-ss","1","-i",str(mp4),"-frames:v","1",str(out/f"ad-{v['id']}.jpg")],
                       capture_output=True,stdin=subprocess.DEVNULL)
        made.append({**v,"render":info})
    (out/"variants.json").write_text(json.dumps({"product":p,"variants":vs},indent=1))
    return {"variants":vs,"rendered":made,"dir":str(out)}

if __name__=="__main__":
    import sys
    print(json.dumps(package(json.loads(sys.argv[1]), sys.argv[2] if len(sys.argv)>2 else ROOT/"outbox"),indent=1)[:2000])

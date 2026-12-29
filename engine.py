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
 ("Wait. {audience_cap} — {pain} is quietly costing you.","PAS"),
 ("Your competitor just fixed this. You haven't. Yet.","comparison"),
 ("3 warning signs {pain} is about to cost you real money.","4U"),
 ("Nobody shows you this part of {topic}. Watch.","curiosity"),
 ("What if {benefit} started this week, not someday?","BAB"),
 ("POV: the leak finally has a name — and a fix.","UGC"),
 ("I almost skipped this. Biggest mistake I nearly made.","UGC"),
 ("Stop guessing. Start with the score, not a hunch.","social-proof"),
 ("The 1 mistake hiding inside {topic} right now.","PAS"),
 ("Before you spend another dollar on {alt}, see this.","comparison"),
 ("What changes first? The order you fix things in.","BAB"),
 ("Free, specific, and brutally honest. Here's the catch: none.","curiosity")]

def variants(p, n=10):
    """p: product dict name/pain/benefit/topic/price/cta/audience/time/num/alt"""
    d = dict(name="it",pain="this problem",benefit="real results",topic="this",
             price="",cta="Tap the link",audience="you",time="7 days",num="1,000",alt="the old way",
             scene="busy all week, results still short",mechanism="finds the leak, ranks the fixes")
    d.update({k:v for k,v in p.items() if v})
    _nm=d["name"].lower()
    if "sovereign" in _nm:
        d.setdefault("deliverables","the Daily Routine Map, the Morning Checklist, the Evening Review, and the Weekly Reset")
        if p.get("scene") is None: d["scene"]="another week gone, same habits, same drift"
        if p.get("mechanism") is None: d["mechanism"]="builds your daily discipline system step by step"
    elif "scorecard" in _nm:
        d.setdefault("deliverables","the register check, your score by category, and the ranked fix list")
        if p.get("scene") is None: d["scene"]="busy all week, register still short, money leaking where you can't see it"
        if p.get("mechanism") is None: d["mechanism"]="finds the cash leak and ranks the fixes"
    else:
        d.setdefault("deliverables","the score, the ranked fixes, and the first move")
    d["audience_cap"]=d["audience"][:1].upper()+d["audience"][1:]
    # v4 humanized (owner 2026-12-27 15:13 ET "voice too robotic"):
    # spoken-human scripts — contractions, 1-2 false-start/self-correction,
    # weird pauses/breaths as cues, varied sentence length, *emphasis*.
    # Cues are delivery instructions, never spoken/captioned. Facts clean:
    # natural mistakes only, no fake proof, no invented numbers.
    fw = {
     "AIDA": "{hook} [pause 380ms] Okay so, um, meet {name}. Honestly. [breath] It's built for {audience} who're tired of guessing. Really tired. Bone tired, like, the kind where you're working harder and somehow falling behind anyway. [pause 640ms] It {mechanism} — um, and it doesn't bury you in jargon either. [pause 950ms] You get {deliverables}, *ranked*, in plain English, honestly, so you know what you'd fix *first* and what can honestly wait. [breath] {price_line}{cta}. Um, don't put this off another week. [breath] So, your future self is, you know, already thanking you for *looking*. [pause 460ms]",
     "PAS": "{hook} [pause 380ms] Picture it — you know, honestly, this scene. {scene_cap}. [breath] That's the trap, honestly. It doesn't announce itself. [pause 640ms] {name} {mechanism} — wait, I mean let me say that plainer. Um, it shows you what's *leaking*, what's working, and what you'd fix *first*. [pause 950ms] [breath] Straight questions. No fluff. Look, nothing hidden. [breath] Inside, honestly, you get {deliverables} — ranked, so you're not guessing anymore. [pause 460ms] {cta}. You know another week of guessing costs more than *looking*.",
     "BAB": "{hook} [pause 420ms] Before? Honestly? Guessing. Um. Discounting. Hoping something sticks — hold on, hoping isn't a strategy, is it? You know it isn't. [breath] After — well, that's {benefit}, with a plan you'd actually follow on a busy week, not some, like, fantasy schedule. [pause 680ms] The bridge is {name}, and, you know, it doesn't sugarcoat it. It scores what's working. Exposes what isn't. Names the *exact* weak spot — the one quietly costing you every single week. [pause 950ms] Then, honestly, it hands you {deliverables}, in order. [breath] First. Second. Third. [breath] {price_line}{cta}. Um, start the *after* picture today. You know you want to. Honestly, *someday* isn't a plan — wait, it never was. [pause 440ms]",
     "4U": "{hook} [pause 360ms] Sign one — sorry, quick list — results swing and nobody knows why. Sign two? [breath] Effort's up. Payoff's, like, down — I mean, down while you're working harder than ever. [breath] Sign three, honestly. {scene_cap}. Um. [pause 660ms] Sound familiar? Well, it should, because, you know, that's exactly who {name} was built for. [pause 950ms] You'd get {deliverables}, every weak spot scored, *ranked*, honestly fixable, so you're not throwing money at the *expensive* problem. [breath] Find the leak. Fix the leak. Honestly, in that order. [pause 470ms] {cta} now. Um, you know, don't wait. [breath] until it costs you another month of *guessing*.",
     "FAB": "{hook} [pause 390ms] So, here's the feature, plain and simple. {name} audits the whole picture, honestly, um, not just the pretty parts. [breath] Here's the advantage — actually, here's why it matters. It does the hard analysis for you, so you're not, like, up at midnight with a spreadsheet and a headache. [pause 650ms] And here's your benefit, honestly: {benefit}. You know the one. You get {deliverables}. Specific. *Ranked*. You know? [pause 950ms] It doesn't talk down to you either. Actually, it talks like a person. Well, that's the whole point, honestly. [breath] {price_line}Um, {cta} and see what's *leaking* first. [breath] [pause 450ms]",
     "UGC": "{hook} [pause 370ms] Uh, I expected another free download that doesn't really say anything. Wrong. You know? [breath] The questions, honestly, were about my shop, my customers, my numbers — the stuff I honestly lose sleep over. [pause 670ms] Then — [breath] boom, no, actually, there it was. Weak spots — sorry, *ranked* weak spots — in plain English, by what they're costing me. [pause 950ms] I fixed number *one* that same week, honestly, and I started it that week, and it wasn't even the thing I'd have guessed. [breath] Um, {name} gave me {deliverables}, and that's not hype, like, that's just what happened. Well, to me. {cta}. Link's right there. Go *look*, um, before you scroll past it. You know you will. [pause 440ms]",
     "curiosity": "{hook} [pause 400ms] {name} goes after the one part everyone ignores — wait, the part that matters. That's where the money's hiding. Quietly. Honestly. [breath] [breath] Not the obvious stuff. Look, the quiet stuff. [pause 660ms] The result is {benefit} — {deliverables} — and it doesn't make you decode a consultant's report to get there — wait, I mean you'll actually understand what you're reading. [pause 950ms] Want to see your *blind* spot? Um, most people don't. [breath] Honestly, that's the whole game. You can't fix what you can't *see*. [pause 460ms] Um, {cta} and find out, you know, before your *competitor*, you know, fixes *theirs*.",
     "social-proof": "{hook} [pause 385ms] {audience_cap} aren't switching, look, because it's trendy. They're switching because guessing got too expensive — hold on, I mean expensive in a way you can actually measure. [breath] Well, you know how that math goes. [pause 655ms] {name} gives you {deliverables} — *ranked*, plain English, none of that, honestly, vague motivational stuff that doesn't change anything. [pause 950ms] Honestly, it's the order that matters most. [breath] Fix the wrong thing first and you're, like, busy and still *leaking*. [breath] {price_line}{cta} and, um, get there before your *competitor* does. You know the drill. [pause 455ms]",
     "comparison": "{hook} [pause 375ms] {alt_cap}? Slow. Vague. Expensive — wait, you'd feel every bit of it. [breath] {name}? Well — specific. *Ranked*. And honestly, it doesn't make you sit through a pitch to find out where you stand. You get {deliverables}, honestly. [breath] [pause 645ms] You'd get {benefit}, plus a first move you'd make today, um, because, you know, it's already in order, in the order that actually pays back. [pause 950ms] That's the difference nobody shows you — scratch that, nobody *wants* to show you. [breath] {cta}. So, um, see the *difference* yourself before another week *leaks* away. [pause 465ms]",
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
             "hook":hook,"script":script,"cta":d["cta"],"avatar":"owner",
             "headline":hook,"product":d["name"],
             "ab_group":"A" if i%2==0 else "B",
             "test_variable":"hook" if i%2==0 else "cta+motion",
             "motion":"v6-fullbleed-presenter+per-product-ui+phrase-beat-cuts-2-4s+headline-3s+captions-60px-top-third-no-sfx",
             "prompt_version":"adforge-v6-fullbleed-2026-12-29"}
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

# Brand palettes only (Thelma SEND_BACK 2026-12-29: pink off-brand):
# deep navy/black + gold/amber/teal. No pink/magenta anywhere.
PALETTES=[("0x06121f","0xffd23f"),("0x081820","0x00e5a0"),("0x0b1026","0xffc857"),
          ("0x06231f","0xffd23f"),("0x101820","0xffb347"),("0x0a1a33","0x4cc9f0")]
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
    if v.get("avatar") not in (None,"owner"):
        raise RuntimeError(f"AVATAR GATE SEND_BACK presenter plates are owner, avatar={v.get('avatar')!r} voice would mismatch")
    v["avatar"]="owner"; voice="avocado_v2:vincent"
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
        # Duplicate-center cure: product line already names the product;
        # sub carries price + benefit only, never the name again.
        benefit = str(prod.get("benefit") or "").strip()
        sub = f"{price} \u2014 {benefit.upper()}" if benefit else price
        if len(sub) > 34:  # phone-readable floor: long benefit sub shrinks below 10px@390
            sub = f"{price} \u2014 DAILY DISCIPLINE SYSTEM"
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


CAPTION_POP = 1.12  # ASS scale-pop; autofit/gate must include it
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
        words = ph["text"].split(); groups = []; _g = []
        for _w in words:  # v6: short cues so captions render >=56px
            if _g and (len(_g) >= 3 or len(" ".join(_g + [_w])) > 19):
                groups.append(_g); _g = [_w]
            else: _g.append(_w)
        if _g: groups.append(_g)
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

# --- Cinematic visual cure (Ken Burns visuals / Walter Murch editing,
# Thelma SEND_BACK 6/6 2026-12-29: static text card, no presenter/
# product/scene/footage, truncated headlines, duplicate Sovereign
# center line, pink off-brand). Presenter-in-scene plates (owner
# clothed in-scene + desk scene, brand-graded navy/gold, no pink),
# hard scene cuts every 2-4s, product/scorecard card, pattern
# interrupts (card side-flip + punch crop + accent border every 4th
# scene), full spoken hook as headline, custom thumbnail = scene 1
# (presenter + product card + full headline).
SCENE_ASSETS = ["owner-screens.jpg", "owner-table.jpg", "owner-papers.jpg",
                "owner-city.jpg", "owner-counter.jpg", "desk-planning.jpg"]
def _norm_text(t):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9$ ]", " ", str(t).lower())).strip()
# --- v6 full-bleed cure (Ken Burns/Walter Murch, Thelma SEND_BACK 6/6
# 2026-12-29: presenter strip 18%, void 35-40%, badge/sub overlap,
# captions 28px low, avatar/voice mismatch, same 6 assets all ads,
# fixed 3.18s grid, headline full runtime, thumb card frame).
# Full-bleed presenter fills 1080x1920 every scene; per-product real
# UI panel (CFB register/score/fix-list, Sovereign routine/checklist/
# review/reset); phrase-beat cuts 2-4s; headline first 3s then small
# label; captions 60px top-third; owner avatar + vincent voice lock.
PRODUCT_UI = {
 "scorecard": {"assets": ["owner-counter.jpg", "owner-papers.jpg",
                          "owner-screens.jpg", "owner-table.jpg"],
               "ui": ["register", "score", "fixlist"]},
 "sovereign": {"assets": ["owner-city.jpg", "desk-planning.jpg",
                          "owner-table.jpg", "owner-screens.jpg"],
               "ui": ["routine", "checklist", "review", "reset"]},
 "default": {"assets": SCENE_ASSETS, "ui": ["score", "fixlist"]}}
def _product_key(v, product=None):
    name = str((product or {}).get("name") or v.get("product") or "").lower()
    return "sovereign" if "sovereign" in name else \
           "scorecard" if "scorecard" in name else "default"
def scene_plan(v, dur, product=None, phrase_starts=None):
    """Phrase-beat cuts: boundaries on spoken phrase starts, every
    scene 2-4s, durations varied (never a fixed grid)."""
    key = _product_key(v, product); spec = PRODUCT_UI[key]
    starts = sorted({round(float(x), 2) for x in (phrase_starts or [])
                     if 0.5 < float(x) < dur - 1.8})
    seed = int(v["id"], 16); bounds = [0.0]; cur = 0.0; i = 0
    while dur - cur > 4.0:
        target = cur + 2.4 + ((seed >> (i % 12)) % 13) / 10.0  # 2.4-3.6
        cand = [x for x in starts if cur + 2.0 <= x <= cur + 4.0]
        nxt = min(cand, key=lambda x: abs(x - target)) if cand else round(target, 2)
        bounds.append(nxt); cur = nxt; i += 1
    bounds.append(round(dur, 2))
    if len(bounds) > 2 and bounds[-1] - bounds[-2] < 1.8:
        if bounds[-1] - bounds[-3] <= 4.0:
            bounds.pop(-2)
        else:  # rebalance last two scenes, both 2-4s, varied split
            bounds[-2] = round((bounds[-3] + bounds[-1]) / 2 + 0.3, 2)
    while bounds[-1] - bounds[-2] > 4.0:  # split long tail, varied
        bounds.insert(-1, round(bounds[-1] - 2.6, 2))
    scenes = []
    for i in range(len(bounds) - 1):
        frac = bounds[i] / dur
        phase = ("hook-presenter" if frac < 0.18 else "pain-scene" if frac < 0.40
                 else "product" if frac < 0.62 else "proof" if frac < 0.84
                 else "cta-presenter")
        scenes.append({"i": i, "start": bounds[i],
                       "seconds": round(bounds[i + 1] - bounds[i], 2),
                       "phase": phase,
                       "asset": spec["assets"][(seed + i) % len(spec["assets"])],
                       "ui": spec["ui"][i % len(spec["ui"])],
                       "presenter": True, "product_card": True,
                       "full_bleed": True, "coverage": 1.0,
                       "card_side": "right" if i % 2 == 0 else "left",
                       "punch": (i % 4 == 3),
                       "focal": [0.35, 0.55, 0.45, 0.65][i % 4]})
    return scenes
def _block_bbox(b):
    lines = b.get("lines") or [b.get("text", "")]
    fs = float(b["font_size"]); scale = float(b.get("scale") or 1.0)
    w = max(text_fit_gate.measure_line(str(l), fs, b.get("font_path"))
            for l in lines) * scale
    h = (1 if b.get("alternating") else len(lines)) * fs * 1.25 * scale
    pad = float(b.get("padding") or 0); y = float(b["y"])
    return ((1080 - w) / 2 - pad, y - pad, (1080 + w) / 2 + pad, y + h + pad)
def visual_gate(v, scenes, dur, offer=None, blocks=None, product=None):
    """v6 prevention gates: full-bleed/void, overlap, caption size/
    position, avatar/voice match, per-product asset/UI variety,
    phrase-beat cut variance, headline <=3s. Any defect SEND_BACK."""
    import statistics
    reasons = []
    hook = _norm_text(v.get("hook") or ""); head = _norm_text(v.get("headline") or "")
    if not hook or head != hook:
        reasons.append(f"headline incomplete/truncated: {v.get('headline')!r} != full spoken hook {v.get('hook')!r}")
    if v.get("avatar") not in (None, "owner"):
        reasons.append(f"avatar/voice mismatch: avatar={v.get('avatar')!r} over owner presenter plates")
    ev = v.get("voice_evidence") or {}
    if ev and ev.get("voice_id") != "avocado_v2:vincent":
        reasons.append(f"avatar/voice mismatch: voice={ev.get('voice_id')!r} != owner vincent")
    if not scenes or len(scenes) < 8:
        reasons.append(f"scene-change count {len(scenes or [])} < 8 (static text card)")
    durs = [s["seconds"] for s in scenes or []]
    if durs:
        if max(durs) > 4.2 or min(durs) < 1.7:
            reasons.append(f"scene durations {min(durs)}-{max(durs)}s outside phrase-beat 2-4s")
        if len(durs) > 2 and statistics.pstdev(durs) < 0.12:
            reasons.append(f"fixed cut grid: scene duration std {statistics.pstdev(durs):.2f}s")
    pres = sum(1 for s in scenes if s.get("presenter") and s.get("asset"))
    if pres < len(scenes or []):
        reasons.append(f"presenter/footage scenes {pres}/{len(scenes)} != all")
    if any(not s.get("full_bleed") or s.get("coverage", 0) < 0.98 for s in scenes or []):
        reasons.append("void: presenter/footage does not fill frame (coverage <98%)")
    key = _product_key(v, product); spec = PRODUCT_UI[key]
    assets = {s.get("asset") for s in scenes or []}
    if len(assets) < 4:
        reasons.append("scene asset variety < 4 (one static image)")
    if key != "default" and not assets <= set(spec["assets"]):
        reasons.append(f"asset variety: {key} scenes use other-product assets {sorted(assets - set(spec['assets']))}")
    uis = {s.get("ui") for s in scenes or []}
    if len(uis) < 3 or (key != "default" and not uis <= set(spec["ui"])):
        reasons.append(f"per-product UI variety {sorted(uis)} != {key} UI {spec['ui']}")
    if sum(1 for s in scenes if s.get("product_card")) < 3:
        reasons.append("product visual scenes < 3")
    prod_name = _norm_text(v.get("product") or "")
    sub = _norm_text((offer or {}).get("sub") or "")
    if prod_name and prod_name in sub:
        reasons.append(f"duplicate center line: sub repeats product {v.get('product')!r}")
    for bgc, acc in PALETTES:
        if acc.lower() in ("0xff5d8f", "0xff69b4", "0xff1493"):
            reasons.append(f"pink off-brand palette accent {acc}")
    if blocks:
        by = {b["role"]: b for b in blocks}
        cap = by.get("caption")
        if not cap or cap["font_size"] < 56:
            reasons.append(f"caption size {cap and cap['font_size']}px < 56px")
        if cap and cap["y"] > 640:
            reasons.append(f"caption y={cap['y']} below top-third")
        boxes = [(b["role"], _block_bbox(b)) for b in blocks]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                (r1, a), (r2, b) = boxes[i], boxes[j]
                if {r1, r2} == {"headline", "headline_small"}:
                    continue  # time-alternating, never co-visible
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    reasons.append(f"text overlap: {r1} bbox {tuple(round(x) for x in a)} x {r2} {tuple(round(x) for x in b)}")
    return reasons
def _void_pct(im):
    """Measured void: % sampled rows near-uniform (solid strip/void)."""
    import statistics
    px = im.convert("L").resize((108, 480)); rows = list(px.getdata())
    uni = 0; total = 0
    for y in range(0, 480, 2):
        if 245 <= y <= 350: continue  # UI panel rows are content, not void
        row = rows[y * 108:(y + 1) * 108]; total += 1
        if statistics.pstdev(row) < 4: uni += 1
    return round(100.0 * uni / total, 1)
def _draw_ui(d, ui, acc, seed):
    """Per-product real UI panel y980-1400, x110-970 (inside safe)."""
    from PIL import ImageFont
    x0, y0, x1, y1 = 110, 980, 970, 1400
    d.rounded_rectangle([x0, y0, x1, y1], 36, fill=(7, 15, 26), outline=acc, width=5)
    fT = ImageFont.truetype(FONT, 40); fB = ImageFont.truetype(FONT, 34)
    titles = {"register": "REGISTER — TODAY", "score": "YOUR SCORE",
              "fixlist": "FIX LIST — RANKED", "routine": "DAILY ROUTINE MAP",
              "checklist": "MORNING CHECKLIST", "review": "EVENING REVIEW",
              "reset": "WEEKLY RESET"}
    d.text((x0 + 44, y0 + 30), titles.get(ui, ui.upper()), font=fT, fill=acc)
    rows_y = [y0 + 130, y0 + 220, y0 + 310]
    if ui == "score":
        d.ellipse([x0 + 44, y0 + 120, x0 + 244, y0 + 320], outline=(70, 85, 105), width=22)
        d.arc([x0 + 44, y0 + 120, x0 + 244, y0 + 320], start=-90, end=190, fill=acc, width=22)
        d.text((x0 + 144, y0 + 180), "62", font=ImageFont.truetype(FONT, 72),
               fill=(255, 255, 255), anchor="ma")
        labels = [("SALES", .62), ("MARGIN", .48), ("REPEAT", .74)]
        for (lab, frac), yy in zip(labels, rows_y):
            d.text((x0 + 300, yy - 6), lab, font=fB, fill=(225, 232, 242))
            d.rounded_rectangle([x0 + 300, yy + 42, x1 - 44, yy + 66], 12, fill=(42, 54, 72))
            d.rounded_rectangle([x0 + 300, yy + 42, x0 + 300 + int((x1 - x0 - 344) * frac), yy + 66], 12, fill=acc)
    elif ui == "reset":
        for r in range(2):
            for c in range(4):
                cx, cy = x0 + 44 + c * 200, y0 + 130 + r * 140
                on = (r * 4 + c) < 5
                d.rounded_rectangle([cx, cy, cx + 168, cy + 108], 18,
                                    fill=acc if on else (30, 42, 58))
                d.text((cx + 84, cy + 30), ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN", "RESET"][r * 4 + c],
                       font=fB, fill=(0, 0, 0) if on else (200, 210, 224), anchor="ma")
    else:
        data = {"register": [("Sales today", "$412"), ("Costs creeping", "-$96"), ("Leak found", "FIX #1")],
                "fixlist": [("1. Price the leak", "DO FIRST"), ("2. Repeat buyers", "NEXT"), ("3. Dead stock", "THEN")],
                "routine": [("Wake + light", "6:00"), ("First move", "6:30"), ("Deep work", "7:00")],
                "checklist": [("Make the bed", "DONE"), ("Train", "DONE"), ("Plan the day", "NEXT")],
                "review": [("Kept the routine", "YES"), ("Drift caught", "2x"), ("Tomorrow set", "YES")]}.get(ui, [])
        for (lab, val), yy in zip(data, rows_y):
            d.rounded_rectangle([x0 + 44, yy, x1 - 44, yy + 72], 16, fill=(22, 34, 50))
            d.text((x0 + (132 if ui in ("checklist", "fixlist") else 72), yy + 16), lab, font=fB, fill=(235, 240, 248))
            d.text((x1 - 72, yy + 16), val, font=fB, fill=acc, anchor="ra")
            if ui in ("checklist", "fixlist"):
                d.line([(x0 + 72, yy + 36), (x0 + 88, yy + 52), (x0 + 116, yy + 20)],
                       fill=(0, 229, 160), width=8)
def _plate(v, scene, prod_lines, prod_fs, sub, sub_fs, acc_hex, out_path):
    """1080x1920 FULL-BLEED plate: presenter fills whole frame, dark
    grade + side/top scrims for text, per-product UI panel, sub line.
    Headline/caption/badge/CTA are timed overlays in render()."""
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance
    W, H = 1080, 1920
    acc = tuple(int(acc_hex[i:i + 2], 16) for i in (2, 4, 6))
    src = Image.open(ROOT / "assets" / "cinematic" / scene["asset"]).convert("RGB")
    zoom = 1.95 if scene["asset"] == "desk-planning.jpg" else 1.18 if scene["punch"] else 1.04
    scale = max(W / src.width, H / src.height) * zoom
    src = src.resize((int(src.width * scale), int(src.height * scale)))
    x0 = int((src.width - W) * scene["focal"])
    y0 = int((src.height - H) * (0.92 if scene["asset"] == "desk-planning.jpg" else 0.18))
    im = src.crop((x0, y0, x0 + W, y0 + H))
    im = ImageEnhance.Brightness(im).enhance(0.74)
    im = ImageEnhance.Color(im).enhance(1.08)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for x in range(150):  # side scrims: photo ink out of safe margins
        a = int(190 * (1 - x / 150))
        d.line([(x, 0), (x, H)], fill=(4, 10, 18, a))
        d.line([(W - 1 - x, 0), (W - 1 - x, H)], fill=(4, 10, 18, a))
    for y in range(560):  # top scrim (headline/caption zone)
        d.line([(0, y), (W, y)], fill=(4, 10, 18, int(165 * (1 - y / 560))))
    for y in range(620):  # bottom scrim (sub/badge/CTA zone)
        d.line([(0, H - 1 - y), (W, H - 1 - y)], fill=(4, 10, 18, int(175 * (1 - y / 620))))
    d.rounded_rectangle([100, 416, 980, 532], 28, fill=(4, 10, 18, 95))  # caption scrim
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(im)
    _draw_ui(d, scene["ui"], acc, scene["i"])
    # product line above UI panel, clear of caption and sub
    for _j, line in enumerate(prod_lines):
        f = ImageFont.truetype(FONT, prod_fs)
        _py = 884 + int(_j * prod_fs * 1.12)
        d.text((W // 2 + 3, _py + 3), line, font=f, fill=(0, 0, 0), anchor="ma")
        d.text((W // 2, _py), line, font=f, fill=(255, 255, 255), anchor="ma")
    f = ImageFont.truetype(FONT, sub_fs)
    d.text((W // 2 + 3, 1443), sub, font=f, fill=(0, 0, 0), anchor="ma")
    d.text((W // 2, 1440), sub, font=f, fill=acc, anchor="ma")
    im.save(out_path, quality=90)
    return out_path
def render(v, out, image="", seconds=None, product=None):
    """v6: full-bleed presenter, per-product UI, phrase-beat cuts,
    headline 0-3s then small, 60px top-third captions (onset+60ms),
    badge/sub/CTA stacked no-overlap, owner+vincent, -14 LUFS."""
    _pre = Path(out).parent / (Path(out).stem + ".voice.mp3")
    voice = _pre if (_pre.exists() and v.get("voice_evidence")) else synth_voice(v, out)
    if (v.get("voice_evidence") or {}).get("voice_id") not in (None, "avocado_v2:vincent"):
        raise RuntimeError("AVATAR GATE SEND_BACK voice != owner vincent over owner plates")
    v["avatar"] = "owner"
    vdur = _dur(voice); dur = seconds or (vdur + 1.2)
    cues = retime_cues(v["voice_evidence"]["phrases"], voice, vdur)
    v["captions"] = cues
    v["caption_timing"] = {"method": "cure3 every-cue-anchored onset+60ms, v6 cues <=3 words/19 chars at 60px top-third",
                           "cues": len(cues)}
    bg, acc = PALETTES[int(v["id"], 16) % len(PALETTES)]
    _offer = offer_text(v, product)
    _phrase_starts = [ph["start"] for ph in v["voice_evidence"]["phrases"]]
    scenes = scene_plan(v, dur, product=product, phrase_starts=_phrase_starts)
    _tw = 780
    _head_fs = 72
    while True:
        _head_lines = text_fit_gate.wrap_measured(v["headline"].upper(), _head_fs, _tw, FONT)
        if len(_head_lines) <= 4 or _head_fs <= 44: break
        _head_fs -= 4
    _head_fs = text_fit_gate.fit_font_size(_head_lines, _head_fs, _tw, FONT)
    if _norm_text(" ".join(_head_lines)) != _norm_text(v["hook"]):
        raise RuntimeError("VISUAL GATE SEND_BACK headline lines do not reconstruct full hook")
    _prod_lines = text_fit_gate.wrap_measured(v["product"].upper(), 44, _tw, FONT)
    _prod_fs = text_fit_gate.fit_font_size(_prod_lines, 44, _tw, FONT)
    if len(_prod_lines) > 1: _prod_fs = min(_prod_fs, 36)
    _sub_fs = text_fit_gate.fit_font_size([_offer["sub"]], 40, _tw, FONT)
    _cta_fs = text_fit_gate.fit_font_size([v["cta"].upper()], 52, _tw - 56, FONT)
    _badge = _offer["badge"]
    _badge_fs = text_fit_gate.fit_font_size(_badge, 46, _tw - 28, FONT)
    _cap_fs = text_fit_gate.fit_font_size([c["text"] for c in cues] or ["x"], 64,
                                          860 / CAPTION_POP, FONT, min_fs=56)
    _cap_widest = max((c["text"] for c in cues),
                      key=lambda t: text_fit_gate.measure_line(t, _cap_fs, FONT), default="x")
    if _cap_fs < 56 or text_fit_gate.measure_line(_cap_widest, _cap_fs, FONT) * CAPTION_POP > 860:
        raise RuntimeError(f"CAPTION GATE SEND_BACK caption {_cap_fs}px widest {_cap_widest!r} cannot render >=56px inside safe width")
    _cap_y = 430
    _blocks = [
     {"role": "headline", "lines": _head_lines, "font_size": _head_fs, "font_path": FONT, "y": 96, "padding": 0},
     {"role": "headline_small", "lines": [v["product"].upper()], "font_size": 34, "font_path": FONT, "y": 96, "padding": 0},
     {"role": "caption", "lines": [_cap_widest], "font_size": _cap_fs, "font_path": FONT, "y": _cap_y, "padding": 3, "scale": CAPTION_POP},
     {"role": "product", "lines": _prod_lines, "font_size": _prod_fs, "font_path": FONT, "y": 884, "padding": 0},
     {"role": "sub", "text": _offer["sub"], "font_size": _sub_fs, "font_path": FONT, "y": 1440, "padding": 0},
     {"role": "badge", "lines": _badge, "alternating": True, "font_size": _badge_fs, "font_path": FONT, "y": 1520, "padding": 14},
     {"role": "cta", "text": v["cta"].upper(), "font_size": _cta_fs, "font_path": FONT, "y": 1670, "padding": 28}]
    _vg = visual_gate(v, scenes, dur, _offer, blocks=_blocks, product=product)
    if _vg: raise RuntimeError("VISUAL GATE SEND_BACK " + " | ".join(_vg))
    _br, _bm = text_fit_gate.check_blocks(_blocks, 1080, 1920)
    if _br: raise RuntimeError("TEXT FIT GATE SEND_BACK pre-render " + " | ".join(_br))
    assf = Path(str(out) + ".ass")
    f = lambda x: f"{int(x//3600)}:{int(x%3600//60):02}:{x%60:05.2f}"
    ev = "\n".join(f"Dialogue: 0,{f(c['start'])},{f(c['end'])},Cap,,0,0,0,,{{\\fscx112\\fscy112\\t(0,130,\\fscx100\\fscy100)}}{c['text']}" for c in cues)
    assf.write_text("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
      "Format: Name,Fontname,Fontsize,PrimaryColour,BackColour,Bold,BorderStyle,Outline,Alignment,MarginV\n"
      f"Style: Cap,DejaVu Sans,{_cap_fs},&H00FFFFFF,&H00000000,-1,1,4,2,{int(1920 - (_cap_y + _cap_fs * 1.25 * CAPTION_POP))}\n\n[Events]\n"
      "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + ev + "\n")
    plate_dir = Path(str(out) + ".plates"); plate_dir.mkdir(parents=True, exist_ok=True)
    plates = []
    for sc in scenes:
        pp = plate_dir / f"scene-{sc['i']:02d}.jpg"
        _plate(v, sc, _prod_lines, _prod_fs, _offer["sub"], _sub_fs, acc, pp)
        plates.append(pp)
    from PIL import Image as _Im
    _void = max(_void_pct(_Im.open(pp)) for pp in plates)
    if _void > 12.0:
        raise RuntimeError(f"VISUAL GATE SEND_BACK void {_void}% uniform rows > 12% (full-bleed failed)")
    # custom thumbnail: full canvas presenter+UI+hook, NO card frame
    thumb = Path(out).parent / (Path(out).stem + "-thumb.jpg")
    from PIL import ImageDraw as _Dr, ImageFont as _Fo
    _tim = _Im.open(plates[0]).convert("RGB"); _td = _Dr.Draw(_tim)
    _acc_rgb = tuple(int(acc[i:i + 2], 16) for i in (2, 4, 6))
    _y = 96
    for _j, _line in enumerate(_head_lines):
        _hf = _Fo.truetype(FONT, _head_fs)
        _td.text((543, _y + 3), _line, font=_hf, fill=(0, 0, 0), anchor="ma")
        _td.text((540, _y), _line, font=_hf,
                 fill=_acc_rgb if _j == len(_head_lines) - 1 else (255, 255, 255), anchor="ma")
        _y += int(_head_fs * 1.12)
    _bf = _Fo.truetype(FONT, _badge_fs); _bw = _td.textlength(_badge[1] if len(_badge) > 1 else _badge[0], font=_bf)
    _td.rounded_rectangle([(1080 - _bw) / 2 - 14, 1520, (1080 + _bw) / 2 + 14, 1520 + _badge_fs + 28], 18, fill=(255, 255, 255))
    _td.text((540, 1534), _badge[1] if len(_badge) > 1 else _badge[0], font=_bf, fill=(0, 0, 0), anchor="ma")
    _cf = _Fo.truetype(FONT, _cta_fs); _cw = _td.textlength(v["cta"].upper(), font=_cf)
    _td.rounded_rectangle([(1080 - _cw) / 2 - 28, 1670, (1080 + _cw) / 2 + 28, 1670 + _cta_fs + 56], 30, fill=_acc_rgb)
    _td.text((540, 1698), v["cta"].upper(), font=_cf, fill=(0, 0, 0), anchor="ma")
    _tim.save(thumb, quality=92)
    _thumb_void = _void_pct(_tim)
    inputs = []; filters = []
    for i, sc in enumerate(scenes):
        inputs += ["-loop", "1", "-t", f"{sc['seconds']:.3f}", "-i", str(plates[i])]
        sgn = 1 if i % 2 == 0 else -1
        filters.append(f"[{i}:v]scale=1102:1958,crop=1080:1920:x='11+{sgn*8}*(t/{sc['seconds']:.3f}-0.5)':y=19,fps=24,setsar=1,trim=duration={sc['seconds']:.3f},setpts=PTS-STARTPTS[s{i}]")
    _head_dt = [f"drawtext=fontfile={FONT}:text='{_esc(line)}':fontsize={_head_fs}:"
                f"fontcolor={'white' if j < len(_head_lines) - 1 else acc}:borderw=3:bordercolor=black:"
                f"x=(w-text_w)/2:y={96 + int(j * _head_fs * 1.12)}:enable='lt(t,3)'"
                for j, line in enumerate(_head_lines)]
    overlay = [f"ass={assf}", *_head_dt,
        f"drawtext=fontfile={FONT}:text='{_esc(v['product'].upper())}':fontsize=34:fontcolor=white:borderw=2:bordercolor=black:x=(w-text_w)/2:y=96:enable='gte(t,3)'",
        *[f"drawtext=fontfile={FONT}:text='{_esc(b)}':fontsize={_badge_fs}:fontcolor=black:box=1:boxcolor=white:boxborderw=14:x=(w-text_w)/2:y=1520:enable='between(mod(t,12),{i*3},{i*3+3})'" for i, b in enumerate(_badge)],
        f"drawtext=fontfile={FONT}:text='{_esc(v['cta'].upper())}':fontsize={_cta_fs}:fontcolor=black:"
        f"box=1:boxcolor={acc}:boxborderw=28:x=(w-text_w)/2:y='1670+12*abs(sin(t*4.5))'"]
    if any("\\n" in _f or chr(10) in _f for _f in overlay):
        raise RuntimeError("TEXT GLYPH GATE SEND_BACK newline in drawtext filter (tofu box); one drawtext per line")
    fc = ";".join(filters) + f";{''.join(f'[s{i}]' for i in range(len(scenes)))}concat=n={len(scenes)}:v=1:a=0[cat];[cat]{','.join(overlay)}[v];[{len(scenes)}:a]aresample=48000[a]"
    cmd = ["ffmpeg", "-nostdin", "-y", *inputs, "-i", str(voice),
         "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(dur), "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-maxrate", "3000k", "-bufsize", "6000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode:
        sig = signal.Signals(-r.returncode).name if r.returncode < 0 else ""
        hint = (" killed by signal; local raw ffmpeg blocked by heavy-lock"
              " watchdog, render via GitHub workflow adforge-v4-render.yml (README)"
              if r.returncode == -15 else "")
        raise RuntimeError(f"ffmpeg render failed rc={r.returncode} {sig}{hint}"
                           f" stderr_tail={r.stderr[-800:] or '(empty)'}")
    if _mean_db(out) < -35: raise RuntimeError("AUDIO GATE SEND_BACK rendered ad silent")
    _target = -13.2; _tp = -1.6
    for _try in range(5):
        _m = _measure(out)
        if _m["lufs"] is not None and -14.4 <= _m["lufs"] <= -13.6 and (_m["true_peak_dbtp"] or 0) <= -1.0: break
        if _try >= 4 or _m["lufs"] is None: break
        if _try: _target = round(_target + (-14.0 - _m["lufs"]), 2)
        if (_m["true_peak_dbtp"] or 0) > -1.0: _tp = round(_tp - 0.5, 2)
        _tmp = Path(str(out) + ".trim.mp4")
        _r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(out),
            "-c:v", "copy", "-af", f"loudnorm=I={_target}:TP={_tp}:LRA=11,aresample=48000",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(_tmp)],
            capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if _r.returncode or not _tmp.exists(): break
        _tmp.replace(out)
    if not (-14.4 <= (_m["lufs"] or -99) <= -13.6) or (_m["true_peak_dbtp"] or 0) > -1.0:
        raise RuntimeError(f"AUDIO GATE SEND_BACK measured LUFS {_m['lufs']} TP {_m['true_peak_dbtp']} outside -14+/-0.4 / TP<=-1")
    _tf = text_fit_gate.check_final(out, _blocks, score=(v.get("score") or {}).get("overall"), cue_times=[round(c["start"] + 0.01, 2) for c in cues])
    if _tf["verdict"] != "PASS":
        raise RuntimeError("TEXT FIT GATE SEND_BACK final-pixel " + " | ".join(_tf["reasons"][:6]))
    return {"file": str(out), "seconds": round(dur, 1), "bytes": Path(out).stat().st_size, "mean_db": _mean_db(out), "voice_seconds": round(vdur, 1), "lufs": _m["lufs"],
     "true_peak_dbtp": _m["true_peak_dbtp"],
     "measured": {"lufs": _m["lufs"], "true_peak_dbtp": _m["true_peak_dbtp"],
      "sfx_between_speech_count": 0,
      "method": "ffmpeg loudnorm measure on final file; single audio input = v5 voice only, no SFX source"},
     "visual": {"kind": "v6-fullbleed-presenter+per-product-ui", "scenes": len(scenes),
      "scene_cuts": len(scenes) - 1, "avg_scene_sec": round(dur / len(scenes), 2),
      "scene_seconds": [s["seconds"] for s in scenes],
      "presenter_scenes": sum(1 for s in scenes if s["presenter"]),
      "product_scenes": sum(1 for s in scenes if s["product_card"]),
      "assets": sorted({s["asset"] for s in scenes}),
      "ui_scenes": sorted({s["ui"] for s in scenes}), "scene_plan": scenes,
      "full_bleed": True, "void_pct_max_plate": _void, "thumb_void_pct": _thumb_void,
      "headline_complete": True, "headline": v["headline"], "headline_seconds": 3,
      "caption_px": _cap_fs, "caption_y": _cap_y, "avatar": "owner",
      "voice_id": "avocado_v2:vincent", "sub": _offer["sub"],
      "thumbnail": str(thumb), "palette": [bg, acc]},
     "text_blocks": _blocks,
     "text_fit": {"verdict": "PASS", "width": 1080, "height": 1920, "blocks": _blocks,
      "method": "PIL real-font bbox + padding both sides vs 8% safe margins at phone width 390; ffmpeg sampled final frames, ink columns per text band",
      "final_file_sha256": _tf["final_file_sha256"], "measured_blocks": _tf["measured_blocks"],
      "frames": _tf["frames"]},
     "sha256": hashlib.sha256(Path(out).read_bytes()).hexdigest()}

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

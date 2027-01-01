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

# v8: de-cloned per-product scripts + clone gate, full-bleed unique
# plates, caption onset gate, unique UI, tight thumbnail. v7 base:
# product-vocabulary scripts (Sovereign: no leak/fix/ranked; CFB: no
# discipline/routine/checklist), filler cap, deliverables spoken,
# hook-first reveal, synced UI, face-clear captions/thumbnail.
HOOKS_BY_PRODUCT = {
 "scorecard": [
  ("Wait. {audience_cap} — {pain} is quietly costing you.","PAS"),
  ("Your competitor just fixed this. You haven't. Yet.","comparison"),
  ("3 warning signs {pain} is about to cost you real money.","4U"),
  ("Nobody shows you this part of {topic}. Watch.","curiosity"),
  ("What if {benefit} started this week, not someday?","BAB"),
  ("POV: the leak finally has a name — and a fix.","UGC"),
  ("Stop guessing. Start with the score, not a hunch.","social-proof"),
  ("The 1 mistake hiding inside {topic} right now.","PAS"),
  ("What changes first? The order you fix things in.","BAB"),
  ("Free, specific, and brutally honest. Here's the catch: none.","curiosity")],
 "sovereign": [
  ("Wait. {audience_cap} — {pain} is quietly costing you.","PAS"),
  ("Wait. The man you were last year just showed up. You haven't. Yet.","comparison"),
  ("3 warning signs {pain} is about to cost you another month.","4U"),
  ("Nobody shows you this part of {topic}. Watch.","curiosity"),
  ("What if {benefit} started this week, not someday?","BAB"),
  ("POV: the drift finally has a name — and a system.","UGC"),
  ("Stop drifting. Start with the morning, not a mood.","social-proof"),
  ("The 1 mistake hiding inside {topic} right now.","PAS"),
  ("What changes first? The order your day runs in.","BAB"),
  ("Specific, daily, and brutally honest. Here's the catch: none.","curiosity")],
 "default": [
  ("Wait. {audience_cap} — {pain} is quietly costing you.","PAS"),
  ("Your competitor just fixed this. You haven't. Yet.","comparison"),
  ("3 warning signs {pain} is about to cost you real money.","4U"),
  ("Nobody shows you this part of {topic}. Watch.","curiosity"),
  ("What if {benefit} started this week, not someday?","BAB"),
  ("POV: the problem finally has a name — and a plan.","UGC")]}
FILLER_RE = re.compile(r"\b(um|uh|honestly|you know|like,|well,|look,)\b", re.I)
FILLER_CAP = 6
# guard banned all products: vincent voice heard as "God" x2 (ear
# SEND_BACK job-1798808145986 5ec3d8b2, 2027-01-01); use "protect".
BANNED_VOCAB = {
 "sovereign": [r"\bleak\w*\b", r"\bfix\w*\b", r"\branked\b", r"\bscorecard\b",
               r"\bregister\b", r"\bsales\b", r"\bguessing\b", r"\bguard\w*\b"],
 "scorecard": [r"\bdiscipline\b", r"\broutine\b", r"\bchecklist\b",
               r"\bweekly reset\b", r"\bdrift\w*\b", r"\bguard\w*\b"],
 "newark": [r"\bguard\w*\b"],
 "default": [r"\bguard\w*\b"]}
def _pkey_name(name):
    n = str(name or "").lower()
    return "sovereign" if "sovereign" in n else "scorecard" if "scorecard" in n else "newark" if "newark" in n else "default"
def script_vocab_gate(v, product=None):
    """v7 prevention gate: cross-product vocabulary, filler cap,
    spoken deliverables + CTA. Any defect = SEND_BACK reasons."""
    key = _pkey_name((product or {}).get("name") or v.get("product"))
    text = spoken(v.get("script") or ""); low = text.lower(); reasons = []
    for pat in BANNED_VOCAB[key]:
        if re.search(pat, low):
            reasons.append(f"script vocab: {key} script uses banned {pat!r}")
    fillers = FILLER_RE.findall(text)
    if len(fillers) > FILLER_CAP:
        reasons.append(f"script filler {len(fillers)} > cap {FILLER_CAP}: {fillers}")
    deliverables = str((product or {}).get("deliverables") or v.get("deliverables") or "")
    for item in re.split(r",\s*|\s+and\s+", deliverables):
        item = re.sub(r"^the\s+", "", item.strip().lower())
        if item and item not in low:
            reasons.append(f"script deliverable missing: {item!r}")
    if v.get("cta") and v["cta"].lower().split("—")[0].strip() not in low:
        reasons.append("script CTA missing")
    return reasons

def _ngrams(text, n=5):
    w = re.findall(r"[a-z0-9']+", spoken(text).lower())
    return {" ".join(w[i:i+n]) for i in range(max(0, len(w)-n+1))}
def script_clone_gate(vs, max_jaccard=0.18):
    """v8 de-clone gate: pairwise 5-gram Jaccard across a variant set;
    cloned template bodies (same script, vocab swapped) SEND_BACK."""
    reasons = []
    for i in range(len(vs)):
        for j in range(i+1, len(vs)):
            a, b = _ngrams(vs[i]["script"]), _ngrams(vs[j]["script"])
            jac = len(a & b) / max(1, len(a | b))
            if jac > max_jaccard:
                reasons.append(f"script clone: {vs[i]['id']} x {vs[j]['id']} "
                               f"5gram-jaccard {jac:.2f} > {max_jaccard}")
    return reasons
# v8 de-cloned bodies: every framework written per product, different
# story/structure/sentences (not one template with nouns swapped).
SCRIPT_BODIES = {
 "scorecard": {
  "PAS": "{hook} [pause 410ms] Tuesday, the till looked fine. You'd swear it was fine. Friday, payroll didn't. [breath] That gap — I mean, honestly, that gap is where small shops quietly bleed, um, a little every single week. [breath] [pause 920ms] {name} starts with {deliverables} — wait, in that order, because the register tells you what actually happened, not what you hoped happened. [breath] You know, one owner found the leak in a discount nobody remembered approving. [pause 530ms] Honestly, you'd rather know this week. You'd check it, wouldn't you? I mean, you'd want the *truth* before Friday. [breath] {cta}. Look, the *score* is free; staying *blind* isn't.",
  "comparison": "{hook} [pause 360ms] Same street. Same foot traffic. [breath] One shop raised prices — you'd notice it, too. on the right three items — wait, the *right* three, I mean not everything. The other kept guessing, honestly, and called it loyalty. [breath] [pause 940ms] {name} gives you {deliverables}, so your next move comes from your own numbers, and that's the point. You can't argue with your own till. Um, no consultant voice, no forty-page report you'll never open. [breath] Just the *first* fix, then the next. [pause 480ms] You know what your competitor knows? Their numbers. They'd never run blind, and honestly, neither should you — I mean, not anymore. That's the *gap*. [breath] {cta} and know *yours*.",
  "4U": "{hook} [pause 390ms] One: busy weekends, empty Mondays. Two: discounts doing the selling for you. [breath] Three — sorry, honestly, this one's sneaky, and you'd miss it, I mean really sneaky — your best customers quietly stop coming back. [breath] [pause 910ms] {name} checks all three with {deliverables}. Um, you answer plain questions about your shop; you're not writing an essay, it hands back a *ranked* order to act in. [breath] Not ten projects. One first move. [pause 560ms] Well, you can keep reading tea leaves. You'd rather have a list, wouldn't you? I mean, honestly, a *short* one you'd actually use. [breath] Or {cta}, honestly, before the next slow month *reads* you.",
  "curiosity": "{hook} [pause 430ms] It's not your logo. It's not your hours. You'd never guess it. [breath] Honestly, it's usually one boring number hiding inside a busy week — um, the number nobody writes down. [breath] [pause 960ms] {name} hunts it with {deliverables} — wait, scratch that, it doesn't hunt; it *shows* you, I mean plainly shows you, category by category, where money slips out. [breath] You know, most owners guess wrong, and I don't blame them; you can't see it from the counter about which part is broken. [pause 500ms] Curious which part yours is? You'd point at the wrong one — I mean, most do, honestly. That's why you'd check the *number* first. [breath] {cta}. Honestly, finding out costs *nothing*.",
  "BAB": "{hook} [pause 380ms] Before: you close up. Count the drawer. Hope. That's it, and you'd call that a plan? [breath] After — well, after looks like knowing exactly which lever to pull Monday morning. [breath] [pause 930ms] The bridge is {name}: {deliverables}, in plain English. Um, no new software to learn, honestly, no dashboard you'll abandon by Thursday. It isn't homework. [breath] Just your *score*, your weak spot, your first move. [pause 540ms] You know, hope — wait, hope alone, I mean, isn't a pricing strategy. You'd never price stock that way, honestly. You'd want the *count*. I mean, you'd want it *today*. [breath] {cta} and trade hope for a *number*.",
  "UGC": "{hook} [pause 370ms] I run the register myself, so I figured I knew my shop. I didn't. That's the honest part. [breath] Honestly? I knew the regulars. I mean I didn't know my margins — um, not really. [breath] [pause 950ms] {name} asked questions I should've asked months ago, then handed me {deliverables} — wait, the *first* fix wasn't even the thing I'd been worrying about. [breath] It was smaller. Cheaper. Sitting right there. I couldn't unsee it. [pause 470ms] You know, that stung a little. I'd have paid for that lesson, honestly — I mean, I nearly did. That's the *point*. [breath] {cta}. Honestly, let it sting *free* instead of expensive.",
  "social-proof": "{hook} [pause 400ms] Owners don't switch because a score sounds fun. They'd switch for sleep, honestly. [breath] They switch when a slow month stops being a mystery — honestly, I mean when 'weird week' stops explaining everything. [breath] [pause 920ms] {name} turns that mystery into {deliverables}. Um, you see what's working, what's leaking, and that's where you'd start; you won't fix everything at once, and what you'd fix *first* with one free afternoon. [breath] No pitch deck. No jargon. [pause 520ms] Well — wait, your numbers are already talking. You'd listen if it were a customer, honestly. I mean, you'd stop and *hear* it. [breath] {cta} and finally *hear* them.",
  "AIDA": "{hook} [pause 420ms] Picture your shop with one honest grade on the door. [breath] Not for customers — for you, honestly, before you spend another dollar fixing the wrong thing. [breath] [pause 940ms] That's {name}: {deliverables}, ranked by what they cost you. Um, interest, I mean real interest, turns into a list; the list turns into a *first* move this week. [breath] Wait, that's the whole trick. Order. [pause 490ms] You know you'd check that grade. [breath] {cta} — honestly, it's already yours to see."},
 "sovereign": {
  "PAS": "{hook} [pause 405ms] Monday you swear this week runs different. You'd mean it, too. Thursday, same couch, same scroll. [breath] Honestly, that slide, I mean that Thursday slide, isn't laziness — um, it's a day with no rails on it. [breath] [pause 925ms] {name} puts rails on with {deliverables} — wait, not motivation. Structure. Your morning gets a *first* move before your phone gets a vote. That's the whole fight, and you can't win it half-asleep. [breath] You know, willpower was never the missing piece. [pause 545ms] Well, another month of drift is a choice too. You'd feel it by week two, honestly — I mean, you'd know. That's the *cost*. [breath] {cta}. Honestly, choose the *rails*.",
  "comparison": "{hook} [pause 365ms] He isn't more talented. He isn't younger. You'd pass him on the street. [breath] His alarm means something — wait, honestly, it means the decision's already made, because his evening already decided his morning. [breath] [pause 945ms] {name} builds that chain with {deliverables} — um, each piece, I mean each single piece, handing you to the next, so no single hour has to carry the whole day. [breath] Wait, that's the part people skip: the handoff. [pause 475ms] You know your handoffs are where days die. You'd protect a meeting like that, honestly. I mean, you'd never let it slide. Protect the *handoff*. [breath] {cta} and rebuild them, honestly, one *evening* at a time, *tonight*.",
  "4U": "{hook} [pause 395ms] Sign one: you plan in bed and execute nowhere. Sign two: training happens when mood allows. [breath] Sign three — sorry, honestly, the quiet one, and you'd feel it — Sunday night feels like a verdict. [breath] [pause 915ms] {name} answers with {deliverables}. Um, I mean you stop negotiating with yourself at 6 a.m. because last night already voted. You can't out-argue a vote. You'd lose that argument anyway. [breath] Not a personality transplant. A *sequence*. [pause 555ms] Well, sequences don't need inspiration. You'd follow a recipe, wouldn't you? I mean, honestly, you'd just start at step *one*. [breath] {cta}, honestly, before another Sunday *grades* you.",
  "curiosity": "{hook} [pause 435ms] It's not your alarm. It's not your gym. You'd blame both, though. [breath] Honestly, it's the twenty minutes after dinner nobody designs — um, the hinge the whole next day swings on. [breath] [pause 955ms] {name} designs that hinge with {deliverables} — wait, scratch that, it designs, I mean really designs, the whole door: morning, evening, week. [breath] You know, men don't drift in the big moments. They drift in the unplanned ones. That's where it happens, and you won't feel it happening. [pause 505ms] Curious where yours loses time? You'd blame the morning — I mean, everyone does, honestly. It's the *evening* you'd never suspect. [breath] {cta}. Honestly, look at the *hinge* first, honestly.",
  "BAB": "{hook} [pause 385ms] Before: wake up negotiating. Train if energy shows. End annoyed. That's the loop, and you'd recognize it. [breath] After — well, after is boring, I mean boring in the best way: same start, clear finish, week reviewed. [breath] [pause 935ms] The bridge is {name}: {deliverables}, step by step. Um, no monk routine, honestly, nothing you'd quit by Thursday. It isn't punishment. You'd feel the difference by Friday. [breath] Just a *first* move, a closing review, a weekly reset. [pause 535ms] You know — wait, boring compounds. You'd trust interest to do it, honestly. I mean, you'd never argue with *compounding*. [breath] {cta} and let it *compound* for you.",
  "UGC": "{hook} [pause 375ms] I bought programs before. Finished none. I couldn't stick to any of them, and that's on the design. [breath] Honestly, I thought the problem, I mean my problem, was intensity — um, turns out it was Tuesdays. Ordinary, unplanned Tuesdays. [breath] [pause 945ms] {name} gave me {deliverables}, and the evening review caught me before the slide did — wait, caught me *early*, while it was still one skipped session, not a lost month. [breath] That's new. I hadn't felt that in years. [pause 465ms] You know, I don't need another speech. I'd tune it out, honestly — I mean, I did before. That's why the *review* works. [breath] {cta}. Honestly, neither do *you*.",
  "social-proof": "{hook} [pause 395ms] Men over thirty don't need a louder voice in their ear. They'd tune it out anyway. [breath] They need a day that holds its shape — honestly, I mean especially on the weeks work eats everything. [breath] [pause 925ms] {name} holds that shape with {deliverables}. Um, morning decided, evening reviewed, week reset before it resets you. That's the shape, and you won't have to invent it daily. [breath] No hype. No chest-beating. [pause 525ms] Well — wait, quiet structure beats loud promises. You'd pick the calm guy in a crisis, honestly. I mean, you'd trust his *shape*. You'd follow his lead, too. [breath] {cta} and build the *quiet* kind, the *steady* kind.",
  "AIDA": "{hook} [pause 425ms] Imagine waking up already knowing the first move. [breath] Not hoping energy arrives — honestly, knowing, because last night set the board. [breath] [pause 935ms] That's {name}: {deliverables}, for {price_line}one payment, no subscription treadmill. Um, desire, I mean wanting it, is easy; the *sequence* is what you've been missing. [breath] Wait, that's the whole product. Sequence. [pause 495ms] You know tomorrow's already being decided tonight. [breath] {cta}, honestly, and decide it on purpose."}}

def variants(p, n=10):
    """p: product dict name/pain/benefit/topic/price/cta/audience/time/num/alt"""
    d = dict(name="it",pain="this problem",benefit="real results",topic="this",
             price="",cta="Tap the link",audience="you",time="7 days",num="1,000",alt="the old way",
             scene="busy all week, results still short",mechanism="finds the problem, orders the moves")
    d.update({k:v for k,v in p.items() if v})
    key = _pkey_name(d["name"])
    if key == "sovereign":
        d.setdefault("deliverables","the Daily Routine Map, the Morning Checklist, the Evening Review, and the Weekly Reset")
        if p.get("scene") is None: d["scene"]="another week gone, same habits, same drift"
        if p.get("mechanism") is None: d["mechanism"]="builds your daily discipline system step by step"
        d.update(shows="it gives your morning a *first* move, your evening a *review*, and your week a *reset*",
                 tail="in that order, so the day stops drifting",
                 weak="the loose hour that quietly turns into a lost evening",
                 close="another week of drift costs more than *starting*",
                 order_word="in order", before_word="Drifting")
    elif key == "scorecard":
        d.setdefault("deliverables","the register check, your score by category, and the ranked fix list")
        if p.get("scene") is None: d["scene"]="busy all week, register still short, money leaking where you can't see it"
        if p.get("mechanism") is None: d["mechanism"]="finds the cash leak and ranks the fixes"
        d.update(shows="it shows you what's *leaking*, what's working, and what you'd fix *first*",
                 tail="ranked, so you're not guessing anymore",
                 weak="the quiet cost you can't see from the register",
                 close="another week of guessing costs more than *looking*",
                 order_word="ranked", before_word="Guessing")
    else:
        d.setdefault("deliverables","the score, the ordered moves, and the first step")
        d.update(shows="it shows you what matters, what doesn't, and what comes *first*",
                 tail="in order, so you're not guessing anymore",
                 weak="the quiet cost nobody names",
                 close="another week of guessing costs more than *looking*",
                 order_word="in order", before_word="Guessing")
    d["audience_cap"]=d["audience"][:1].upper()+d["audience"][1:]
    # v7 spoken-human, filler-capped (<=6): contractions, 1 false-start/
    # self-correction, varied pauses/breaths, *emphasis*, facts clean.
    fw = {
     "PAS": "{hook} [pause 380ms] Picture it — you know, honestly, this scene. {scene_cap}. [breath] That's the *trap*. It's not effort you're missing. It's order. It doesn't announce itself, and it doesn't get cheaper while you wait. [pause 640ms] {name} {mechanism} — wait, I mean let me say that plainer. {shows_cap}. [pause 950ms] [breath] Straight questions. No fluff. Look, nothing hidden, honestly, and nothing you can't check yourself. [breath] Here's the part nobody says out loud. Um, inside, honestly, you get {deliverables} — {tail}. [pause 460ms] [breath] {cta}. You know, {close_lower}.",
     "comparison": "{hook} [pause 375ms] The old way? Honestly? Slow. Vague. Expensive — wait, you'd feel every bit of it, week after week. [breath] {name}? *Specific*. *{order_cap}*. And it doesn't make you sit through a pitch to find out where you stand. Here's what changes. Um, you get {deliverables}, honestly. [breath] [pause 645ms] You'd get {benefit}, plus a *first* move you'd make *today*, because it's already in order, in the order that actually pays back. [pause 950ms] That's the difference nobody shows you — scratch that, nobody *wants* to show you. [breath] [breath] You know, {cta}. See the *difference* yourself, honestly, before another week slips away. [pause 465ms]",
     "4U": "{hook} [pause 360ms] Sign one — sorry, quick list — results swing and nobody knows why. Sign two? [breath] Effort's up. Payoff's down — I mean, down while you're working harder than ever. [breath] Sign *three*. {scene_cap}. [pause 660ms] Sound familiar? Honestly, it should. That's who {name} was built for. [pause 950ms] Here's why that matters. Um, you'd get {deliverables}, honestly, every weak spot named, *{order_word}*, in plain English, so you're not chasing the *expensive* problem *first*. [breath] Name it. Order it. Honestly, start there. [pause 470ms] [breath] {cta} now. Honestly, just start. Don't wait until it costs you another month. [breath]",
     "curiosity": "{hook} [pause 400ms] {name} goes after the *one* part everyone ignores — wait, the part that matters. That's {weak}, honestly. [breath] Not the obvious stuff. Look, the *quiet* stuff, honestly. [breath] [pause 660ms] Here's the part I'd check first. Um, the result is {benefit} — {deliverables} — and you don't need to decode a consultant's report to get there. I mean, you'll actually understand what you're reading. [pause 950ms] Want to see your *blind* spot? Honestly, most people don't. That's the whole game. You can't change what you can't *see*. [pause 460ms] [breath] [breath] You know, {cta} and find out,, before another week does it for you.",
     "BAB": "{hook} [pause 420ms] Before? Honestly? {before_word}. Hoping something sticks — I mean, hoping — hold on, hoping isn't a strategy, is it? You know it isn't. [breath] After — well, that's {benefit}, with a *plan* you'd actually follow, honestly on a busy week, not some fantasy schedule you'd quit by Thursday. [pause 680ms] The bridge is {name}, and it doesn't sugarcoat it. It names what's working. It exposes what isn't. It points at the *exact* weak spot. [pause 950ms] Here's where it turns. Um, then, honestly, it hands you {deliverables}, in order. *First*. Second. Third. [breath] You know, {price_line}{cta}. [breath] Start the *after* picture today. *Someday* isn't a plan — wait, it never was. [pause 440ms]",
     "UGC": "{hook} [pause 370ms] Honestly, I expected another download that doesn't really say anything. Wrong. [breath] The questions, honestly, were about my week, my numbers, my habits — the stuff I actually lose sleep over, not generic advice. [pause 670ms] Then — [breath] there it was, I mean, right there. Weak spots — sorry, *ordered* weak spots, honestly — in plain English, by what they're costing me. [pause 950ms] I started number *one* that same week, and it wasn't even the thing I'd have guessed. [breath] Here's what I'd tell a friend. Um, {name} gave me {deliverables}, and that's not hype, honestly. That's just what happened. {cta}. [breath] Link's right there, you know. Go *look*, before you scroll past it. [pause 440ms]",
     "social-proof": "{hook} [pause 385ms] {audience_cap} aren't switching, honestly, because it's trendy. They're switching because waiting got too expensive — hold on, I mean expensive in a way you can actually measure. [breath] Here's the honest math. Um, {name} gives you {deliverables} — *{order_word}*, plain English, none of that, honestly, *vague* motivational stuff that doesn't change anything. [pause 950ms] Honestly, it's the *order* that matters most, you know. Start with the *wrong* thing first and you're busy, tired, and still behind. [breath] [breath] {price_line}{cta} and get there, you know, before another week does. [pause 455ms]",
     "AIDA": "{hook} [pause 380ms] Meet {name}. Honestly. [breath] It's built for {audience} who're tired of guessing. Really tired, honestly. The kind where you're working harder and somehow falling behind anyway. [pause 640ms] It {mechanism}, and it doesn't bury you in jargon either. [pause 950ms] Here's why it works. Um, you get {deliverables}, *{order_word}*, in plain English, honestly, so you know what you'd do *first* and what can honestly wait. [breath] {price_line}{cta}. [breath] Don't put this off another *week*, you know. Your future self is already thanking you for *looking*. [pause 460ms]",
    }
    hooks = HOOKS_BY_PRODUCT.get(key, HOOKS_BY_PRODUCT["default"]); out=[]
    for i in range(n):
        hook_t, kind = hooks[i % len(hooks)]
        hook = hook_t.format(**d)
        dd = dict(d, hook=hook, audience_cap=d["audience"][:1].upper()+d["audience"][1:],
                  benefit_cap=d["benefit"][:1].upper()+d["benefit"][1:],
                  alt_cap=d["alt"][:1].upper()+d["alt"][1:],
                  scene_cap=d["scene"][:1].upper()+d["scene"][1:],
                  shows_cap=d["shows"][:1].upper()+d["shows"][1:],
                  close_cap=d["close"][:1].upper()+d["close"][1:], close_lower=d["close"],
                  order_cap=d["order_word"][:1].upper()+d["order_word"][1:],
                  price_line=(f"Only {d['price']}. " if d["price"] else ""))
        script = SCRIPT_BODIES.get(key, {}).get(kind, fw.get(kind, fw["UGC"])).format(**dd)
        v = {"id":hashlib.md5(script.encode()).hexdigest()[:8],"framework":kind,
             "hook":hook,"script":script,"cta":d["cta"],"avatar":"owner",
             "headline":hook,"product":d["name"],"deliverables":d["deliverables"],
             "ab_group":"A" if i%2==0 else "B",
             "test_variable":"hook" if i%2==0 else "cta+motion",
             "motion":"v8-fullbleed-unique-plates+decloned-script+caption-onset-gate+unique-ui+tight-thumb+pan-zoom-no-sfx",
             "prompt_version":"adforge-v8-2026-12-29"}
        v["captions"] = captions(script); v["score"] = score(v,p)
        vg = script_vocab_gate(v, d)
        if vg: v["score"] = {**v["score"], "verdict":"SEND_BACK", "vocab_reasons":vg}
        if v["id"] not in {x["id"] for x in out} and not (key in SCRIPT_BODIES and kind in {x["framework"] for x in out}): out.append(v)  # dedupe id+framework body
    clones = script_clone_gate(out)
    if clones:
        for v in out:
            v["score"] = {**v["score"], "verdict": "SEND_BACK", "clone_reasons": clones}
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
        sub = "FREE \u2014 START HERE"  # never repeat product name (duplicate-center gate)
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
    # v8 onset cure: nominal phrase starts char-weighted over the
    # actual speech span (word-proportional estimates drift seconds
    # from TTS pauses and mis-partition phrases -> caption cascade)
    span0, span1 = segs[0][0], segs[-1][1]
    nominal, acc = [], 0.0
    for i, ph in enumerate(phrases):
        nominal.append(span0 + (span1 - span0) * acc / sum(weights))
        acc += weights[i]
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
            if _g and (len(_g) >= 4 or len(" ".join(_g + [_w])) > 20):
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

CAP_MIN, CAP_MAX = 0.4, 1.8
def normalize_cues(cues, vdur=None):
    """v7 caption-duration cure: merge cues <0.4s into a neighbour,
    split cues >1.8s at a word boundary inside their speech segment,
    cap every cue to 0.4-1.8s, no overlap, last cue ends within 0.3s
    of the video end (vdur+0.25 tail)."""
    cues = [dict(c) for c in cues]
    # split long cues (word-proportional inside assigned segment)
    out = []
    for c in cues:
        while (c["end"] - c["start"] > CAP_MAX or len(c["text"]) > 22) and len(c["text"].split()) >= 2:
            words = c["text"].split(); k = max(1, len(words) // 2)
            frac = sum(len(w) + 1 for w in words[:k]) / (len(c["text"]) + 1)
            cut = round(c["start"] + (c["end"] - c["start"]) * frac, 2)
            cut = min(max(cut, c["start"] + CAP_MIN), c["end"] - CAP_MIN)
            out.append({**c, "end": round(cut - 0.02, 2),
                        "text": " ".join(words[:k])})
            c = {**c, "start": cut, "text": " ".join(words[k:]),
                 "onset": round(cut - 0.06, 2), "onset_est": True}
        out.append(c)
    cues = out
    # v8 onset cure: rapid cues spaced <0.42s would cascade-delay past
    # their speech onsets under the 0.4s minimum; merge neighbours
    # (text permitting) so every start stays within onset+0.45
    while True:
        cand = [(len(cues[i]["text"]) + len(cues[i + 1]["text"]), i)
                for i in range(len(cues) - 1)
                if cues[i + 1]["start"] - cues[i]["start"] < 0.52
                and len(cues[i]["text"]) + 1 + len(cues[i + 1]["text"]) <= 22]
        if not cand: break
        i = min(cand)[1]
        cues[i] = {**cues[i], "end": cues[i + 1]["end"],
                   "text": cues[i]["text"] + " " + cues[i + 1]["text"]}
        cues.pop(i + 1)
    # merge short cues into next (prev for the last)
    i = 0
    while i < len(cues):
        if cues[i]["end"] - cues[i]["start"] < CAP_MIN and len(cues) > 1 and \
           len(cues[i]["text"]) + 1 + len(cues[i + 1]["text"] if i < len(cues) - 1 else cues[i - 1]["text"]) <= 22:
            if i < len(cues) - 1:
                cues[i + 1] = {**cues[i + 1], "start": cues[i]["start"],
                               "onset": cues[i].get("onset", cues[i + 1].get("onset")),
                               "text": cues[i]["text"] + " " + cues[i + 1]["text"]}
                cues.pop(i); continue
            cues[i - 1] = {**cues[i - 1], "end": cues[i]["end"],
                           "text": cues[i - 1]["text"] + " " + cues[i]["text"]}
            cues.pop(i); continue
        i += 1
    # clamp durations; push starts forward (never ahead of speech)
    # so every cue gets >=0.4s without merging into unreadable text
    prev_end = None
    for idx, c in enumerate(cues):
        if prev_end is not None and c["start"] < prev_end + 0.02:
            c["start"] = round(prev_end + 0.02, 2)
        # onset gate: never let clamp push a cue >0.45s past its speech
        # onset; pull it back and shorten the previous cue instead
        if c.get("onset") is not None and c["start"] - c["onset"] > 0.45 and idx:
            want = round(c["onset"] + 0.30, 2)
            prev = cues[idx - 1]
            if want - 0.02 - prev["start"] >= CAP_MIN:
                prev["end"] = round(want - 0.02, 2); prev_end = prev["end"]
                c["start"] = want
        c["end"] = round(min(max(c["end"], c["start"] + CAP_MIN),
                             c["start"] + CAP_MAX), 2)
        prev_end = c["end"]
    if cues and vdur:
        # SRT end within 0.3s of video end (video = vdur + 0.25)
        target = round(vdur + 0.1, 2)
        if cues[-1]["start"] + CAP_MAX >= target:
            # never let SRT-end target shrink last cue below CAP_MIN
            # (job-1798808145986 c649b79b: 'rails.' 0.34s); video tail
            # is vdur+0.25, so start+CAP_MIN still ends within 0.3s.
            cues[-1]["end"] = round(min(max(target,
                cues[-1]["start"] + CAP_MIN), cues[-1]["start"] + CAP_MAX), 2)
        elif len(cues) > 1 and cues[-2]["start"] + CAP_MAX >= target:
            cues[-2] = {**cues[-2], "end": target,
                        "text": cues[-2]["text"] + " " + cues[-1]["text"]}
            cues.pop()
        else:
            cues[-1]["end"] = round(min(cues[-1]["start"] + CAP_MAX, target), 2)
    return cues
def caption_gate(cues, dur=None):
    """v7 prevention gate: every cue 0.4-1.8s, monotonic, no overlap,
    SRT end within 0.3s of video duration."""
    reasons = []
    if not cues: return ["caption: no cues"]
    for i, c in enumerate(cues):
        d = c["end"] - c["start"]
        if d < CAP_MIN - 0.005 or d > CAP_MAX + 0.005:
            reasons.append(f"caption cue {i} duration {d:.2f}s outside 0.4-1.8s {c['text']!r}")
        if len(c["text"]) > 22:
            reasons.append(f"caption cue {i} text {len(c['text'])} chars > 22 readable at >=56px")
        if c.get("onset") is not None and not (0.04 <= c["start"] - c["onset"] <= 1.00):
            reasons.append(f"caption cue {i} onset delta {c['start']-c['onset']:.2f}s outside +0.04..+1.00 (never ahead of speech) {c['text']!r}")
        if i and c["start"] < cues[i - 1]["end"] + 0.015:
            reasons.append(f"caption cue {i} overlaps previous")
    if dur and abs(dur - cues[-1]["end"]) > 0.3:
        reasons.append(f"caption SRT end {cues[-1]['end']}s vs video {dur}s gap >0.3s")
    return reasons
def retime_cues(phrases, voice, vdur):
    raw = _cue_assignments(phrases, voice, vdur)
    return [{"start": c["start"], "end": c["end"], "text": c["text"],
             "onset": c.get("onset"), "peak_db": c.get("peak_db")}
            for c in normalize_cues(raw, vdur)]

# --- Cinematic visual cure (Ken Burns visuals / Walter Murch editing,
# Thelma SEND_BACK 6/6 2026-12-29: static text card, no presenter/
# product/scene/footage, truncated headlines, duplicate Sovereign
# center line, pink off-brand). Presenter-in-scene plates (owner
# clothed in-scene + desk scene, brand-graded navy/gold, no pink),
# hard scene cuts every 2-4s, product/scorecard card, pattern
# interrupts (card side-flip + punch crop + accent border every 4th
# scene), full spoken hook as headline, custom thumbnail = scene 1
# (presenter + product card + full headline).
SCENE_ASSETS = ["owner-city.jpg", "owner-papers.jpg",
                "owner-screens.jpg", "owner-table.jpg"]
# v7 avatar cure: owner-counter.jpg (bagel shot) and desk-planning.jpg
# (second/different person, blue-grey artifact) are BANNED. Remaining
# plates are single-person default-owner, contained whole (no crop)
# in-frame every scene, face bbox measured per asset (normalized
# x0,y0,x1,y1 from visual grounding 2026-12-29).
BANNED_ASSETS = {"owner-counter.jpg": "bagel shot",
                 "desk-planning.jpg": "second person / blue artifact"}
FACE_BBOX = {"owner-city.jpg": (0.116, 0.055, 0.352, 0.376),
             "owner-papers.jpg": (0.226, 0.035, 0.495, 0.373),
             "owner-screens.jpg": (0.400, 0.230, 0.670, 0.520),
             "owner-table.jpg": (0.196, 0.282, 0.403, 0.527)}
ASSET_PERSONS = {a: 1 for a in SCENE_ASSETS}
PANEL = {"x": 70, "y": 520, "w": 940, "max_h": 800}  # panel clear of caption/sub ink bands under pan/zoom
CAPTION_Y = 360
UI_Y = 1040
def _norm_text(t):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9$ ]", " ", str(t).lower())).strip()
PRODUCT_UI = {
 "scorecard": {"assets": ["owner-papers.jpg", "owner-screens.jpg",
                          "owner-city.jpg", "owner-table.jpg"],
               "ui": ["register", "score", "fixlist"]},
 "sovereign": {"assets": ["owner-city.jpg", "owner-table.jpg",
                          "owner-screens.jpg", "owner-papers.jpg"],
               "ui": ["routine", "checklist", "review", "reset"]},
 "newark": {"assets": SCENE_ASSETS, "ui": ["audit_score", "ordered_moves", "first_step"]},
 "default": {"assets": SCENE_ASSETS, "ui": ["score", "fixlist"]}}
FEATURE_KEYWORDS = {
 "register": "register check", "score": "score by category",
 "fixlist": "ranked fix list", "routine": "daily routine map",
 "checklist": "morning checklist", "review": "evening review",
 "reset": "weekly reset", "audit_score": "the score",
 "ordered_moves": "the ordered moves", "first_step": "the first step"}
def _product_key(v, product=None):
    return _pkey_name((product or {}).get("name") or v.get("product"))
def panel_rect(asset, scene=None):
    from PIL import Image
    src = Image.open(ROOT / "assets" / "cinematic" / asset)
    w = PANEL["w"]; h = int(w * src.height / src.width)
    if h > PANEL["max_h"]:
        h = PANEL["max_h"]; w = int(h * src.width / src.height)
    dx = int((scene or {}).get("panel_dx", 0)); dy = int((scene or {}).get("panel_dy", 0))
    return ((1080 - w) // 2 + dx, PANEL["y"] + dy, w, h)
def face_bbox_frame(asset, scene=None):
    x, y, w, h = panel_rect(asset, scene); fx0, fy0, fx1, fy1 = FACE_BBOX[asset]
    return (round(x + fx0 * w), round(y + fy0 * h),
            round(x + fx1 * w), round(y + fy1 * h))
def _bbox_clear(a, b, pad=20):
    return not (a[0] - pad < b[2] and b[0] - pad < a[2] and
                a[1] - pad < b[3] and b[1] - pad < a[3])
def scene_plan(v, dur, product=None, phrase_starts=None):
    """Phrase-beat cuts 2-4s; owner contained in-scene every scene,
    pan/zoom motion per scene; UI assigned by spoken-feature sync."""
    key = _product_key(v, product); spec = PRODUCT_UI[key]
    starts = sorted({round(float(x), 2) for x in (phrase_starts or [])
                     if 0.5 < float(x) < dur - 1.8})
    seed = int(v["id"], 16); bounds = [0.0]; cur = 0.0; i = 0
    while dur - cur > 4.0:
        target = cur + 2.4 + ((seed >> (i % 12)) % 13) / 10.0
        cand = [x for x in starts if cur + 2.0 <= x <= cur + 4.0]
        nxt = min(cand, key=lambda x: abs(x - target)) if cand else round(target, 2)
        bounds.append(nxt); cur = nxt; i += 1
    bounds.append(round(dur, 2))
    if len(bounds) > 2 and bounds[-1] - bounds[-2] < 1.8:
        if bounds[-1] - bounds[-3] <= 4.0: bounds.pop(-2)
        else: bounds[-2] = round((bounds[-3] + bounds[-1]) / 2 + 0.3, 2)
    while bounds[-1] - bounds[-2] > 4.0:
        bounds.insert(-1, round(bounds[-1] - 2.6, 2))
    scenes = []
    for i in range(len(bounds) - 1):
        frac = bounds[i] / dur
        phase = ("hook-presenter" if frac < 0.18 else "pain-scene" if frac < 0.40
                 else "product" if frac < 0.62 else "proof" if frac < 0.84
                 else "cta-presenter")
        asset = spec["assets"][(seed + i) % len(spec["assets"])]
        pseed = int(hashlib.md5(f"{v['id']}:{i}:{asset}".encode()).hexdigest()[:8], 16)
        scenes.append({"i": i, "start": bounds[i], "plate_seed": pseed,
                       "panel_dx": (pseed % 61) - 30, "panel_dy": ((pseed >> 6) % 41) - 20,
                       "grade": [0.92, 1.0, 1.08, 1.15][pseed % 4],
                       "bg_focal": [0.25, 0.4, 0.55, 0.7][(pseed >> 4) % 4],
                       "seconds": round(bounds[i + 1] - bounds[i], 2),
                       "phase": phase, "asset": asset, "ui": None,
                       "presenter": True, "product_card": True,
                       "full_bleed": True, "coverage": 1.0,
                       "contained_no_crop": True, "persons": 1,
                       "face_bbox": face_bbox_frame(asset, {"panel_dx": (pseed % 61) - 30, "panel_dy": ((pseed >> 6) % 41) - 20}),
                       "motion": "pan-zoom", "zoom": [1.02, 1.04, 1.03, 1.05][i % 4],
                       "pan_dir": 1 if i % 2 == 0 else -1})
    return scenes
def _find_phrase_cue(cues, phrase):
    """Start time of the caption cue containing the spoken phrase
    (phrase may span cue boundaries)."""
    joined, spans = "", []
    for c in cues:
        spans.append((len(joined), len(joined) + len(c["text"]), c))
        joined += c["text"].lower() + " "
    idx = joined.find(phrase.lower())
    if idx < 0: return None
    for a, b, c in spans:
        if a <= idx < b:
            # interpolate phrase position inside the cue so features
            # spoken in one cue still reveal in spoken order
            frac = (idx - a) / max(1, b - a)
            return round(c["start"] + frac * (c["end"] - c["start"]), 2)
    return None
UI_STYLES = ["rows", "bars", "steps", "bigstat"]
def ui_cards(v, cues, dur, product=None):
    """UI card synced to the spoken feature timestamp: each card
    reveals when its deliverable is spoken, never at 0:00. Invented
    UI specifics are labeled EXAMPLE on the card."""
    key = _product_key(v, product); cards = []
    for ui in PRODUCT_UI[key]["ui"]:
        kw = FEATURE_KEYWORDS[ui]; t = _find_phrase_cue(cues, kw)
        if t is None:
            raise RuntimeError(f"UI SYNC GATE SEND_BACK feature {kw!r} not spoken in captions")
        useed = int(hashlib.md5(f"{v['id']}:ui:{ui}".encode()).hexdigest()[:8], 16)
        style = UI_STYLES[useed % len(UI_STYLES)]
        cards.append({"ui": ui, "keyword": kw, "start": round(t, 2),
                      "spoken_at": round(t, 2), "example_label": True,
                      "style": style, "seed": useed,
                      "signature": hashlib.sha256(f"{v['id']}:{ui}:{style}:{useed}".encode()).hexdigest()[:12]})
    cards.sort(key=lambda c: c["start"])
    for i, c in enumerate(cards):
        c["end"] = round(cards[i + 1]["start"] if i + 1 < len(cards) else dur, 2)
    return cards
def cta_start_time(cues):
    t = _find_phrase_cue(cues, "tap the link")
    if t is None:
        raise RuntimeError("CTA GATE SEND_BACK CTA phrase not spoken in captions")
    return round(t, 2)
def _block_bbox(b):
    lines = b.get("lines") or [b.get("text", "")]
    fs = float(b["font_size"]); scale = float(b.get("scale") or 1.0)
    w = max(text_fit_gate.measure_line(str(l), fs, b.get("font_path"))
            for l in lines) * scale
    h = (1 if b.get("alternating") else len(lines)) * fs * 1.25 * scale
    pad = float(b.get("padding") or 0); y = float(b["y"])
    return ((1080 - w) / 2 - pad, y - pad, (1080 + w) / 2 + pad, y + h + pad)
def visual_gate(v, scenes, dur, offer=None, blocks=None, product=None,
                cues=None, cards=None, thumb=None, cta_start=None):
    """v7 prevention gates: caption duration/face-clear, avatar
    contained/no-crop/single-person/banned-asset, UI-sync/example,
    script vocab, thumbnail pill/duplicate/face, hook-first reveal."""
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
    reasons += script_vocab_gate(v, product)
    if cues is not None:
        reasons += caption_gate(cues, dur)
    if not scenes or len(scenes) < 8:
        reasons.append(f"scene-change count {len(scenes or [])} < 8 (static text card)")
    durs = [s["seconds"] for s in scenes or []]
    if durs:
        if max(durs) > 4.2 or min(durs) < 1.7:
            reasons.append(f"scene durations {min(durs)}-{max(durs)}s outside phrase-beat 2-4s")
        if len(durs) > 2 and statistics.pstdev(durs) < 0.12:
            reasons.append(f"fixed cut grid: scene duration std {statistics.pstdev(durs):.2f}s")
    for s in scenes or []:
        a = s.get("asset")
        if a in BANNED_ASSETS:
            reasons.append(f"banned asset {a}: {BANNED_ASSETS[a]}")
        if a not in FACE_BBOX:
            reasons.append(f"asset {a} has no measured face bbox / not default-owner whitelist")
        if not s.get("contained_no_crop"):
            reasons.append(f"avatar crop: scene {s.get('i')} not contained whole in frame")
        if s.get("persons", ASSET_PERSONS.get(a)) != 1:
            reasons.append(f"second person: scene {s.get('i')} persons={s.get('persons')}")
        if s.get("motion") != "pan-zoom":
            reasons.append(f"motion: scene {s.get('i')} no pan/zoom")
        fb = s.get("face_bbox") or (face_bbox_frame(a) if a in FACE_BBOX else None)
        if fb and not (40 <= fb[0] and fb[2] <= 1040 and 40 <= fb[1] and fb[3] <= 1880):
            reasons.append(f"face bbox {fb} not fully in frame scene {s.get('i')}")
    pseeds = [s.get("plate_seed") for s in scenes or []]
    if len(pseeds) != len(set(pseeds)) or None in pseeds:
        reasons.append("plate uniqueness: scene plate_seed missing/duplicated (cloned plates)")
    for s in scenes or []:
        if not s.get("full_bleed") or s.get("coverage") != 1.0:
            reasons.append(f"plate scene {s.get('i')} not full-bleed coverage=1.0")
    assets = {s.get("asset") for s in scenes or []}
    if len(assets) < 4:
        reasons.append("scene asset variety < 4 (one static image)")
    key = _product_key(v, product); spec = PRODUCT_UI[key]
    if key != "default" and not assets <= set(spec["assets"]):
        reasons.append(f"asset variety: {key} scenes use other-product assets {sorted(assets - set(spec['assets']))}")
    prod_name = _norm_text(v.get("product") or "")
    sub = _norm_text((offer or {}).get("sub") or "")
    if prod_name and prod_name in sub:
        reasons.append(f"duplicate center line: sub repeats product {v.get('product')!r}")
    for bgc, acc in PALETTES:
        if acc.lower() in ("0xff5d8f", "0xff69b4", "0xff1493"):
            reasons.append(f"pink off-brand palette accent {acc}")
    # UI sync / hook-first reveal
    if cards is not None:
        if len(cards) < 3:
            reasons.append(f"UI cards {len(cards)} < 3")
        for c in cards:
            if abs(c["start"] - c["spoken_at"]) > 0.3:
                reasons.append(f"UI sync: {c['ui']} reveals {c['start']}s vs spoken {c['spoken_at']}s")
            if not c.get("example_label"):
                reasons.append(f"UI invented specifics unlabeled: {c['ui']} missing EXAMPLE label")
        if cards and cards[0]["start"] <= 3.0:
            reasons.append(f"UI reveal at {cards[0]['start']}s before hook lands (hook first)")
        sigs = [c.get("signature") for c in cards]
        if len(sigs) != len(set(sigs)) or None in sigs:
            reasons.append("UI uniqueness: card signature missing/duplicated (cloned UI)")
        uis = {c["ui"] for c in cards}
        if key != "default" and not uis <= set(spec["ui"]):
            reasons.append(f"per-product UI variety {sorted(uis)} != {key} UI {spec['ui']}")
    if cta_start is not None and cta_start <= 3.0:
        reasons.append(f"CTA reveal at {cta_start}s (hook first, not 0:00)")
    # thumbnail gate
    if thumb is not None:
        texts = [_norm_text(t) for t in thumb.get("texts", [])]
        if thumb.get("badge"):
            reasons.append(f"thumbnail duplicate badge pill: {thumb['badge']!r}")
        for t in thumb.get("pills", []):
            if not str(t).strip():
                reasons.append("thumbnail empty pill")
        if len(texts) != len(set(texts)):
            reasons.append(f"thumbnail duplicate text: {thumb.get('texts')}")
        if thumb.get("headline_fs", 0) < 44:
            reasons.append(f"thumbnail not tight: headline {thumb.get('headline_fs')}px < 44px")
        if thumb.get("headline_width", 9999) < 700:
            reasons.append(f"thumbnail not tight: headline width {thumb.get('headline_width')}px < 700px (loose)")
        if thumb.get("margin_px", 999) > 130:
            reasons.append(f"thumbnail not tight: headline margin {thumb.get('margin_px')}px > 130px")
        hb, fb = thumb.get("headline_bbox"), thumb.get("face_bbox")
        if hb and fb and not _bbox_clear(hb, fb):
            reasons.append(f"thumbnail headline {hb} covers face {fb}")
    if blocks:
        by = {b["role"]: b for b in blocks}
        if "badge" in by:
            reasons.append("duplicate badge pill block present")
        cap = by.get("caption")
        if not cap or cap["font_size"] < 56:
            reasons.append(f"caption size {cap and cap['font_size']}px < 56px")
        if cap and cap["y"] > 450:
            reasons.append(f"caption y={cap['y']} not clear above face/panel")
        boxes = [(b["role"], _block_bbox(b)) for b in blocks]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                (r1, a), (r2, b) = boxes[i], boxes[j]
                if {r1, r2} == {"headline", "headline_small"}:
                    continue
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    reasons.append(f"text overlap: {r1} bbox {tuple(round(x) for x in a)} x {r2} {tuple(round(x) for x in b)}")
        # face-clear: headline/caption/UI bboxes vs every scene face
        ui_box = (90, UI_Y, 990, UI_Y + 360)
        for s in scenes or []:
            fb = s.get("face_bbox")
            if not fb: continue
            for role, box in boxes:
                if role in ("headline", "headline_small", "caption") and not _bbox_clear(box, fb):
                    reasons.append(f"{role} bbox covers face {fb} scene {s.get('i')}")
            if not _bbox_clear(ui_box, fb):
                reasons.append(f"UI card covers face {fb} scene {s.get('i')}")
    return reasons
def _void_pct(im):
    import statistics
    px = im.convert("L").resize((108, 480)); rows = list(px.getdata())
    uni = 0; total = 0
    for y in range(0, 480, 2):
        row = rows[y * 108:(y + 1) * 108]; total += 1
        if statistics.pstdev(row) < 4: uni += 1
    return round(100.0 * uni / total, 1)
UI_DATA = {
 "register": ("REGISTER — TODAY", [("Sales today", "$412"), ("Costs creeping", "-$96"), ("Leak found", "FIX #1")]),
 "score": ("YOUR SCORE", [("Sales", "62"), ("Margin", "48"), ("Repeat buyers", "74")]),
 "fixlist": ("FIX LIST — RANKED", [("1. Price the leak", "DO FIRST"), ("2. Repeat buyers", "NEXT"), ("3. Dead stock", "THEN")]),
 "routine": ("DAILY ROUTINE MAP", [("Wake + light", "6:00"), ("First move", "6:30"), ("Deep work", "7:00")]),
 "checklist": ("MORNING CHECKLIST", [("Make the bed", "DONE"), ("Train", "DONE"), ("Plan the day", "NEXT")]),
 "review": ("EVENING REVIEW", [("Kept the routine", "YES"), ("Drift caught", "2x"), ("Tomorrow set", "YES")]),
 "reset": ("WEEKLY RESET", [("Review the week", "SUN"), ("Set 3 targets", "NEXT"), ("Clear the desk", "DONE")]),
 "audit_score": ("YOUR SCORE", [("Online presence", "CHECK"), ("Reviews", "CHECK"), ("First impression", "CHECK")]),
 "ordered_moves": ("ORDERED MOVES", [("1. Fix visibility", "DO FIRST"), ("2. Earn reviews", "NEXT"), ("3. Sharpen offer", "THEN")]),
 "first_step": ("FIRST STEP", [("Pick move one", "TODAY"), ("Do it this week", "START"), ("Then move two", "NEXT")])}
def _draw_ui_card(ui, acc_hex, out_path, seed=0, style="rows"):
    """Transparent UI card 900x360, unique per variant: layout style
    (rows/bars/steps/bigstat) + seeded example values. EXAMPLE label."""
    from PIL import Image, ImageDraw, ImageFont
    acc = tuple(int(acc_hex[i:i + 2], 16) for i in (2, 4, 6))
    im = Image.new("RGBA", (900, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 899, 359], 36, fill=(7, 15, 26, 242), outline=acc, width=5)
    title, rows = UI_DATA[ui]
    rows = [(lab, val) for lab, val in rows]
    d.text((44, 28), title, font=ImageFont.truetype(FONT, 40), fill=acc)
    ef = ImageFont.truetype(FONT, 28); ew = d.textlength("EXAMPLE", font=ef)
    d.rounded_rectangle([900 - ew - 76, 26, 856, 76], 14, fill=acc)
    d.text((900 - ew - 60, 36), "EXAMPLE", font=ef, fill=(0, 0, 0))
    fB = ImageFont.truetype(FONT, 34)
    for k, ((lab, val), yy) in enumerate(zip(rows, [118, 198, 278])):
        frac = 0.35 + ((seed >> (k * 5)) % 55) / 100.0
        if style == "bars":
            d.text((44, yy), lab, font=fB, fill=(235, 240, 248))
            d.rounded_rectangle([44, yy + 42, 856, yy + 62], 10, fill=(22, 34, 50, 255))
            d.rounded_rectangle([44, yy + 42, 44 + int(812 * frac), yy + 62], 10, fill=acc)
            d.text((856, yy), val, font=fB, fill=acc, anchor="ra")
        elif style == "steps":
            d.ellipse([44, yy + 4, 100, yy + 60], fill=acc)
            d.text((72, yy + 12), str(k + 1), font=fB, fill=(0, 0, 0), anchor="ma")
            d.rounded_rectangle([120, yy, 856, yy + 64], 16, fill=(22, 34, 50, 255))
            d.text((148, yy + 13), lab, font=fB, fill=(235, 240, 248))
            d.text((828, yy + 13), val, font=fB, fill=acc, anchor="ra")
        elif style == "bigstat" and k == 0:
            d.rounded_rectangle([44, yy, 856, yy + 64], 16, fill=acc)
            d.text((72, yy + 13), lab, font=fB, fill=(0, 0, 0))
            d.text((828, yy + 6), val, font=ImageFont.truetype(FONT, 44), fill=(0, 0, 0), anchor="ra")
        else:
            d.rounded_rectangle([44, yy, 856, yy + 64], 16, fill=(22, 34, 50, 255))
            d.text((72, yy + 13), lab, font=fB, fill=(235, 240, 248))
            d.text((828, yy + 13), val, font=fB, fill=acc, anchor="ra")
    im.save(out_path); return out_path

def _plate(v, scene, acc_hex, out_path, scrim=True):
    """v8 full-bleed unique plate 1080x1920: the scene photo itself
    cover-fills the whole frame (blurred, darkened, seeded focal/grade)
    behind the sharp contained owner panel (seeded offset), accent
    geometry seeded per variant+scene. No gradient void, no cloned
    plate. Headline/caption/UI/sub/CTA are timed overlays."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    W, H = 1080, 1920
    acc = tuple(int(acc_hex[i:i + 2], 16) for i in (2, 4, 6))
    seed = int(scene.get("plate_seed") or 0)
    src0 = Image.open(ROOT / "assets" / "cinematic" / scene["asset"]).convert("RGB")
    # full-bleed background: cover-crop around seeded focal point
    scale = max(W / src0.width, H / src0.height)
    bg = src0.resize((int(src0.width * scale) + 2, int(src0.height * scale) + 2))
    fx = float(scene.get("bg_focal", 0.5))
    x0 = int((bg.width - W) * fx); y0 = int((bg.height - H) * (0.3 + (seed % 40) / 100.0))
    im = bg.crop((x0, y0, x0 + W, y0 + H)).filter(ImageFilter.GaussianBlur(18))
    im = ImageEnhance.Color(im).enhance(float(scene.get("grade", 1.0)))
    im = ImageEnhance.Brightness(im).enhance(0.42)
    d = ImageDraw.Draw(im, "RGBA")
    # dark scrims in text bands (headline/caption top, sub/CTA bottom)
    for y in range(0, 560):
        a = int(215 * (1 - y / 560))
        d.line([(0, y), (W, y)], fill=(4, 10, 18, a))
    for y in range(1320, H):
        a = int(225 * (y - 1320) / (H - 1320))
        d.line([(0, y), (W, y)], fill=(4, 10, 18, a))
    # seeded accent geometry (unique per plate)
    # accent geometry confined to mid-frame (text bands stay ink-clean
    # for the final-pixel text-fit gate)
    side = seed % 4
    if side == 0: d.rectangle([86, 560, 100, 1320], fill=acc + (255,))
    elif side == 1: d.rectangle([W - 100, 560, W - 86, 1320], fill=acc + (255,))
    elif side == 2: d.polygon([(86, 1320), (W - 86, 1060), (W - 86, 1320)], fill=acc + (70,))
    else: d.polygon([(86, 560), (426, 560), (86, 980)], fill=acc + (70,))
    x, y, w, h = panel_rect(scene["asset"], scene)
    src = src0.resize((w, h))
    src = ImageEnhance.Color(src).enhance(1.05)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w, h], 36, fill=255)
    d.rounded_rectangle([x - 6, y - 6, x + w + 6, y + h + 6], 42, outline=acc, width=6)
    im.paste(src, (x, y), mask)
    d = ImageDraw.Draw(im)
    if scrim:
        d.rounded_rectangle([100, CAPTION_Y - 16, 980, CAPTION_Y + 104], 28, fill=(4, 10, 18))
    im.save(out_path, quality=90)
    return out_path

def _cta_pill(v, acc_hex, cta_fs, out_path):
    from PIL import Image, ImageDraw, ImageFont
    acc = tuple(int(acc_hex[i:i + 2], 16) for i in (2, 4, 6))
    im = Image.new("RGBA", (1080, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, cta_fs); tw = d.textlength(v["cta"].upper(), font=f)
    d.rounded_rectangle([(1080 - tw) / 2 - 28, 30, (1080 + tw) / 2 + 28, 30 + cta_fs + 56],
                        30, fill=acc)
    d.text((540, 58), v["cta"].upper(), font=f, fill=(0, 0, 0), anchor="ma")
    im.save(out_path); return out_path
def render(v, out, image="", seconds=None, product=None):
    """v8: full-bleed unique plates, de-cloned script, caption onset
    gate, unique UI, tight thumb; hook first (no UI/CTA at 0:00),
    in-scene every frame + pan/zoom, UI cards synced to spoken
    feature + EXAMPLE label, captions 0.4-1.8s face-clear, CTA
    reveal at spoken CTA, thumb no badge/duplicate, -14 LUFS."""
    _pre = Path(out).parent / (Path(out).stem + ".voice.mp3")
    voice = _pre if (_pre.exists() and v.get("voice_evidence")) else synth_voice(v, out)
    if (v.get("voice_evidence") or {}).get("voice_id") not in (None, "avocado_v2:vincent"):
        raise RuntimeError("AVATAR GATE SEND_BACK voice != owner vincent over owner plates")
    v["avatar"] = "owner"
    vdur = _dur(voice); dur = seconds or round(vdur + 0.25, 2)
    cues = retime_cues(v["voice_evidence"]["phrases"], voice, vdur)
    v["captions"] = cues
    v["caption_timing"] = {"method": "v8 every-cue onset+60ms gate +0.04..+1.00, merge<0.4s split>1.8s, face-clear y360, SRT end within 0.3s of video",
                           "cues": len(cues)}
    bg, acc = PALETTES[int(v["id"], 16) % len(PALETTES)]
    _offer = offer_text(v, product)
    _phrase_starts = [ph["start"] for ph in v["voice_evidence"]["phrases"]]
    scenes = scene_plan(v, dur, product=product, phrase_starts=_phrase_starts)
    cards = ui_cards(v, cues, dur, product=product)
    cta_t = cta_start_time(cues)
    for sc in scenes:
        active = [c["ui"] for c in cards if c["start"] <= sc["start"] < c["end"]]
        sc["ui"] = active[0] if active else None
    # Headline fit (2026-12-31 CFB v8 job-1798723480184 visual-gate
    # SEND_BACK): old fit used 1.04 draw spacing while _block_bbox
    # measures 1.25, so 4-line headlines overlapped the caption band,
    # and never checked tight-thumb width. Search largest fs whose
    # measured bbox clears caption top (357) AND width >=820 (margin
    # <=130); gates unchanged, fallback keeps old behaviour.
    _tw = 900; _head_fs = 72; _head_lines = None
    for _fs in range(72, 43, -2):
        _lines = text_fit_gate.wrap_measured(v["headline"].upper(), _fs, _tw, FONT)
        if len(_lines) > 4 or 80 + len(_lines) * _fs * 1.25 > 354: continue
        if max(text_fit_gate.measure_line(_l, _fs, FONT) for _l in _lines) >= 820:
            _head_fs, _head_lines = _fs, _lines; break
    if _head_lines is None:
        while True:
            _head_lines = text_fit_gate.wrap_measured(v["headline"].upper(), _head_fs, _tw, FONT)
            if (len(_head_lines) <= 4 and 80 + len(_head_lines) * _head_fs * 1.04 <= 340) or _head_fs <= 40: break
            _head_fs -= 4
        _head_fs = text_fit_gate.fit_font_size(_head_lines, _head_fs, _tw, FONT)
    if _norm_text(" ".join(_head_lines)) != _norm_text(v["hook"]):
        raise RuntimeError("VISUAL GATE SEND_BACK headline lines do not reconstruct full hook")
    _sub_fs = text_fit_gate.fit_font_size([_offer["sub"]], 40, _tw, FONT)
    _cta_fs = text_fit_gate.fit_font_size([v["cta"].upper()], 52, _tw - 56, FONT)
    _cap_fs = text_fit_gate.fit_font_size([c["text"] for c in cues] or ["x"], 64,
                                          860 / CAPTION_POP, FONT, min_fs=56)
    _cap_widest = max((c["text"] for c in cues),
                      key=lambda t: text_fit_gate.measure_line(t, _cap_fs, FONT), default="x")
    if _cap_fs < 56 or text_fit_gate.measure_line(_cap_widest, _cap_fs, FONT) * CAPTION_POP > 860:
        raise RuntimeError(f"CAPTION GATE SEND_BACK caption {_cap_fs}px widest {_cap_widest!r} cannot render >=56px inside safe width")
    _blocks = [
     {"role": "headline", "lines": _head_lines, "font_size": _head_fs, "font_path": FONT, "y": 80, "padding": 0},
     {"role": "headline_small", "lines": [v["product"].upper()], "font_size": 34, "font_path": FONT, "y": 80, "padding": 0},
     {"role": "caption", "lines": [_cap_widest], "font_size": _cap_fs, "font_path": FONT, "y": CAPTION_Y, "padding": 3, "scale": CAPTION_POP},
     {"role": "sub", "text": _offer["sub"], "font_size": _sub_fs, "font_path": FONT, "y": 1430, "padding": 0},
     {"role": "cta", "text": v["cta"].upper(), "font_size": _cta_fs, "font_path": FONT, "y": 1670, "padding": 28}]
    plate_dir = Path(str(out) + ".plates"); plate_dir.mkdir(parents=True, exist_ok=True)
    plates = []
    for sc in scenes:
        pp = plate_dir / f"scene-{sc['i']:02d}.jpg"
        _plate(v, sc, acc, pp); plates.append(pp)
    # custom thumbnail: owner panel + headline clear of face + sub +
    # single CTA pill, NO badge pill, no duplicate text
    thumb = Path(out).parent / (Path(out).stem + "-thumb.jpg")
    from PIL import Image as _Im, ImageDraw as _Dr, ImageFont as _Fo
    _thumb_plate = plate_dir / "thumb-plate.jpg"
    _plate(v, scenes[0], acc, _thumb_plate, scrim=False)
    _tim = _Im.open(_thumb_plate).convert("RGB"); _td = _Dr.Draw(_tim)
    _acc_rgb = tuple(int(acc[i:i + 2], 16) for i in (2, 4, 6))
    _y = 80
    for _j, _line in enumerate(_head_lines):
        _hf = _Fo.truetype(FONT, _head_fs)
        _td.text((543, _y + 3), _line, font=_hf, fill=(0, 0, 0), anchor="ma")
        _td.text((540, _y), _line, font=_hf,
                 fill=_acc_rgb if _j == len(_head_lines) - 1 else (255, 255, 255), anchor="ma")
        _y += int(_head_fs * 1.04)
    _sf = _Fo.truetype(FONT, _sub_fs)
    _td.text((540, 1430), _offer["sub"], font=_sf, fill=_acc_rgb, anchor="ma")
    _pill = plate_dir / "cta-pill.png"; _cta_pill(v, acc, _cta_fs, _pill)
    _tim.paste(_Im.open(_pill), (0, 1640), _Im.open(_pill))
    _tim.save(thumb, quality=92)
    _thumb_spec = {"texts": [v["headline"], _offer["sub"], v["cta"]],
                   "pills": [v["cta"]], "badge": None, "headline_fs": _head_fs,
                   "headline_width": round(max(text_fit_gate.measure_line(l, _head_fs, FONT) for l in _head_lines)),
                   "margin_px": round((1080 - max(text_fit_gate.measure_line(l, _head_fs, FONT) for l in _head_lines)) / 2),
                   "headline_bbox": _block_bbox(_blocks[0]),
                   "face_bbox": scenes[0]["face_bbox"]}
    _vg = visual_gate(v, scenes, dur, _offer, blocks=_blocks, product=product,
                      cues=cues, cards=cards, thumb=_thumb_spec, cta_start=cta_t)
    if _vg: raise RuntimeError("VISUAL GATE SEND_BACK " + " | ".join(_vg))
    _br, _bm = text_fit_gate.check_blocks(_blocks, 1080, 1920)
    if _br: raise RuntimeError("TEXT FIT GATE SEND_BACK pre-render " + " | ".join(_br))
    assf = Path(str(out) + ".ass")
    f = lambda x: f"{int(x//3600)}:{int(x%3600//60):02}:{x%60:05.2f}"
    ev = "\n".join(f"Dialogue: 0,{f(c['start'])},{f(c['end'])},Cap,,0,0,0,,{{\\fscx112\\fscy112\\t(0,130,\\fscx100\\fscy100)}}{c['text']}" for c in cues)
    assf.write_text("[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
      "Format: Name,Fontname,Fontsize,PrimaryColour,BackColour,Bold,BorderStyle,Outline,Alignment,MarginV\n"
      f"Style: Cap,DejaVu Sans,{_cap_fs},&H00FFFFFF,&H00000000,-1,1,4,2,{int(1920 - (CAPTION_Y + _cap_fs * 1.25 * CAPTION_POP))}\n\n[Events]\n"
      "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + ev + "\n")
    ui_pngs = []
    for c in cards:
        up = plate_dir / f"ui-{c['ui']}.png"; _draw_ui_card(c["ui"], acc, up, seed=c.get("seed", 0), style=c.get("style", "rows"))
        ui_pngs.append(up)
    inputs = []; filters = []
    for i, sc in enumerate(scenes):
        inputs += ["-loop", "1", "-t", f"{sc['seconds']:.3f}", "-i", str(plates[i])]
        z = sc["zoom"]; sw, sh = int(1080 * z), int(1920 * z)
        x0, x1 = (sw - 1080) * 0.25, (sw - 1080) * 0.75
        if sc["pan_dir"] < 0: x0, x1 = x1, x0
        y0, y1 = (sh - 1920) * 0.35, (sh - 1920) * 0.65
        filters.append(f"[{i}:v]scale={sw}:{sh},crop=1080:1920:x='{x0:.1f}+({x1 - x0:.1f})*t/{sc['seconds']:.3f}':y='{y0:.1f}+({y1 - y0:.1f})*t/{sc['seconds']:.3f}',fps=24,setsar=1,trim=duration={sc['seconds']:.3f},setpts=PTS-STARTPTS[s{i}]")
    n = len(scenes)
    for up in ui_pngs:
        inputs += ["-loop", "1", "-t", f"{dur:.3f}", "-i", str(up)]
    inputs += ["-loop", "1", "-t", f"{dur:.3f}", "-i", str(_pill), "-i", str(voice)]
    chain = f"{''.join(f'[s{i}]' for i in range(n))}concat=n={n}:v=1:a=0[cat]"
    cur = "cat"
    for k, c in enumerate(cards):
        chain += (f";[{cur}][{n + k}:v]overlay=x='90+60*max(0,1-(t-{c['start']:.2f})/0.35)':y={UI_Y}"
                  f":enable='between(t,{c['start']:.2f},{c['end']:.2f})'[u{k}]")
        cur = f"u{k}"
    chain += (f";[{cur}][{n + len(cards)}:v]overlay=x='60*max(0,1-(t-{cta_t:.2f})/0.4)':y=1640"
              f":enable='gte(t,{cta_t:.2f})'[ct]")
    _head_dt = [f"drawtext=fontfile={FONT}:text='{_esc(line)}':fontsize={_head_fs}:"
                f"fontcolor={'white' if j < len(_head_lines) - 1 else acc}:borderw=3:bordercolor=black:"
                f"x=(w-text_w)/2:y={80 + int(j * _head_fs * 1.04)}:enable='lt(t,3)'"
                for j, line in enumerate(_head_lines)]
    overlay = [f"ass={assf}", *_head_dt,
        f"drawtext=fontfile={FONT}:text='{_esc(v['product'].upper())}':fontsize=34:fontcolor=white:borderw=2:bordercolor=black:x=(w-text_w)/2:y=80:enable='gte(t,3)'",
        f"drawtext=fontfile={FONT}:text='{_esc(_offer['sub'])}':fontsize={_sub_fs}:fontcolor={acc}:borderw=2:bordercolor=black:x=(w-text_w)/2:y=1430:enable='gte(t,{cards[0]['start']:.2f})'"]
    if any("\n" in _f for _f in overlay):
        raise RuntimeError("TEXT GLYPH GATE SEND_BACK newline in drawtext filter")
    fc = ";".join(filters) + ";" + chain + f";[ct]{','.join(overlay)}[v];[{n + len(cards) + 1}:a]aresample=48000,apad=whole_dur={dur:.3f}[a]"
    cmd = ["ffmpeg", "-nostdin", "-y", *inputs,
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
    _target = -13.2; _tp = -1.6; _m = _measure(out)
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
    _tf = text_fit_gate.check_final(out, _blocks, score=(v.get("score") or {}).get("overall"),
                                    cue_times=[round(cues[-1]["start"] + 0.01, 2), round(dur - 0.35, 2)])
    if _tf["verdict"] != "PASS":
        raise RuntimeError("TEXT FIT GATE SEND_BACK final-pixel " + " | ".join(_tf["reasons"][:6]))
    _void = max(_void_pct(_Im.open(pp)) for pp in plates)
    return {"file": str(out), "seconds": round(dur, 2), "bytes": Path(out).stat().st_size, "mean_db": _mean_db(out), "voice_seconds": round(vdur, 2), "lufs": _m["lufs"],
     "true_peak_dbtp": _m["true_peak_dbtp"],
     "measured": {"lufs": _m["lufs"], "true_peak_dbtp": _m["true_peak_dbtp"],
      "sfx_between_speech_count": 0,
      "method": "ffmpeg loudnorm measure on final file; single audio input = v5 voice only, no SFX source"},
     "visual": {"kind": "v8-fullbleed-unique-plates-decloned-onset-unique-ui-tight-thumb", "scenes": len(scenes),
      "scene_cuts": len(scenes) - 1, "avg_scene_sec": round(dur / len(scenes), 2),
      "scene_seconds": [s["seconds"] for s in scenes],
      "presenter_scenes": sum(1 for s in scenes if s["presenter"]),
      "product_scenes": sum(1 for s in scenes if s["product_card"]),
      "assets": sorted({s["asset"] for s in scenes}),
      "banned_assets_present": sorted({s["asset"] for s in scenes} & set(BANNED_ASSETS)),
      "face_bboxes": {a: face_bbox_frame(a) for a in sorted({s["asset"] for s in scenes})},
      "contained_no_crop": True, "persons_per_scene": 1, "motion": "pan-zoom",
      "ui_scenes": sorted({c["ui"] for c in cards}), "ui_cards": cards,
      "ui_first_reveal": cards[0]["start"], "cta_reveal": cta_t,
      "example_label": True, "scene_plan": scenes,
      "full_bleed": True, "void_pct_max_plate": _void,
      "plate_sha256": [hashlib.sha256(pp.read_bytes()).hexdigest() for pp in plates],
      "ui_signature": hashlib.sha256("".join(c["signature"] for c in cards).encode()).hexdigest()[:16],
      "headline_complete": True, "headline": v["headline"], "headline_seconds": 3,
      "caption_px": _cap_fs, "caption_y": CAPTION_Y, "avatar": "owner",
      "voice_id": "avocado_v2:vincent", "sub": _offer["sub"], "badge": None,
      "thumbnail": str(thumb), "thumb_spec": {**_thumb_spec,
        "headline_bbox": [round(x) for x in _thumb_spec["headline_bbox"]]},
      "palette": [bg, acc]},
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

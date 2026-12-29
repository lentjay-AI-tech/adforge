#!/usr/bin/env python3
"""AdForge automation: queue -> generate -> 90-gate -> render -> schedule ->
publish adapters -> analytics loop -> watchdog. Runs forever, self-heals.
Publish adapters: outbox (always), Postiz/YouTube/Meta when creds present in env
(POSTIZ_API_KEY / YT_TOKEN_FILE / META_ACCESS_TOKEN) — never invents creds,
never spends ad money (campaign launch = draft only, owner approves spend)."""
import json, os, re, time, sys, traceback
from pathlib import Path
from datetime import datetime, timezone, timedelta
ROOT=Path(__file__).parent; sys.path.insert(0,str(ROOT))
import engine, voice_gate, text_fit_gate
Q=ROOT/"queue"; OUT=ROOT/"outbox"; STATE=ROOT/"state.json"
for d in (Q,OUT): d.mkdir(exist_ok=True)

def state():
    try: return json.loads(STATE.read_text())
    except Exception: return {"jobs":{},"analytics":{},"lessons":[],"heartbeat":None}
def save(s):
    s["heartbeat"]=datetime.now(timezone.utc).isoformat()
    tmp=STATE.with_suffix(".tmp"); tmp.write_text(json.dumps(s,indent=1)); tmp.replace(STATE)

PRODUCTS=[
 {"key":"cfb","name":"Closed for Business Scorecard","pain":"guessing why sales are flat",
  "benefit":"a clear score and fix list","topic":"small business growth","price":"Free",
  "audience":"small business owners","cta":"Tap the link — it's free",
  "scene":"busy all week, register still short, money leaking where you can't see it",
  "mechanism":"finds the cash leak and ranks the fixes"},
 {"key":"sovereign","name":"The Sovereign System","pain":"drifting without discipline",
  "benefit":"a daily system for focus and strength","topic":"self-mastery","price":"$299",
  "audience":"men over 30","cta":"Tap the link to start",
  "scene":"another week gone, same habits, same drift",
  "mechanism":"builds your daily discipline system step by step"},
 {"key":"newark","name":"Newark AI Audit","pain":"losing customers to competitors online",
  "benefit":"a full AI audit of your marketing","topic":"local business marketing",
  "price":"Free audit","audience":"Newark business owners","cta":"Tap the link — free audit",
  "scene":"customers searching online and choosing your competitor",
  "mechanism":"audits your marketing and ranks every fix"}]

def enqueue_next(key=None):
    """Enqueue next rotating product after the most recent queued/done job."""
    if key:
        prod=next(p for p in PRODUCTS if p["key"]==key)
    else:
        last=None
        for f in sorted(Q.glob("job-*.json"),key=lambda p:p.stat().st_mtime):
            try: last=json.loads(f.read_text())["product"].get("name")
            except Exception: pass
        idx=next((i for i,p in enumerate(PRODUCTS) if p["name"]==last),-1)
        prod=PRODUCTS[(idx+1)%len(PRODUCTS)]
    return enqueue({k:v for k,v in prod.items() if k!="key"})

def enqueue(product, when=None, channels=("outbox","shorts","reels","tiktok")):
    # Prevention gate (2026-12-28): never stack duplicates of a product
    # already queued (7 stale CFB duplicates accumulated 2026-12-27).
    for f in sorted(Q.glob("job-*.json")):
        try: old=json.loads(f.read_text())
        except Exception: continue
        if old.get("status")=="queued" and \
           old.get("product",{}).get("name")==product.get("name"):
            return {**old,"deduped":True}
    jid=f"job-{int(time.time()*1000)}"
    job={"id":jid,"product":product,"channels":list(channels),
         "run_at":when or datetime.now(timezone.utc).isoformat(),"status":"queued"}
    (Q/f"{jid}.json").write_text(json.dumps(job,indent=1)); return job

_STAGE_CUE=re.compile(r"\[[^\]]*\]|\*")
def _publish_text(text):
    """Spoken words only: strip TTS stage cues/emphasis (2026-12-28 gate:
    raw script was posted as caption verbatim, cues included)."""
    return re.sub(r"\s+"," ",_STAGE_CUE.sub(" ",engine.spoken(text or ""))).strip()
def _voice_gate(m, job):
    """VOICE HUMAN-EAR GATE (owner 2026-12-28, job-1798462706127 score95
    generic): named Muse voice_id + humanizer ear-pass bound to final
    sha256, or SEND_BACK before publish/DONE/report. Score never passes
    alone. Ear-pass source: variant, else job ear_pass_by_sha[sha]."""
    f=m["render"]["file"]; sha=voice_gate.file_sha256(f) if Path(f).exists() else m["render"].get("sha256")
    ep=m.get("humanizer_ear_pass") or (job.get("ear_pass_by_sha") or {}).get(sha) \
        or job.get("humanizer_ear_pass")
    ev={"is_ad":True,"voice":m.get("voice_evidence") or {},
        "final_file_sha256":sha,"humanizer_ear_pass":ep,
        "judge_voice_score":(m.get("score") or {}).get("overall"),
        "measured":m["render"].get("measured"),
        "google_key_unlock_ruling":job.get("google_key_unlock_ruling") is True}
    res=voice_gate.check_evidence(ev,"teccore-ads",final_path=f if Path(f).exists() else None)
    # SEND_BACK carryover by script-hash+route (Burtt 2026-12-28): same
    # script+route+final sha previously sent back stays SEND_BACK until
    # fresh independent ear-pass on a NEW final sha.
    ledger_p=ROOT/"voice_send_back_ledger.json"
    try: ledger=json.loads(ledger_p.read_text())
    except Exception: ledger={}
    key=voice_gate.carryover_key(m.get("script",""),
        (m.get("voice_evidence") or {}).get("route_id",""))
    prior=ledger.get(key)
    if prior and prior.get("final_file_sha256")==sha and res["verdict"]!="PASS":
        res["reasons"].append("voice_human_ear: SEND_BACK carryover script-hash+route, same final sha SEND_BACK")
    if res["verdict"]!="PASS":
        ledger[key]={"final_file_sha256":sha,"reasons":res["reasons"][:6],
                     "at":datetime.now(timezone.utc).isoformat()}
        ledger_p.write_text(json.dumps(ledger,indent=1))
        raise ValueError("VOICE GATE SEND_BACK "+" | ".join(res["reasons"]))
    return {"verdict":"PASS","voice_id":res["voice_id"],"final_file_sha256":sha,
            "humanizer":(ep or {}).get("name")}
def _text_fit_gate(m, job):
    """TEXT-FIT GATE (owner 2026-12-28 v6 words cut off, score 94):
    measured bbox + padding both sides inside 8% safe margins at
    phone size AND pixel proof re-run on the FINAL file, sha-bound,
    or SEND_BACK before publish/DONE/report. Score never passes."""
    f=m["render"]["file"]; ev=m["render"].get("text_fit") or m.get("text_fit")
    blocks=(ev or {}).get("blocks") or m["render"].get("text_blocks") or m.get("text_blocks")
    if not blocks:
        raise ValueError("TEXT FIT GATE SEND_BACK no measured text blocks evidence (readability score never substitutes)")
    if not Path(f).exists():
        raise ValueError("TEXT FIT GATE SEND_BACK final file missing, pixel proof impossible")
    res=text_fit_gate.check_final(f,blocks,score=(m.get("score") or {}).get("overall"))
    if ev and ev.get("final_file_sha256") and ev["final_file_sha256"]!=res["final_file_sha256"]:
        res["reasons"].append("text_fit: stored proof sha != final sha (rebuild voids proof) SEND_BACK")
        res["verdict"]="SEND_BACK"
    if res["verdict"]!="PASS":
        raise ValueError("TEXT FIT GATE SEND_BACK "+" | ".join(res["reasons"][:6]))
    return {"verdict":"PASS","final_file_sha256":res["final_file_sha256"],
            "measured_blocks":res["measured_blocks"],"frames":res["frames"]}

def _publish_ad(m, job):
    # Link ONLY from an existing verified product/job field; never invent
    # a destination. Absent verified source -> explicit null + flag.
    prod=job.get("product",{})
    link=next((prod[k] for k in ("link","url","destination_url") if prod.get(k)),None)
    if link is not None and not re.match(r"https?://\S+$",str(link)):
        raise ValueError(f"PUBLISH GATE SEND_BACK invalid destination link: {link!r}")
    ad={"file":m["render"]["file"],"title":_publish_text(m.get("hook")),
        "hook":m["hook"],"caption":_publish_text(m.get("script")),
        "link":link,"link_status":"verified" if link else "missing-verified-source",
        "score":m["score"]["overall"],"text_fit_gate":_text_fit_gate(m,job),"voice_gate":_voice_gate(m,job),
        "ab_group":m.get("ab_group"),
        "test_variable":m.get("test_variable"),"prompt_version":m.get("prompt_version")}
    # Prevention gate: nothing publish-dirty may be written as ready.
    if not ad["title"] or not ad["caption"] or _STAGE_CUE.search(ad["title"]+ad["caption"]):
        raise ValueError("PUBLISH GATE SEND_BACK title/caption empty or stage cues remain")
    return ad

def publish(pkg, job):
    """Export publish-ready packages per channel; live-post only with real creds."""
    res=[]; ads=[_publish_ad(m,job) for m in pkg["rendered"]]
    for ch in job["channels"]:
        manifest={"channel":ch,"product":job["product"].get("name"),
          "ads":ads,
          "status":"ready","note":"draft — owner approves any ad spend"}
        if ch=="meta" and not os.environ.get("META_ACCESS_TOKEN"):
            manifest["status"]="draft-no-token"
        p=OUT/f"{job['id']}-{ch}.json"; p.write_text(json.dumps(manifest,indent=1))
        res.append({"channel":ch,"manifest":str(p),"status":manifest["status"]})
    return res

def validate_packet(job_id):
    """Prevention gate (2026-12-28 Priya): voice-first v4 packet must be
    provably dispatchable before encode dispatch, else exact missing
    pieces named (never silent stall / unbundled TERMINAL_SEND_BACK).
    Dispatchable = renders-v4/<job>/variants.json with exactly top-3
    PRECHECK_PASS >90 carrying v5 single-pass named-voice evidence
    (edge_tts_used False) + committed voice file present, sha matches
    evidence file. Ear-pass/publish gates still apply post-encode."""
    import hashlib
    d=ROOT/"renders-v4"/job_id; reasons=[]; ads=[]
    try: data=json.loads((d/"variants.json").read_text())
    except Exception as e: return {"job_id":job_id,"dispatchable":False,
        "reasons":[f"variants.json missing/unreadable: {e}"],"ads":[]}
    voiced=[v for v in data.get("variants",[]) if v.get("voice_evidence")]
    if len(voiced)!=3: reasons.append(f"voiced variants {len(voiced)}/3")
    for v in voiced:
        ev=v["voice_evidence"]; vf=d/f"ad-{v['id']}.voice.mp3"
        ok=True
        if (v.get("score") or {}).get("overall",0)<=90: ok=False; reasons.append(f"{v['id']} score<=90")
        if ev.get("route_id")!=engine.ROUTE_V5 or ev.get("synth_mode")!="single_pass" \
           or ev.get("per_phrase_synth") is not False or ev.get("edge_tts_used") is not False \
           or not ev.get("voice_id"): ok=False; reasons.append(f"{v['id']} voice evidence not v5 single-pass named")
        if not vf.exists() or vf.stat().st_size<10000: ok=False; reasons.append(f"{v['id']} voice file missing/small")
        else:
            try: ef=json.loads((d/f"ad-{v['id']}.evidence.json").read_text())
            except Exception: ef={}
            if ef.get("voice_sha256")!=hashlib.sha256(vf.read_bytes()).hexdigest():
                ok=False; reasons.append(f"{v['id']} voice sha != evidence sha")
        ads.append({"id":v["id"],"score":(v.get("score") or {}).get("overall"),
                    "voice_id":ev.get("voice_id"),"ok":ok})
    return {"job_id":job_id,"dispatchable":not reasons,"reasons":reasons,"ads":ads,
            "route":"gh workflow run adforge-v4-render.yml -f job="+job_id}

def run_job(job,s):
    # Prevention gate (2026-12-27): on this box local raw ffmpeg renders
    # are SIGTERMed by the heavy-lock watchdog (empty RuntimeError,
    # job requeues forever). Fail fast before voice synth with the
    # intended GitHub route (README "Render route"); CI renders local.
    if os.environ.get("GITHUB_ACTIONS")!="true" and \
       os.environ.get("ADFORGE_ALLOW_LOCAL_RENDER")!="1" and \
       (ROOT.parent/"pipeline-core"/"heavy_lock.py").exists():
        key=next((p["key"] for p in PRODUCTS
                  if p["name"]==job["product"].get("name")),"sovereign")
        # v4: GitHub tick retired (no tts route there, edge-tts banned).
        # Sanctioned route: local tick inside heavy_lock admission.
        # Prevention gate (2026-12-28 19:54 ET run): heavy_lock now
        # returns LOCAL_HEAVY_BLOCKED_GITHUB_ONLY (exit 78, unbundled
        # packet TERMINAL_SEND_BACK) and the GitHub tick route is
        # retired (v4: no tts route there, edge-tts banned). Do not
        # loop either route; job stays queued until a bundled
        # dispatch / voice-first v4 encode packet exists.
        pkt=validate_packet(job["id"])
        raise RuntimeError("LOCAL_HEAVY_BLOCKED_GITHUB_ONLY: local tick "
            "blocked, GitHub tick retired v4 (no tts route, edge-tts banned); "
            f"adforge-{key} packet dispatchable={pkt['dispatchable']} "
            f"reasons={pkt['reasons']}; sanctioned route: {pkt.get('route','bundle voice-first packet first')} "
            "(encode only, ear-pass gate post-encode)")
    pkg=engine.package(job["product"], OUT/job["id"], n=12, render_top=3,
                       image=job["product"].get("image_file",""))
    passed=[v for v in pkg["variants"] if v["score"]["verdict"]=="PRECHECK_PASS"]
    pub=publish(pkg,job)  # voice gate inside; SEND_BACK raises, never done/ready
    s["jobs"][job["id"]]={"status":"done","variants":len(pkg["variants"]),
        "pass":len(passed),"rendered":len(pkg["rendered"]),
        "top_score":pkg["variants"][0]["score"]["overall"] if pkg["variants"] else 0,
        "publish":pub,"at":datetime.now(timezone.utc).isoformat()}
    return s["jobs"][job["id"]]

def analytics(s, rows):
    """rows: [{hook,framework,ctr,views}] -> lessons feed next generation."""
    if not rows: return s
    best=max(rows,key=lambda r:r.get("ctr",0))
    s["lessons"].append({"at":datetime.now(timezone.utc).isoformat(),
        "winner_framework":best.get("framework"),"winner_hook":best.get("hook"),
        "ctr":best.get("ctr")})
    s["analytics"]["rows"]=s["analytics"].get("rows",0)+len(rows)
    return s

def tick():
    s=state(); now=datetime.now(timezone.utc); did=0
    for f in sorted(Q.glob("job-*.json")):
        try: job=json.loads(f.read_text())
        except Exception as e:
            # Prevention gate (2026-12-28): corrupt queue file was
            # silently skipped forever (0-byte job-1798399849648).
            # Quarantine-mark it (no deletion) so state is visible.
            f.write_text(json.dumps({"id":f.stem,"status":"quarantined",
                "error":f"corrupt queue json: {e}"},indent=1)); continue
        if job.get("status")!="queued": continue
        if datetime.fromisoformat(job["run_at"].replace("Z","+00:00"))>now: continue
        job["status"]="running"; f.write_text(json.dumps(job,indent=1))
        try:
            run_job(job,s); job["status"]="done"; did+=1
        except Exception as e:
            # Voice-gate SEND_BACK never requeues silently (2026-12-28):
            # visible send_back until named-voice + ear-pass evidence lands.
            job["status"]="send_back" if ("VOICE GATE SEND_BACK" in str(e) or "TEXT FIT GATE SEND_BACK" in str(e)) else "queued"
            job["error"]=str(e)[:500]
            traceback.print_exc()
        f.write_text(json.dumps(job,indent=1))
    save(s); return {"processed":did,"heartbeat":s["heartbeat"]}

def watchdog(max_age_min=30):
    s=state(); hb=s.get("heartbeat")
    if not hb: return {"ok":False,"reason":"never ran"}
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(hb)).total_seconds()/60
    # Prevention gate (2026-12-28): voice/text-fit lists were the same
    # list object, masking which gate failed. Track separately; a
    # missing gate stamp (legacy manifest) still counts as not PASS.
    bad_v=[]; bad_t=[]
    for f in sorted(OUT.glob("job-*.json")):
        try: man=json.loads(f.read_text())
        except Exception: continue
        if any((ad.get("voice_gate") or {}).get("verdict")!="PASS"
               for ad in man.get("ads",[])): bad_v.append(f.name)
        if any((ad.get("text_fit_gate") or {}).get("verdict")!="PASS"
               for ad in man.get("ads",[])): bad_t.append(f.name)
    return {"ok":age<=max_age_min and not bad_v and not bad_t,
            "age_min":round(age,1),
            "voice_gate_send_back_manifests":bad_v,
            "text_fit_gate_send_back_manifests":bad_t}

if __name__=="__main__":
    # Prevention gate (2026-12-27): --help/unknown args must never tick
    # (previously any unrecognized arg fell through to tick()).
    if len(sys.argv)>1 and sys.argv[1] in ("-h","--help","help"):
        print("usage: automation.py [tick|watchdog|packet-validate <job-id>|enqueue-next [cfb|sovereign|newark]|loop]")
    elif len(sys.argv)>1 and sys.argv[1]=="packet-validate":
        r=validate_packet(sys.argv[2]); print(json.dumps(r)); sys.exit(0 if r["dispatchable"] else 3)
    elif len(sys.argv)>1 and sys.argv[1]=="watchdog": print(json.dumps(watchdog()))
    elif len(sys.argv)>1 and sys.argv[1]=="enqueue-next":
        print(json.dumps(enqueue_next(sys.argv[2] if len(sys.argv)>2 else None)))
    elif len(sys.argv)>1 and sys.argv[1]=="loop":
        while True:
            print(tick(),flush=True); time.sleep(60)
    elif len(sys.argv)==1 or sys.argv[1]=="tick": print(json.dumps(tick()))
    else:
        print(f"unknown command: {sys.argv[1]}",file=sys.stderr); sys.exit(2)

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
import engine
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
        "score":m["score"]["overall"],"ab_group":m.get("ab_group"),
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
        raise RuntimeError("LOCAL_HEAVY_BLOCKED: run tick inside heavy-lock: "
            "ADFORGE_ALLOW_LOCAL_RENDER=1 python3 "
            "~/workspace/pipeline-core/heavy_lock.py long "
            f"adforge-{key} -- python3 automation.py tick")
    pkg=engine.package(job["product"], OUT/job["id"], n=12, render_top=3,
                       image=job["product"].get("image_file",""))
    passed=[v for v in pkg["variants"] if v["score"]["verdict"]=="PASS"]
    pub=publish(pkg,job)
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
            job["status"]="queued"; job["error"]=str(e)[:300]  # retry next tick
            traceback.print_exc()
        f.write_text(json.dumps(job,indent=1))
    save(s); return {"processed":did,"heartbeat":s["heartbeat"]}

def watchdog(max_age_min=30):
    s=state(); hb=s.get("heartbeat")
    if not hb: return {"ok":False,"reason":"never ran"}
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(hb)).total_seconds()/60
    return {"ok":age<=max_age_min,"age_min":round(age,1)}

if __name__=="__main__":
    # Prevention gate (2026-12-27): --help/unknown args must never tick
    # (previously any unrecognized arg fell through to tick()).
    if len(sys.argv)>1 and sys.argv[1] in ("-h","--help","help"):
        print("usage: automation.py [tick|watchdog|enqueue-next [cfb|sovereign|newark]|loop]")
    elif len(sys.argv)>1 and sys.argv[1]=="watchdog": print(json.dumps(watchdog()))
    elif len(sys.argv)>1 and sys.argv[1]=="enqueue-next":
        print(json.dumps(enqueue_next(sys.argv[2] if len(sys.argv)>2 else None)))
    elif len(sys.argv)>1 and sys.argv[1]=="loop":
        while True:
            print(tick(),flush=True); time.sleep(60)
    elif len(sys.argv)==1 or sys.argv[1]=="tick": print(json.dumps(tick()))
    else:
        print(f"unknown command: {sys.argv[1]}",file=sys.stderr); sys.exit(2)

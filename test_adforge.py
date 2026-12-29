import sys; sys.path.insert(0,'/home/hatch/workspace/adforge')
import engine, automation
p={"name":"Closed for Business Scorecard","pain":"guessing why sales are flat",
"benefit":"a clear score and fix list","topic":"small business growth","price":"Free",
"audience":"small business owners","cta":"Tap the link — it's free"}
vs=engine.variants(p,10); assert len(vs)==10
assert vs[0]["score"]["overall"]>90, vs[0]["score"]
assert all(c["text"] for v in vs for c in v["captions"])
assert " --> " in engine.srt(vs[0]["captions"])
job=automation.enqueue(p); assert job["status"]=="queued"
print("PASS top",vs[0]["score"],"pass",sum(v["score"]["verdict"]=="PASS" for v in vs),"/10")
# v3 lively CTR (owner 2026-12-27)
for prod in automation.PRODUCTS:
    vs12=engine.variants({k:v for k,v in prod.items() if k!="key"},12)
    assert len(vs12)==12 and all(v["prompt_version"].startswith("adforge-v6-fullbleed") for v in vs12)
    assert {v["ab_group"] for v in vs12}=={"A","B"}
    for v in vs12[:3]:
        parts={k:x for k,x in v["score"].items() if isinstance(x,(int,float)) and k!="overall"}
        assert min(parts.values())>90 and v["score"]["overall"]>90, (prod["key"],v["score"])
        assert "ctr_curiosity" in parts and "liveliness" in parts and parts["human_ness"]>90
print("PASS v4 humanized 12 variants x3 products, top3 every part >90 incl human_ness")

# v4 fail-closed voice: no edge-tts synth route anywhere in engine
src=open("/home/hatch/workspace/adforge/engine.py").read()
assert "edge-tts\"," not in src and "[\"edge-tts\"" not in src and "en-US-ChristopherNeural" not in src
assert "beat-bed" not in src and "aevalsrc" not in src  # no beat bed between words
assert engine.human_ness("The store closed because of debt. The shelves became empty over time. Customers stopped coming to the store.")<=90
print("PASS v4 no edge-tts route, no beat bed, robotic script SEND_BACK")

# Publish-clean gate (2026-12-28): caption/title carry spoken words only,
# link only from verified product field, else explicit null + flag.
import json as _json, pathlib as _pl, tempfile as _tf
with _tf.TemporaryDirectory() as _td:
    _out=automation.OUT; automation.OUT=_pl.Path(_td)
    try:
        _job={"id":"job-test","product":{"name":"Newark AI Audit"},"channels":["outbox"]}
        _pkg={"rendered":[{"render":{"file":"/x/ad.mp4"},"hook":"Hook *here*.",
          "script":"Hook here. [pause 380ms] Tap the link. [breath] *Now*.",
          "score":{"overall":95},"ab_group":"A","test_variable":"hook","prompt_version":"t"}]}
        automation.publish(_pkg,_job)
        _ad=_json.loads((_pl.Path(_td)/"job-test-outbox.json").read_text())["ads"][0]
        assert _ad["caption"]=="Hook here. Tap the link. Now.", _ad
        assert _ad["title"]=="Hook here." and _ad["link"] is None
        assert _ad["link_status"]=="missing-verified-source"
    finally: automation.OUT=_out
print("PASS publish-clean gate: cues/emphasis stripped, title set, unverified link null")

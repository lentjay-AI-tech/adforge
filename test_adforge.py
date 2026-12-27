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
    assert len(vs12)==12 and all(v["prompt_version"].startswith("adforge-v3") for v in vs12)
    assert {v["ab_group"] for v in vs12}=={"A","B"}
    for v in vs12[:3]:
        parts={k:x for k,x in v["score"].items() if isinstance(x,int) and k!="overall"}
        assert min(parts.values())>90 and v["score"]["overall"]>90, (prod["key"],v["score"])
        assert "ctr_curiosity" in parts and "liveliness" in parts
print("PASS v3 lively-ctr 12 variants x3 products, top3 every part >90")

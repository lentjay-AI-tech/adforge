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

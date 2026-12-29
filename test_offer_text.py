#!/usr/bin/env python3
"""Prevention gate (2026-12-29): burned-in offer text is per-job/product.

Regression: engine.render hardcoded 'FREE SCORE + FIX LIST' sub/badge for
every product, which would ship the $299 Sovereign System claiming free.
CFB free Scorecard text must stay byte-identical; paid offers must show
their price and never FREE; a paid offer carrying FREE text SEND_BACKs.
Also pins the encode loudness contract: post-render trim to -14 +/-0.4
LUFS, TP <= -1, measured on the final file (voice LUFS may start low)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import engine

CFB = {"name": "Closed for Business Scorecard", "price": "Free",
       "benefit": "a clear score and fix list"}
SOV = {"name": "The Sovereign System", "price": "$299",
       "benefit": "a daily system for focus and strength"}

# CFB unchanged, with and without the job product dict
for prod in (CFB, None):
    o = engine.offer_text({"product": CFB["name"], "cta": "Tap the link — it's free"}, prod)
    assert o["sub"] == "FREE SCORE + FIX LIST", o
    assert o["badge"] == ["WATCH THIS", "FREE SCORE", "FIX LIST INSIDE", "TAP THE LINK"], o
    assert not o["paid"], o
print("PASS CFB free Scorecard offer text unchanged")

# Sovereign $299: price burned in, no FREE anywhere, both routes
v = {"product": SOV["name"], "cta": "Tap the link to start — $299",
     "thumbnail_spec": {"sub": "THE SOVEREIGN SYSTEM — $299"}}
for prod in (SOV, None):
    o = engine.offer_text(v, prod)
    assert o["paid"] and o["price"] == "$299", o
    assert "$299" in o["sub"] and "$299" in o["badge"], o
    assert "FREE" not in " ".join([o["sub"]] + o["badge"]), o
print("PASS Sovereign $299 offer text, no FREE")

# Real packet: all 3 variants resolve to $299 offer text
job = pathlib.Path(__file__).parent / "renders-v4/job-1798549369177/variants.json"
if job.exists():
    data = json.loads(job.read_text())
    assert len(data["variants"]) == 3
    for var in data["variants"]:
        o = engine.offer_text(var, data["product"])
        assert o["sub"] == "$299 — A DAILY SYSTEM FOR FOCUS AND STRENGTH", o  # duplicate-center cure: name only on product line
        assert "FREE" not in " ".join([o["sub"]] + o["badge"]), o
    print("PASS job-1798549369177 packet 3/3 offer text $299")

# Gate: paid offer explicitly carrying FREE text SEND_BACKs, as does a
# burned price that disagrees with the job price
for bad in ({"product": SOV["name"], "offer": {"price": "$299", "sub": "FREE SCORE + FIX LIST",
                                               "badge": ["FREE SCORE"]}},
            {"product": SOV["name"], "offer": {"price": "$299", "sub": "ONLY $99",
                                               "badge": ["$99"]}}):
    try:
        engine.offer_text(bad, SOV)
        raise AssertionError(f"offer gate must SEND_BACK {bad}")
    except RuntimeError as e:
        assert "OFFER GATE SEND_BACK" in str(e), e
print("PASS offer gate SEND_BACK paid+FREE / wrong price")

# Loudness contract pinned in the encode path (trim + measured gate)
src = (pathlib.Path(__file__).parent / "engine.py").read_text()
assert "_target=-13.2" in src and "_target+(-14.0-_m[\"lufs\"])" in src  # adaptive trim, fixed target overshot -13.49 run 52532676231
assert "-14.4<=_m[\"lufs\"]<=-13.6" in src        # -14 +/-0.4 final gate
assert "(_m[\"true_peak_dbtp\"] or 0)<=-1.0" in src
assert "AUDIO GATE SEND_BACK measured LUFS" in src
print("PASS encode loudnorm trim + -14+/-0.4 / TP<=-1 measured gate pinned")
print("ALL PASS test_offer_text")

#!/usr/bin/env python3
"""Prevention gate (Ken Burns/Walter Murch, Thelma SEND_BACK 6/6
2026-12-29): static text card, no presenter/product/scene, truncated
headlines, duplicate Sovereign center line, pink off-brand.
Gate: scene-change count + avg cut 2-4s, presenter/footage presence,
product-card scenes, asset variety, headline == full spoken hook,
sub never repeats product name, no pink palette. Real packets 6/6
must pass; each defect class must SEND_BACK."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import engine
ROOT = pathlib.Path(__file__).parent
assert all("ff5d8f" not in a for _, a in engine.PALETTES), "pink palette"
for job in ("job-1798467216722", "job-1798549369177"):
    data = json.loads((ROOT / f"renders-v4/{job}/variants.json").read_text())
    n = 0
    for v in data["variants"]:
        if not v.get("voice_evidence"):
            continue
        dur = v["render"]["seconds"] if v.get("render") else 48
        scenes = engine.scene_plan(v, dur)
        offer = engine.offer_text(v, data["product"])
        reasons = engine.visual_gate(v, scenes, dur, offer)
        assert not reasons, (job, v["id"], reasons)
        assert v["headline"] == v["hook"], (v["id"], "truncated headline")
        assert 2.0 <= dur / len(scenes) <= 4.0
        assert sum(s["presenter"] for s in scenes) == len(scenes)
        assert sum(s["product_card"] for s in scenes) >= 3
        assert len({s["asset"] for s in scenes}) >= 4
        for a in {s["asset"] for s in scenes}:
            assert (ROOT / "assets/cinematic" / a).exists(), a
        print(f"PASS visual {job} {v['id']} scenes={len(scenes)} cuts={len(scenes)-1} "
              f"avg={dur/len(scenes):.2f}s presenter={len(scenes)}/{len(scenes)} "
              f"product={sum(s['product_card'] for s in scenes)} headline=full-hook sub={offer['sub']!r}")
        n += 1
    assert n == 3, (job, n)
# Negative: every defect class SEND_BACKs
data = json.loads((ROOT / "renders-v4/job-1798467216722/variants.json").read_text())
v = dict(next(x for x in data["variants"] if x.get("voice_evidence")))
dur = 48; scenes = engine.scene_plan(v, dur); offer = engine.offer_text(v, data["product"])
assert engine.visual_gate({**v, "headline": v["hook"][:30]}, scenes, dur, offer), "truncated"
assert engine.visual_gate(v, scenes[:2], dur, offer), "static card / slow cuts"
assert engine.visual_gate(v, [dict(s, presenter=False, asset="") for s in scenes], dur, offer), "no presenter"
assert engine.visual_gate(v, [dict(s, product_card=False) for s in scenes], dur, offer), "no product"
assert engine.visual_gate(v, [dict(s, asset="owner-city.jpg") for s in scenes], dur, offer), "one asset"
sov = {"product": "The Sovereign System"}
assert engine.visual_gate({**v, **sov}, scenes, dur, {"sub": "THE SOVEREIGN SYSTEM — $299"}), "duplicate center"
print("PASS visual gate SEND_BACK truncated/static/no-presenter/no-product/one-asset/duplicate-center")
# Engine wiring: cinematic plates, thumbnail, no headline truncation in source
src = (ROOT / "engine.py").read_text()
assert "headline\":hook" in src and "[:60]" not in src.split("def variants")[1].split("def spoken")[0]
assert "v6-fullbleed-presenter+per-product-ui" in src and "-thumb.jpg" in src and "VISUAL GATE SEND_BACK" in src
assert "_head_lines = text_fit_gate.wrap_measured" in src
# v6 negatives: overlap / caption size / void / avatar / fixed grid / wrong-product UI
blocks=[{"role":"headline","lines":["WAIT"],"font_size":72,"font_path":engine.FONT,"y":96,"padding":0},
 {"role":"headline_small","lines":["X"],"font_size":34,"font_path":engine.FONT,"y":96,"padding":0},
 {"role":"caption","lines":["hello world"],"font_size":60,"font_path":engine.FONT,"y":430,"padding":3,"scale":engine.CAPTION_POP},
 {"role":"sub","text":"FREE SCORE + FIX LIST","font_size":40,"font_path":engine.FONT,"y":1440,"padding":0},
 {"role":"badge","lines":["FREE SCORE"],"alternating":True,"font_size":46,"font_path":engine.FONT,"y":1520,"padding":14},
 {"role":"cta","text":"TAP THE LINK","font_size":52,"font_path":engine.FONT,"y":1670,"padding":28}]
assert not engine.visual_gate(v, scenes, dur, offer, blocks=blocks), "v6 clean blocks"
bad=[dict(b) for b in blocks]; bad[4]=dict(bad[4], y=1440)
assert any("overlap" in r for r in engine.visual_gate(v, scenes, dur, offer, blocks=bad)), "badge/sub overlap"
bad=[dict(b) for b in blocks]; bad[2]=dict(bad[2], font_size=28, y=1320)
assert any("caption" in r for r in engine.visual_gate(v, scenes, dur, offer, blocks=bad)), "caption 28px low"
assert engine.visual_gate(v, [dict(x, full_bleed=False, coverage=0.6) for x in scenes], dur, offer), "void"
assert engine.visual_gate({**v, "avatar": "maya"}, scenes, dur, offer), "avatar mismatch"
assert engine.visual_gate(v, [dict(x, seconds=3.18) for x in scenes], dur, offer), "fixed grid"
assert engine.visual_gate(v, [dict(x, ui="routine") for x in scenes], dur, offer), "wrong-product UI"
print("PASS v6 gates SEND_BACK overlap/caption28/void/avatar/fixed-grid/wrong-UI")
print("ALL PASS test_visual_gate v6 full-bleed 6/6")

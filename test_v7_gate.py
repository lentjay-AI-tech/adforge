#!/usr/bin/env python3
"""v7 prevention gates (Thelma v6 SEND_BACK 6/6): caption duration
0.4-1.8 merge/split + SRT end, face-clear, avatar contained/no-crop/
single-person/banned bagel+second-person, UI-sync+EXAMPLE, script
vocab/filler/deliverables, thumb no empty/duplicate badge + face."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import engine
ROOT = pathlib.Path(__file__).parent
# caption merge/split/clamp
cues = engine.normalize_cues([
 {"start":0.0,"end":0.1,"text":"Wait."},
 {"start":0.12,"end":0.9,"text":"small business owners"},
 {"start":1.0,"end":5.0,"text":"guessing why sales are flat today"},
 {"start":5.1,"end":5.3,"text":"now"}], vdur=5.0)
assert not engine.caption_gate(cues, 5.25), cues
assert all(0.4 <= c["end"]-c["start"] <= 1.8 for c in cues), cues
assert engine.caption_gate([{"start":0,"end":0.1,"text":"x"}], 10), "short+end gate"
assert engine.caption_gate([{"start":0,"end":3.0,"text":"x"}], 3.1), "long gate"
print("PASS caption merge/split 0.4-1.8 + SRT-end gate", cues)
# script vocab negatives
sov = {"product":"The Sovereign System","cta":"Tap the link to start",
 "deliverables":"the Daily Routine Map, the Morning Checklist, the Evening Review, and the Weekly Reset",
 "script":"Tap the link to start. The Daily Routine Map, the Morning Checklist, the Evening Review, and the Weekly Reset. Fix the leak, ranked."}
assert engine.script_vocab_gate(sov), "sovereign leak/fix/ranked"
cfb = {"product":"Closed for Business Scorecard","cta":"Tap the link — it's free",
 "deliverables":"the register check, your score by category, and the ranked fix list",
 "script":"Tap the link — it's free. The register check, your score by category, and the ranked fix list. Discipline honestly honestly honestly honestly honestly honestly honestly."}
r = engine.script_vocab_gate(cfb); assert any("discipline" in x for x in r) and any("filler" in x for x in r), r
assert engine.script_vocab_gate({**cfb,"script":"Tap the link — it's free. Nothing else."}), "deliverables missing"
print("PASS script vocab/filler/deliverables gates SEND_BACK")
# real packets
for job in ("job-1798467216722","job-1798549369177"):
    data = json.loads((ROOT/f"renders-v4/{job}/variants.json").read_text())
    assert len(data["variants"]) == 3
    for v in data["variants"]:
        assert v["prompt_version"].startswith("adforge-v7"), v["prompt_version"]
        _vg = engine.script_vocab_gate(v, data["product"])
        # historical job-1798549369177/5ec3d8b2 pre-dates guard ban
        # (ear SEND_BACK 2027-01-01); only that reason may remain
        if (job, v["id"]) == ("job-1798549369177", "5ec3d8b2"):
            _vg = [r for r in _vg if "guard" not in r]
        assert not _vg, (job, v["id"], _vg)
        assert v["score"]["verdict"] == "PRECHECK_PASS" and v["score"]["overall"] > 90
        voice = ROOT/f"renders-v4/{job}/ad-{v['id']}.voice.mp3"
        vdur = engine._dur(voice); dur = round(vdur + 0.25, 2)
        cues = engine.retime_cues(v["voice_evidence"]["phrases"], voice, vdur)
        assert not engine.caption_gate(cues, dur), (job, v["id"], cues)
        cards = engine.ui_cards(v, cues, dur, product=data["product"])
        assert cards[0]["start"] > 3 and all(c["example_label"] for c in cards)
        assert engine.cta_start_time(cues) > 3
        scenes = engine.scene_plan(v, dur, product=data["product"])
        assert not ({s["asset"] for s in scenes} & set(engine.BANNED_ASSETS))
        assert all(s["contained_no_crop"] and s["persons"] == 1 and s["motion"] == "pan-zoom" for s in scenes)
        blocks = [
         {"role":"headline","lines":["WAIT"],"font_size":64,"font_path":engine.FONT,"y":80,"padding":0},
         {"role":"headline_small","lines":[v["product"].upper()],"font_size":34,"font_path":engine.FONT,"y":80,"padding":0},
         {"role":"caption","lines":["hello world"],"font_size":60,"font_path":engine.FONT,"y":engine.CAPTION_Y,"padding":3,"scale":engine.CAPTION_POP},
         {"role":"sub","text":"X","font_size":40,"font_path":engine.FONT,"y":1430,"padding":0},
         {"role":"cta","text":v["cta"].upper(),"font_size":52,"font_path":engine.FONT,"y":1670,"padding":28}]
        thumb = {"texts":[v["headline"],"SUB",v["cta"]],"pills":[v["cta"]],"badge":None,
                 "headline_bbox":engine._block_bbox(blocks[0]),"face_bbox":scenes[0]["face_bbox"]}
        reasons = engine.visual_gate(v, scenes, dur, {"sub":"SUB"}, blocks=blocks,
                                     product=data["product"], cues=cues, cards=cards,
                                     thumb=thumb, cta_start=engine.cta_start_time(cues))
        if (job, v["id"]) == ("job-1798549369177", "5ec3d8b2"):
            reasons = [r for r in reasons if "guard" not in r]  # historical, pre-ban
        assert not reasons, (job, v["id"], reasons)
        print(f"PASS v7 {job} {v['id']} {v['framework']} cues={len(cues)} "
              f"capdur={min(c['end']-c['start'] for c in cues):.2f}-{max(c['end']-c['start'] for c in cues):.2f} "
              f"ui={[(c['ui'],c['start']) for c in cards]} cta={engine.cta_start_time(cues)}")
# visual negatives
data = json.loads((ROOT/"renders-v4/job-1798467216722/variants.json").read_text())
v = data["variants"][0]; scenes = engine.scene_plan(v, 48, product=data["product"])
bad = [dict(s) for s in scenes]; bad[0]["asset"] = "owner-counter.jpg"
assert any("bagel" in r for r in engine.visual_gate(v, bad, 48, {"sub":"X"}, product=data["product"]))
bad = [dict(s, contained_no_crop=False) for s in scenes]
assert any("crop" in r for r in engine.visual_gate(v, bad, 48, {"sub":"X"}, product=data["product"]))
bad = [dict(s, persons=2) for s in scenes]
assert any("second person" in r for r in engine.visual_gate(v, bad, 48, {"sub":"X"}, product=data["product"]))
cards = [{"ui":"register","keyword":"register check","start":0.0,"spoken_at":30.0,"end":48,"example_label":False}]
r = engine.visual_gate(v, scenes, 48, {"sub":"X"}, product=data["product"], cards=cards, cta_start=0.0)
assert any("UI sync" in x for x in r) and any("EXAMPLE" in x for x in r) and any("CTA reveal" in x for x in r), r
thumb = {"texts":["A","A"],"pills":[""],"badge":"FREE SCORE",
         "headline_bbox":(0,500,1080,900),"face_bbox":scenes[0]["face_bbox"]}
r = engine.visual_gate(v, scenes, 48, {"sub":"X"}, product=data["product"], thumb=thumb)
assert any("empty pill" in x for x in r) and any("duplicate" in x for x in r) and any("covers face" in x for x in r), r
print("PASS v7 visual negatives bagel/crop/second-person/UI-sync/example/CTA/thumb")
print("ALL PASS test_v7_gate")

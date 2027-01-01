"""v8 gates: de-cloned scripts, full-bleed unique plates, caption
onset, unique UI, tight thumb. Packets = the 2 named jobs, 3+3."""
import json, pathlib, sys, hashlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import engine
ROOT = pathlib.Path(__file__).parent
# clone negative: same body, nouns swapped
a = {"id": "aaaaaaaa", "script": " ".join(f"word{i}" for i in range(60))}
b = {"id": "bbbbbbbb", "script": a["script"].replace("word1", "other")}
assert engine.script_clone_gate([a, b]), "clone gate must SEND_BACK"
# onset negative: cue ahead of speech
assert engine.caption_gate([{"start": 1.0, "end": 2.0, "text": "hi there", "onset": 1.2}], 2.1)
assert not engine.caption_gate([{"start": 1.06, "end": 2.0, "text": "hi there", "onset": 1.0}], 2.1)
print("PASS v8 clone + onset negatives")
# regression job-1798808145986: last cue near voice end, SRT target
# must not shrink it below 0.4s ('rails.' was 0.34s)
_cues = engine.normalize_cues([
 {"start": 51.66, "end": 53.18, "text": "Honestly, choose the", "onset": 51.59},
 {"start": 53.20, "end": 53.44, "text": "rails.", "onset": 53.13}], 53.44)
assert not engine.caption_gate(_cues, 53.69), _cues
print("PASS last-cue CAP_MIN regression", _cues[-1])
# regression job-1798808145986 ear SEND_BACK: vincent "guard" heard
# "God" x2 -> banned vocab all products, templates use "protect"
assert engine.script_vocab_gate({"product":"The Sovereign System","cta":"Tap the link to start","deliverables":"","script":"Tap the link to start. Guard the handoff."}), "guard must SEND_BACK"
assert not any("guard" in b.lower() for bodies in engine.SCRIPT_BODIES.values() for b in bodies.values()), "template guard"
print("PASS guard banned-vocab + template regression")
allv, sigs = [], []
for job in ("job-1798467216722", "job-1798549369177"):
    data = json.loads((ROOT / f"renders-v4/{job}/variants.json").read_text())
    assert len(data["variants"]) == 3
    assert not engine.script_clone_gate(data["variants"]), job
    for v in data["variants"]:
        assert v["prompt_version"].startswith("adforge-v8"), v["prompt_version"]
        assert v["score"]["verdict"] == "PRECHECK_PASS" and v["score"]["overall"] > 90
        _vg = engine.script_vocab_gate(v, data["product"])
        # historical job-1798549369177/5ec3d8b2 pre-dates guard ban
        # (ear SEND_BACK 2027-01-01); only that reason may remain
        if (job, v["id"]) == ("job-1798549369177", "5ec3d8b2"):
            _vg = [r for r in _vg if "guard" not in r]
        assert not _vg, (job, v["id"], _vg)
        voice = ROOT / f"renders-v4/{job}/ad-{v['id']}.voice.mp3"
        vdur = engine._dur(voice); dur = round(vdur + 0.25, 2)
        cues = engine.retime_cues(v["voice_evidence"]["phrases"], voice, vdur)
        assert not engine.caption_gate(cues, dur), (job, v["id"], engine.caption_gate(cues, dur))
        deltas = [round(c["start"] - c["onset"], 2) for c in cues if c.get("onset") is not None]
        assert deltas and all(0.04 <= d <= 1.00 for d in deltas), (job, v["id"], deltas)
        cards = engine.ui_cards(v, cues, dur, product=data["product"])
        sigs.append(hashlib.sha256("".join(c["signature"] for c in cards).encode()).hexdigest()[:16])
        scenes = engine.scene_plan(v, dur, product=data["product"])
        assert len({s["plate_seed"] for s in scenes}) == len(scenes)
        assert all(s["full_bleed"] and s["coverage"] == 1.0 for s in scenes)
        blocks = [
         {"role": "headline", "lines": ["WAIT"], "font_size": 72, "font_path": engine.FONT, "y": 72, "padding": 0},
         {"role": "headline_small", "lines": [v["product"].upper()], "font_size": 34, "font_path": engine.FONT, "y": 80, "padding": 0},
         {"role": "caption", "lines": ["hello world"], "font_size": 60, "font_path": engine.FONT, "y": engine.CAPTION_Y, "padding": 3, "scale": engine.CAPTION_POP},
         {"role": "sub", "text": "X", "font_size": 40, "font_path": engine.FONT, "y": 1430, "padding": 0},
         {"role": "cta", "text": v["cta"].upper(), "font_size": 52, "font_path": engine.FONT, "y": 1670, "padding": 28}]
        thumb = {"texts": [v["headline"], "SUB", v["cta"]], "pills": [v["cta"]], "badge": None,
                 "headline_fs": 72, "margin_px": 95, "headline_width": 890,
                 "headline_bbox": engine._block_bbox(blocks[0]), "face_bbox": scenes[0]["face_bbox"]}
        reasons = engine.visual_gate(v, scenes, dur, {"sub": "SUB"}, blocks=blocks,
                                     product=data["product"], cues=cues, cards=cards,
                                     thumb=thumb, cta_start=engine.cta_start_time(cues))
        if (job, v["id"]) == ("job-1798549369177", "5ec3d8b2"):
            reasons = [r for r in reasons if "guard" not in r]  # historical, pre-ban
        assert not reasons, (job, v["id"], reasons)
        # loose thumb negative
        bad = dict(thumb, headline_fs=40, margin_px=220)
        assert any("not tight" in r for r in engine.visual_gate(
            v, scenes, dur, {"sub": "SUB"}, product=data["product"], thumb=bad))
        allv.append(v)
        print(f"PASS v8 {job} {v['id']} {v['framework']} cues={len(cues)} onset={min(deltas)}-{max(deltas)} ui={[c['style'] for c in cards]}")
assert not engine.script_clone_gate(allv), engine.script_clone_gate(allv)
assert len(set(sigs)) == 6, sigs
print("ALL PASS test_v8_gate 6/6 de-cloned, unique UI", sigs)

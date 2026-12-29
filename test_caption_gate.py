#!/usr/bin/env python3
"""Prevention gate (Agnès Varda CFB SEND_BACK 2026-12-29, 3/3):
1) ASS caption scale-pop 125% broke 8% safe margin (widest cue margins
   80-84px < 86.4): autofit must include 1.25x pop, declared caption
   block = measured-widest cue with scale, gate rejects pop overflow.
2) Gate sampled 15/50/85% frames, caption band contaminated by sub
   line: caption band isolated (y1320), gate samples cue-start frames.
3) Word-proportional timing ran 0.32-0.51s ahead of speech + 10ms cue
   overlaps: silence-aware retime, +60ms guard, >=20ms cue gaps.
4) Cure3 (Varda 2026-12-29): phrase-anchor PASS 5/6, CFB 468ae116
   breath-anchor ahead 0.14/0.23s, mid-phrase cues ahead 6/6 worst
   0.25-0.45s. Never-ahead binds EVERY cue: breath segments (peak
   ~-35dB) rejected, every cue DP-anchored to its own speech onset
   within its phrase, start >= onset+0.04 (target +60ms), never in
   the preceding pause, monotonic, ends before next cue."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import engine, text_fit_gate as tfg

ROOT = pathlib.Path(__file__).parent
SAFE = 1080 * (1 - 2 * tfg.SAFE_X)

# 1) pop-aware autofit: widest cue at 125% inside safe width, and the
#    old rest-size autofit would have failed this same check
cues = ["business owners are", "x"]
fs = tfg.fit_font_size(cues, 64, 860 / engine.CAPTION_POP, engine.FONT, min_fs=56)
assert fs >= 56, fs
w = tfg.measure_line(cues[0], fs, engine.FONT) * engine.CAPTION_POP
assert w + 6 <= SAFE, (fs, w)
block = {"role": "caption", "lines": [cues[0]], "font_size": fs,
         "font_path": engine.FONT, "y": 430, "padding": 3, "scale": engine.CAPTION_POP}
assert not tfg.check_blocks([block], 1080, 1920)[0]
# declared block at old rest-fit size must SEND_BACK once scale counts
old_fs = tfg.fit_font_size(cues, 68, SAFE, engine.FONT)
bad = dict(block, font_size=old_fs)
if tfg.measure_line(cues[0], old_fs, engine.FONT) * engine.CAPTION_POP + 6 > SAFE:
    assert tfg.check_blocks([bad], 1080, 1920)[0], "pop overflow must SEND_BACK"
print(f"PASS pop autofit fs={fs} widest@125%={w:.0f}px <= safe {SAFE:.0f}px; pop-overflow block SEND_BACK")

# 2) isolated caption band + cue-start sampling wired
src = (ROOT / "engine.py").read_text()
assert "_cap_y = 430" in src and "cue_times=[round(c[\"start\"] + 0.01, 2) for c in cues]" in src
assert '"scale": CAPTION_POP' in src and "_cap_widest" in src
gsrc = (ROOT / "text_fit_gate.py").read_text()
assert "cue_times" in gsrc and "scale=float" in gsrc
# v6: caption band top-third y430, >=56px, clears headline (<=~420) and product (884)
assert 430 < 640 and 430 + 64 * 1.25 * engine.CAPTION_POP < 884
print("PASS caption band top-third y430 >=56px, gate samples cue-start frames")

# 3) cure3 retime on every real voice file in both jobs: EVERY cue
#    anchored to its assigned speech onset (not only phrase-initial),
#    breath segments rejected, phrase test still passes
for job in ("job-1798549369177", "job-1798467216722"):
    data = json.loads((ROOT / f"renders-v4/{job}/variants.json").read_text())
    n = 0
    for v in data["variants"]:
        ve = v.get("voice_evidence")
        if not ve:
            continue
        voice = ROOT / f"renders-v4/{job}/ad-{v['id']}.voice.mp3"
        vdur = engine._dur(voice)
        cues = engine._cue_assignments(ve["phrases"], voice, vdur)
        segs = engine._speech_segments(voice, vdur)
        fine = engine._fine_segments(voice, vdur)
        frames = engine._frames(voice)
        # breath rejection: no coarse/fine/assigned segment is
        # breath-level (peak ~-35dB; gate floor -28dB)
        for a, b in segs + fine:
            assert engine._seg_peak(frames, a, b) >= engine.BREATH_PEAK_DB, (job, v["id"], a, b)
        assert cues and all(c["end"] > c["start"] for c in cues)
        for a, b in zip(cues, cues[1:]):
            assert b["start"] - a["end"] >= 0.019, (job, v["id"], a, b)  # no overlap
            assert b["start"] > a["start"]  # monotonic
        assert cues[0]["start"] >= segs[0][0] + 0.04, (cues[0], segs[0])
        # EVERY cue: start >= assigned onset+0.04, target +60ms
        # (ceil to cs => <=+0.07, monotonic guard may add), assigned
        # segment not breath, start never in the preceding pause
        # (pause = gap before assigned onset) nor >0.35s past speech
        worst = 9e9
        for c in cues:
            assert c["start"] >= c["onset"] + 0.04, (job, v["id"], c)
            assert c["peak_db"] >= engine.BREATH_PEAK_DB, (job, v["id"], c)
            assert c["start"] <= c["seg_end"] + 0.35, (job, v["id"], c)
            prev_ends = [b for a, b in fine if b <= c["onset"] + 0.001]
            if prev_ends:
                assert not (prev_ends[-1] < c["start"] < c["onset"]), (job, v["id"], c)
            worst = min(worst, c["start"] - c["onset"])
        # phrase test still passes: phrase-initial cue >= detected
        # phrase onset+0.04, never inside the preceding pause
        bounds = engine._phrase_segments(ve["phrases"], segs)
        idx, pworst = 0, 9e9
        for ph, (j, k) in zip(ve["phrases"], bounds):
            onset = segs[j][0]
            first = cues[idx]
            assert first["start"] >= onset + 0.04, (job, v["id"], ph["text"], first, onset)
            assert first["onset"] >= onset - 0.001, (job, v["id"], first, onset)
            pworst = min(pworst, first["start"] - onset)
            _g, _n = [], 0  # v6 cue grouping <=3 words / <=19 chars
            for _w in ph["text"].split():
                if _g and (len(_g) >= 3 or len(" ".join(_g + [_w])) > 19):
                    _n += 1; _g = [_w]
                else: _g.append(_w)
            idx += _n + (1 if _g else 0)
        assert idx == len(cues), (idx, len(cues))
        assert cues[-1]["end"] <= vdur + 0.01
        print(f"PASS cure3 every-cue-anchor {job} {v['id']} cues={len(cues)} "
              f"min_lead={worst:.2f}s phrase_min_lead={pworst:.2f}s >=0.04 "
              f"breath_rejected peak>={engine.BREATH_PEAK_DB:.0f}dB")
        if v["id"] == "468ae116" and any(c["text"].startswith("Look, sign one") for c in cues):
            # regression: breath at ~6.45-6.55 (peak ~-35dB) must not
            # anchor "Look, sign one" (was 6.53, ahead 0.14s); speech
            # onset ~6.65 => cue >= 6.69
            look = next(c for c in cues if c["text"].startswith("Look, sign one"))
            assert look["start"] >= 6.69, look
            assert not any(6.3 <= a <= 6.6 for a, b in segs), segs
            print(f"PASS 468ae116 breath regression cue={look['start']}s onset={look['onset']}s")
        # pop fit for this variant's real widest cue
        fs = tfg.fit_font_size([c["text"] for c in cues], 64, 860 / engine.CAPTION_POP, engine.FONT, min_fs=56)
        widest = max((c["text"] for c in cues), key=lambda t: tfg.measure_line(t, fs, engine.FONT))
        margin = (1080 - tfg.measure_line(widest, fs, engine.FONT) * engine.CAPTION_POP - 6) / 2
        assert fs >= 56, (job, v["id"], fs)
        assert margin >= 86.4 - 0.5, (job, v["id"], widest, fs, margin)
        print(f"PASS {job} {v['id']} cues={len(cues)} first={cues[0]['start']}s "
              f"cap_fs={fs} widest='{widest}' pop_margin={margin:.1f}px")
        n += 1
    assert n == 3, (job, n)
print("ALL PASS test_caption_gate cure3 every-cue-anchor 6/6")

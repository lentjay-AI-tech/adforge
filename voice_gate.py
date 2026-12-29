#!/usr/bin/env python3
"""VOICE HUMAN-EAR GATE (owner 2026-12-28, Gene Dodaro prevention seat).
Defect: AdForge job-1798462706127 shipped generic/robotic TTS at judge
score 95. Law already standing: no generic voices; ads = Muse real/Meta
voice only until Google-key-unlock ruling (owner 2026-12-27 21:44);
humanizer ear-pass mandatory. Root cause: score PASS alone published;
voice evidence was never checked, never sha-bound, no ear-pass required.
Gate: any ad/video render whose voice is generic/robotic/flite/edge-tts/
espeak/festival, or Google/Gemini TTS for ads (until an explicit
google_key_unlock_ruling), OR lacking a named human voice_id + named
humanizer ear-pass evidence bound to the FINAL file sha256 = SEND_BACK
before DONE/report/publish. A judge voice/overall score can NEVER pass
without that evidence (95 with generic voice = SEND_BACK). Rebuild =
new sha = ear-pass void. Mirror: adforge/voice_gate.py (standalone)."""
import hashlib, os, re
_SHA=re.compile(r"^[0-9a-f]{64}$")
_BANNED=re.compile(r"generic|robotic|flite|edge[-_ ]?tts|microsoft[-_ ]?edge|espeak|festival|pyttsx|sapi\b",re.I)
_GOOGLE=re.compile(r"google|gemini|gtts|chirp|wavenet|neural2|journey",re.I)
_GENERIC_ID=re.compile(r"^(generic|default|unknown|none|n/?a|tts|ai|system|auto\w*|voice|narrator)$",re.I)
_MUSE=re.compile(r"^(avocado_v2:|muse[:/_-]|meta[:/_-])",re.I)
def wiring(pipeline=""):
 return {"voice_human_ear_gate":"pipeline-core/voice_human_ear_gate.py",
 "voice_human_ear_law":"pipeline-core/VOICE-HUMAN-EAR-GATE-LAW.md",
 "voice_human_ear_owner_2026_12_28_adforge_job_1798462706127_score95_generic":True,
 "generic_robotic_flite_edge_voice_send_back":True,
 "google_tts_for_ads_send_back_until_key_unlock_ruling_2026_12_27_2144":True,
 "ads_muse_real_meta_voice_only_until_key_unlock":True,
 "named_human_voice_id_required":True,
 "humanizer_ear_pass_bound_final_sha256_required":True,
 "judge_voice_score_never_passes_without_evidence":True,
 "rebuild_new_sha_voids_ear_pass":True,
 "voice_human_ear_all_25_pipelines_and_adforge":True,
 "ad_route_v5_only_adforge_cinematic_v5_muse_voice":True,
 "per_phrase_synth_pitch_speed_cycling_asetrate_send_back":True,
 "script_score_precheck_never_final_pass":True,
 "post_render_measured_lufs_minus14_pm0p4_tp_sfx_required":True,
 "ear_pass_independent_named_humanizer":True,
 "send_back_carryover_script_hash_plus_route":True}
ROUTE_V5="adforge-cinematic-v5-muse-voice"
def carryover_key(script,route_id):
 return hashlib.sha256(((script or "")+"\x00"+(route_id or "")).encode()).hexdigest()
def check_wiring(w,pipeline=""):
 if isinstance(w,dict) and isinstance(w.get("voice_human_ear_gate"),dict): w=w["voice_human_ear_gate"]
 w=w or {}; return [f"voice_human_ear_gate.{k} missing/wrong" for k,v in wiring(pipeline).items() if w.get(k)!=v]
def file_sha256(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  for chunk in iter(lambda:f.read(1<<20),b""): h.update(chunk)
 return h.hexdigest()
def good_evidence(sha="a"*64,pipeline="teccore-ads"):
 return {"voice_human_ear":{"is_ad":pipeline=="teccore-ads",
  "voice":{"engine":"muse:/opt/hatch/bin/tts","voice_id":"avocado_v2:vincent",
   "generic":False,"robotic":False,"route_id":ROUTE_V5,
   "synth_mode":"single_pass","phrases":[]},
  "measured":{"lufs":-14.0,"true_peak_dbtp":-1.5,
   "sfx_between_speech_count":0,"method":"ffmpeg loudnorm measure on final file"},
  "final_file_sha256":sha,
  "humanizer_ear_pass":{"name":"Jeanette Nelson","listened_full":True,
   "listened_sha256":sha,"final_file_sha256":sha,"verdict":"PASS",
   "generic_voice":False,"robotic_voice":False,"independent":True},
  "judge_voice_score":95}}
def _ev(job):
 job=job or {}
 for src in (job,job.get("package") if isinstance(job.get("package"),dict) else {}):
  if isinstance(src,dict):
   for k in ("voice_human_ear","voice_gate_evidence"):
    if isinstance(src.get(k),dict): return src[k]
 return None
def _presented(job):
 job=job or {}; pkg=job.get("package") if isinstance(job.get("package"),dict) else {}
 stage=str(job.get("stage") or pkg.get("stage") or "").lower()
 score=job.get("judge_voice_score",job.get("voice_score"))
 return bool(job.get("final_file") or pkg.get("final_file") or job.get("final_90")
  or job.get("upload") or job.get("publish") or job.get("video_id")
  or job.get("render") or job.get("rendered")
  or stage in ("final","upload","publish","final_qc","pre_upload","done","report")
  or (isinstance(score,(int,float)) and score>90))
def check_evidence(ev,pipeline="",final_path=None):
 """ev: evidence dict (see good_evidence). Returns verdict+reasons."""
 r=[]; ev=ev if isinstance(ev,dict) else {}
 def bad(m): r.append(f"voice_human_ear: {m} SEND_BACK")
 is_ad=bool(ev.get("is_ad")) or pipeline in ("teccore-ads","adforge","ads") \
  or str(ev.get("kind") or "").lower()=="ad"
 v=ev.get("voice") if isinstance(ev.get("voice"),dict) else {}
 engine=str(v.get("engine") or ev.get("engine") or "")
 vid=str(v.get("voice_id") or v.get("voice_name") or ev.get("voice_id") or "").strip()
 if v.get("generic") is True or ev.get("generic") is True or v.get("edge_tts_used") is True:
  bad("generic/edge voice declared")
 if v.get("robotic") is True or ev.get("robotic") is True: bad("robotic voice declared")
 if _BANNED.search(engine) or _BANNED.search(vid):
  bad(f"banned voice engine/id {engine or vid!r} (generic/robotic/flite/edge)")
 if is_ad and (_GOOGLE.search(engine) or _GOOGLE.search(vid)) \
    and ev.get("google_key_unlock_ruling") is not True:
  bad("Google/Gemini TTS for ads banned until key-unlock ruling (owner 2026-12-27 21:44); ads Muse real/Meta only")
 if not vid or _GENERIC_ID.match(vid): bad("named human voice_id missing/generic")
 elif is_ad and ev.get("google_key_unlock_ruling") is not True and not _MUSE.match(vid) and not _MUSE.search(engine):
  bad(f"ad voice_id {vid!r} is not a named Muse real/Meta voice")
 route=str(v.get("route_id") or ev.get("route_id") or "")
 if is_ad and route!=ROUTE_V5:
  bad(f"ad route_id {route!r} != v5 route {ROUTE_V5!r} (only route; per-phrase robotized route banned)")
 phrases=v.get("phrases") if isinstance(v.get("phrases"),list) else []
 if any(isinstance(x,dict) and x.get("pitch_factor") not in (None,1,1.0) for x in phrases):
  bad("phrases[] pitch_factor!=1 (asetrate pitch cycling robotizes named voice)")
 speeds=[x.get("speed") for x in phrases if isinstance(x,dict) and x.get("speed") is not None]
 if speeds and (len(set(speeds))>1 or any(s not in (100,100.0,1,1.0) for s in speeds)):
  bad(f"cycled/non-100 phrase speeds {sorted(set(speeds))} (speed cycling banned)")
 if v.get("per_phrase_synth") is True or (phrases and v.get("synth_mode")!="single_pass"):
  bad("per-phrase isolated synth + hard silence concat banned; single_pass v5 route only")
 if is_ad and v.get("synth_mode")!="single_pass":
  bad("ad synth_mode must be single_pass (v5 route)")
 meas=ev.get("measured") if isinstance(ev.get("measured"),dict) else {}
 if is_ad or meas:
  lu=meas.get("lufs")
  if not (isinstance(lu,(int,float)) and -14.4<=lu<=-13.6):
   bad(f"measured LUFS {lu!r} outside -14 +/-0.4 (declared/hardcoded never counts)")
  tp=meas.get("true_peak_dbtp")
  if not (isinstance(tp,(int,float)) and tp<=-1.0):
   bad(f"measured true_peak_dbtp {tp!r} must be <=-1.0")
  if meas.get("sfx_between_speech_count")!=0:
   bad("measured sfx_between_speech_count must be 0")
  if not str(meas.get("method") or "").strip():
   bad("measured block needs method (post-render measurement, not hardcoded labels)")
 sha=str(ev.get("final_file_sha256") or "").lower()
 if final_path and os.path.exists(str(final_path)):
  actual=file_sha256(str(final_path))
  if sha and sha!=actual: bad("evidence sha != actual final file sha256 (rebuild voids ear-pass)")
  sha=actual
 if not _SHA.match(sha): bad("final_file_sha256 missing/not sha256")
 ep=ev.get("humanizer_ear_pass") if isinstance(ev.get("humanizer_ear_pass"),dict) else {}
 name=str(ep.get("name") or ep.get("humanizer") or "").strip()
 if not name or " " not in name or _GENERIC_ID.match(name):
  bad("named humanizer ear-pass (real full name) required")
 if ep.get("listened_full") is not True: bad("humanizer must listen FULL final file")
 if ep.get("independent") is not True or name.lower() in (vid.lower(),str(v.get("avatar") or "").lower()):
  bad("ear-pass must be independent named humanizer (not synth operator/avatar)")
 if str(ep.get("verdict") or "").upper() not in ("PASS","EAR_PASS"):
  bad("humanizer ear-pass verdict not PASS")
 for k in ("generic_voice","robotic_voice"):
  if ep.get(k) is not False: bad(f"ear-pass {k} must be explicitly False")
 esha=str(ep.get("listened_sha256") or ep.get("final_file_sha256") or "").lower()
 if not sha or esha!=sha: bad("humanizer ear-pass not bound to final file sha256")
 score=ev.get("judge_voice_score",ev.get("voice_score"))
 if isinstance(score,(int,float)) and score<=90: bad(f"judge voice score {score} <=90")
 if r and isinstance(score,(int,float)) and score>90:
  r.append(f"voice_human_ear: judge score {score} cannot pass without named-voice + ear-pass evidence SEND_BACK")
 return {"verdict":"SEND_BACK" if r else "PASS","reasons":r,"pipeline":pipeline,
         "final_file_sha256":sha or None,"voice_id":vid or None}
def check_job(job,pipeline="",require=None):
 job=job or {}; pipeline=pipeline or str(job.get("pipeline") or "")
 ev=_ev(job)
 if ev is None:
  # Synthesize from loose fields if a render presents them.
  if isinstance(job.get("voice_evidence"),dict) or job.get("voice_id"):
   ev={"voice":job.get("voice_evidence") or {"voice_id":job.get("voice_id")},
       "final_file_sha256":job.get("final_file_sha256") or job.get("final_sha256"),
       "humanizer_ear_pass":job.get("humanizer_ear_pass"),
       "judge_voice_score":job.get("judge_voice_score",job.get("voice_score")),
       "is_ad":job.get("is_ad")}
  elif require or (require is None and _presented(job)):
   return {"verdict":"SEND_BACK","pipeline":pipeline,"reasons":[
    "voice_human_ear: named voice_id + humanizer ear-pass evidence missing on final/done/report SEND_BACK (judge score never substitutes)"]}
  else:
   return {"verdict":"PASS","reasons":[],"pipeline":pipeline}
 ff=job.get("final_file") if isinstance(job.get("final_file"),dict) else {}
 if ff.get("sha256") and not ev.get("final_file_sha256"):
  ev={**ev,"final_file_sha256":ff["sha256"]}
 path=ff.get("path") or job.get("final_path")
 return check_evidence(ev,pipeline,final_path=path)
if __name__=="__main__":
 import json,sys
 print(json.dumps(check_job(json.load(sys.stdin))))

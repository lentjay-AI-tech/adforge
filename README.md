# AdForge — our Zeely-class AI ad machine (clean-room, free)
Zeely charges $59–$995/mo + up to 12% of ad spend. AdForge: $0, no credits, no fee.
## What it does
- Product URL intake (title/description/image/price auto-import) or manual / image
- Brand DNA fields: pain, benefit, audience, price, CTA
- 10 variants/run: AIDA, PAS, Before-After-Bridge, 4U, FAB, UGC, curiosity, social-proof, comparison
- Presenter roster (owner, Reginald, creator/street/podcast/demo/expert/testimonial) + Google voice map
- Word-pop captions (burned ASS + SRT export), headline, persistent CTA
- 90-gate: hook/script/CTA/captions/offer/retention/brand-fit, every part >90 or SEND_BACK
- 1080x1920 vertical render (ffmpeg), poster, variants.json
- Automation: queue -> generate -> gate -> render top 3 -> publish manifests
  (Shorts/Reels/TikTok/Meta draft; live post only with real tokens; ad spend = owner approval, always)
- Analytics loop: CTR rows -> winning framework/hook lessons feed next runs
- Watchdog heartbeat; failed jobs requeue automatically
## Run
python3 server.py 8791        # interactive UI
python3 automation.py          # one automation tick
python3 automation.py loop     # keep automated
python3 automation.py watchdog # health check
python3 test_adforge.py
## Honest limits
Rendered ads are caption-led vertical video (silent track) until Google TTS voice +
avatar/UGC footage from the main pipeline is attached per job; scripts/captions/scores
are final. Meta campaign launch stays draft until META_ACCESS_TOKEN + owner spend go.

## Render route (prevention, 2026-12-24)
always check the default 90 gate pipeline system on GitHub before every run from idea and analytics in the notebooklm system brain, thumbnails, video source references front l found for the script team to choose from while writing the script 90 gate, all the way thru to the studio uploads sheet the final 90 gate clearance.
Local tick renders get SIGTERMed by the box heavy-lock watchdog (raw ffmpeg
outside lock, 5s poll) — job requeues forever. Auto-fix: dispatch the GitHub
workflow (`gh workflow run adforge.yml -f product=cfb|sovereign|newark`),
download the `adforge-outbox` artifact, merge outbox/queue/state into local
(fix manifest paths to local), mark any local queued duplicate done with
`superseded_by` = GitHub job id. Verify top-3 every part >90 PASS, manifests
ready, ffprobe 1080x1920. No ad spend; Meta stays draft.

## v3 lively CTR upgrade (owner 2026-12-27)
Prompt/templates rebuilt for click-through: pattern-interrupt hooks (direct
address, curiosity gap, specific number, open loop in first 2s), short punchy
scene->mechanism->ranked-fix scripts with per-product scene/mechanism, CTA mid
+ end, 12 A/B variants/run (hook vs cta+motion test variable, stamped in
manifests for CTR learning). Motion: moving energy bars, scene-cut flash,
bobbing headline, rotating enticement badge, bouncing CTA, kinetic pop
captions (68px ASS scale-pop), lively arpeggio+beat music bed under voice.
90-gate adds ctr_curiosity/liveliness/specificity parts, every part >90.

## v4 humanized voice (owner 2026-12-27 15:13 ET "voice too robotic")
Root cause fixed: single-pass TTS, edge-tts generic fallback on GitHub,
flat scripts, no human-ness score, beat bed between words.
- Spoken-human scripts: contractions, 1-2 false-start/self-correction per
  ad, [pause 250-1100ms]/[breath] cues, varied sentence length, *emphasis*.
- Per-phrase synth, varied rate/pitch/pauses, /opt/hatch/bin/tts named
  voices only. NEVER edge-tts: no tts route = fail-closed SEND_BACK
  (GitHub tick route retired until a VoiceForge/tts route exists there;
  encode lane = adforge-v4-render.yml from committed voice files).
- No beat bed/SFX between words ever. -14 LUFS. human_ness gate part in
  score(): robotic script = SEND_BACK. Owner ear is final judge.

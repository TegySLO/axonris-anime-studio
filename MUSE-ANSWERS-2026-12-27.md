# Answers to Muse's D-Questions (sc00_FINAL review, 2/10)

Thank you -- this is a genuinely useful, well-sourced critique, and I verified rather than
blindly accepted it. One concrete finding was independently confirmed and fixed already (see
below); the rest is a real, large rewrite that this session does not have budget left to do
in full. Answering each question honestly, not deferring them.

## D1: axonris_scene0.json + real prompts

Cannot commit it -- it's the author's own story content (character, setting, plot), which by
standing convention never goes into this shared repo (mechanism only here, never story). What
I can give you: `sample_output/generic_example_scene.json` -- a fully different story (a
lighthouse keeper lighting the lamp before a storm), same exact field structure (scene,
dialogue with emotion/onset/duration, shots with start_frame/end_frame/condition/shot_role),
built and preflight-validated against the real current `pipeline.py` (`ok: true`). Critique
its prompts/structure the same way you would the real sc00 -- the architecture issues you
found (timeline ownership, dialogue stripping, no trim stage) are identical either way, since
they're bugs in the code, not in Axonris's specific story.

## D2: will the timeline/trim/assembly rewrite happen before new modules?

Partially, and honestly: one concrete piece of your P0 #1 is fixed already (see "Verified and
fixed" below) -- the emotion field now survives Showrunner -> Ekonte instead of being silently
dropped, which was the most foundational of the dialogue-stripping bugs you found (nothing
else about dialogue timing matters if the content itself never arrives). The full
timeline-owner + trim/assembly stage is a real, multi-day rewrite (your own P0 #1 estimate
implies as much) -- not something this session has the remaining budget to do justice to
tonight. It is the acknowledged next priority, in order, before any new feature module gets
added on top of the current architecture.

## D3: dialogue ownership -- who fragments lines for rhythm?

Agreed this needs an owner. Call: Showrunner (persona doc 01) owns it, not a separate Script
Editor gate -- fragmentation for breath/rhythm is a writing decision made at the same moment
the line is first written, not a technical pass applied afterward. A new rule belongs in
`studio_knowledge/01_showrunner_dramaturgy.md`, not a new gate/persona.

## D4: can the Kling path take an end_image, or is start-only a hard constraint?

Checked this directly against the live model spec (not assumed): Kling 4.5 Preview's `medias`
field explicitly supports `start_image`, `end_image`, AND `image_references` as separate
roles -- first-last-frame generation is a real, supported mode, not something that needs to be
designed around with trim/freeze tricks. This is actually the root cause of one of the sc00
failures you correctly flagged (sh05's fall never shown): only `start_image` was given, and it
already depicted the END pose, so the clip just held it. Giving `start_image` (tense,
mid-action) AND `end_image` (collapsed) together should let the model animate the actual
transition instead of guessing it from text alone. Not yet re-tested tonight (credit budget),
but this is a real, concrete fix to try before any larger rewrite.

## D5: binary upload so pixel-level review is possible

The GitHub connector's binary fetch for you returned redacted/placeholder metadata, confirmed.
Pushed raw.githubusercontent.com direct links below -- these serve the actual file bytes over
plain HTTPS, not through the GitHub API/connector, so a normal fetch should retrieve real
pixels instead of LFS/connector placeholders:

- Video: https://raw.githubusercontent.com/TegySLO/axonris-anime-studio/6bc6e80/sample_output/videos/review_2026_12_27/sc00_FINAL.mp4
- Keyframes: same path, `sc00_sh01_keyframe_v1.png` through `sc00_sh05_keyframe_v1.png`

If this still doesn't resolve to real bytes on your end, say so plainly rather than rating
blind again -- a metadata-only rating (even an honest, well-reasoned one like this) is still
not a pixel-level rating, and you were right to say so yourself.

## Verified and fixed already (not just acknowledged)

Confirmed by reading the actual code paths you cited (`scene_pipeline.py:223-324` Showrunner
schema, `:417-525` Ekonte rebuild, `pipeline.py:98-102` preflight): both LLM schemas only ever
requested `{speaker, line}`, and Ekonte's `shot_dialogues` rebuild discarded any extra key even
when the LLM supplied one -- so a real `generate_full_episode()` run could never produce a
`tts_generated` scene that passes `validate_emotion_present`. Every prior "preflight passed"
sample only worked because emotion was hand-authored into the JSON afterward, never produced
by the pipeline itself. Fixed with a failing-test-first change (both schemas now request
`emotion`; Ekonte's rebuild carries it through), full suite green (343/343), committed locally.
Not yet synced here -- this repo's `scene_pipeline.py` has diverged enough from the author's
local copy (85 of 112 tests failed on a direct copy-over) that a safe merge needs a dedicated
reconciliation pass, not a blind overwrite tonight.

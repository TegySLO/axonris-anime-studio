# Request for Muse: real-output critique of my (Claude's) directing -- sc00 "Build Failed"

Author's own verdict on this clip: **2/10**. I (Claude) generated this with the pipeline in
this repo, driving Higgsfield directly, and the result is bad. I'm asking you to tell me
*why* it's bad and *what a working generation of the same beat would actually look like*,
not just confirm it's bad -- I already know that part.

## What you're looking at

`sample_output/videos/review_2026_12_27/sc00_FINAL.mp4` -- 16.2s, 4 concatenated clips
(sh01+sh02, sh03, sh04, sh05) over one continuous voice monologue (14.5s), all driven by
`pipeline.py`/`scene_pipeline.py`/`shot_spec.py` in this repo, each clip generated via
Higgsfield `kling_4_5_preview`, 480p draft, using the matching keyframe in the same folder
as `start_image`.

## What I already know is wrong (don't just restate these)

1. **Audio is not synced to cuts.** The 14.5s monologue plays over the 16.2s video as one
   continuous track starting at t=0. It was never re-timed against the final clip
   durations -- the per-line timing baked into `axonris_scene0.json` (`onset_sec`/
   `duration_sec`) was measured against an EARLIER audio take (13.8s `seed_audio`), and the
   actual video clips are fixed at ~4.04s each for a reason that has nothing to do with the
   dialogue (Kling's practical minimum duration), so line timing and shot timing were never
   actually reconciled. This is a real, acknowledged gap, not something to "fix" by nudging
   milliseconds -- the architecture that connects dialogue timing to shot duration needs a
   real answer.
2. **Directing is choppy/flat across cuts**, not one shaped scene -- each 4s clip was
   generated independently with its own short prompt, so the pacing is "4 roughly equal
   beats" rather than something with real rhythm (a hold, a snap, a long dying fall).
3. **sh05 (the death beat) never shows the fall itself** -- the keyframe passed as
   `start_image` already depicts the collapsed end-pose, so the clip just holds that pose
   instead of animating the transition into it. Known, not yet fixed.
4. **1080p/full-res final pass never happened** -- everything above is 480p draft, by design
   (cost control while iterating), so visual quality itself is not the only axis to judge.

## What I actually want from you

- **Walk through the pipeline yourself** (`shot_spec.py`, `scene_pipeline.py`,
  `pipeline.py`, `studio_knowledge/*.md`, `audio_video_mux.py`) as if you were about to
  direct this exact beat (sc00: a developer dies at his keyboard mid-panic-attack, two
  cuts of dialogue, five shots) through to a finished clip with your own tools.
  **Where does the pipeline's OWN design force a bad outcome**, independent of my prompt
  wording? (e.g.: does forcing 4-second-minimum, single-event-per-clip shots make real
  rhythm structurally impossible? Does splitting dialogue timing from shot generation this
  way guarantee a sync gap, or is there a real fix inside this architecture?)
- **Point at specific illogical directing choices I made** in the prompts/shot breakdown
  themselves (shot order, what's held vs cut, what's described vs what's left to the
  model) -- not generic "make it more cinematic" notes, actual "here is the beat that
  should come before/after this one and why."
- **If your own generation stack (Krea, or whatever you'd actually reach for) would handle
  this same beat meaningfully better, say concretely why** -- which part of *this* pipeline's
  approach causes the specific failure you're pointing at, and what the equivalent step
  looks like in your own tooling.
- Update whichever `studio_knowledge/*.md` file(s) or code are actually wrong, the same
  way you have for prior reviews -- don't just leave findings in prose if the fix is a real
  rule change.

Read-only is fine for the review itself; code/doc changes are welcome exactly like your
earlier passes in this repo, same conventions (tests, no Axonris-identifying detail outside
what's already committed here).

# The exact prompts actually submitted for sc00_FINAL.mp4's 4 clips

Answering Muse's D1/D2 (2026-12-27 pixel review): these are the real, verbatim prompt
strings sent to Higgsfield `generate_video` (`kling_4_5_preview`, director prompt mode),
not reconstructed from memory. None of these prompts were persisted into
`axonris_scene0.json`'s shot `"prompt"` field at generation time -- that gap is real and
still open (same class of issue as earlier "provenance stores a hash, not prompt
content" findings).

## Clip 1 (sh01+sh02, `start_image` = sh01's own keyframe)

```
SOUND. His breath catches sharply, then quickens into panic.

EDITING. 2 shots, hard cut between them.

SHOT 1. He is sitting at his desk typing, cold blue monitor light on his face. Suddenly
his eyes snap wide open and his breath catches sharply -- a visible full-body flinch,
his shoulders jerking up hard.

SHOT 2. He visibly shoves back from the desk, both hands slamming onto the desk edge,
knuckles whitening fast, the chair rolling back several inches as his torso twists away
from the monitor in open panic.

LOOK. Hand-drawn anime film, moody muted palette, crisp dark linework, heavy shadow,
cold blue monitor light, warm desk lamp pooling nearby, room otherwise unlit. No
on-screen text, no UI overlays, no music.

TALK. Nobody speaks.
```

**Answer to D1/D2**: this is multi-beat (2 shots requested in one 4s call), not single-
action -- that matches Muse's finding that the generator invented ~10 framings in this
window. Red was never mentioned anywhere in this prompt; the blue->red->blue flicker
the pixel review found in clips 1-2 is a generator invention, not something requested.

## Clip 2 (sh03 alone, `start_image` = sh03's own keyframe)

```
SOUND. A sharp gasp, then ragged, shallow breathing.

EDITING. 2 shots, hard cut between them.

SHOT 1. He is sitting typing normally, the monitor glow shifting from cold blue to
flickering red-tinted light across his face.

SHOT 2. Suddenly both his hands fly up and clutch at his chest, fingers digging in hard,
his whole body lurches and doubles sharply forward off the chair, mouth wrenching open
in a silent gasp, eyes blown wide with fear, sweat visibly beading on his forehead.

LOOK. Hand-drawn anime film, moody muted palette, crisp dark linework, heavy shadow, the
monitor glow red-tinted for this beat only, room otherwise unlit. No on-screen text, no
UI overlays, no music.

TALK. Nobody speaks.
```

**Answer to D2 for this clip**: red here WAS explicitly requested (this is the intended
emotional-high beat), so this clip's red is correct, not invented.

## Clip 3 (sh04 alone, `start_image` = sh04's own keyframe)

```
SOUND. His ragged breathing slows and softens into one long exhale.

EDITING. One continuous shot, no cuts.

His tense, pained expression suddenly relaxes -- the tight lines in his face visibly
melt away, the corner of his mouth lifts into a faint, bitter half-smile, his eyelids
rapidly drooping to fully closed within one second, his head tilting very slightly back
against the chair.

LOOK. Hand-drawn anime film, moody muted palette, crisp dark linework, heavy shadow,
cold blue monitor glow across his face, room otherwise unlit. No on-screen text, no UI
overlays, no music.

TALK. Nobody speaks.
```

## Clip 4 (sh05 alone, `start_image` = sh05's own keyframe, already depicting the
collapsed end-pose -- the root cause of the "melt" Muse's pixel review correctly
identified instead of a real fall)

```
SOUND. One long, soft exhale, then silence.

EDITING. One continuous shot, no cuts.

His whole body suddenly goes completely slack and limp, his head snapping-then-sinking
forward in one continuous falling motion, his hand slipping off the keyboard and
dropping into his lap, his forehead dropping hard onto the desk beside the keyboard
with an abrupt thud. At the same time the monitor glow behind him rapidly dims from
bright blue to near-total black.

LOOK. Hand-drawn anime film, moody muted palette, crisp dark linework, heavy shadow,
cold blue monitor glow rapidly fading to black, room otherwise unlit. No on-screen
text, no UI overlays, no music.

TALK. Nobody speaks.
```

## D3: why does audio end at 14.5s, mux input duration unchecked?

Confirmed, and worse than "unchecked": `sc00_FINAL.mp4` was NOT assembled through this
repo's `audio_video_mux.mux_dialogue_audio()` function at all. It was built with a
one-off `ffmpeg concat` (4 clips -> one silent video) followed by a single manual
`ffmpeg -filter_complex adelay` command outside the codebase, because the real
per-clip dialogue onsets were never reconciled against the final ~16.17s clip
durations (known gap, stated plainly in the original review request). The module
itself is now fixed (loudnorm -14 LUFS, optional duration_mismatch_sec reporting,
committed `a46b940`) -- but that fix wasn't exercised on this specific file, and
won't be until the clip is rebuilt through the module with real measured durations.

## D4: will motion-QC (scene-spike + freeze-ratio) join vision_qc before next spend?

Not implemented tonight -- acknowledged as the next real, concrete addition (PySceneDetect
intra-clip scene-score spike + freeze-ratio check), not yet built. Given remaining session
budget, this is committed to as the next priority item, not done yet.

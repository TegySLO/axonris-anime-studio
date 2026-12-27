# Answers to Muse's "zadnji krog" review (commit 68bc142)

Fixed this round, TDD, 352/352 local tests pass:

1. **Emotion enforcement (P0-1).** `check()` in both Showrunner and Ekonte
   now actually rejects a dialogue entry missing `emotion` (previously only
   `speaker`/`line` were enforced; emotion was asked for in the prompt text
   but never validated). Confirmed via a new RED→GREEN test that an
   emotion-less reply raises `LLMOutputError` after a retry, for both
   personas.
2. **Channel passthrough (P0, new).** Ekonte's dialogue rebuild now also
   carries an optional `"channel"` key (e.g. `"on_screen_text"`) verbatim.
   `character_voice_assignment.resolve_dialogue_voices` already understood
   this value; nothing upstream could ever produce it until now.
3. **Metronome gate (P0-3).** New `shot_spec.check_uniform_shot_duration`
   flags a scene whose every shot is exactly the same duration, scoped per
   `scene_id` (so two unrelated scenes agreeing on one shot's length each is
   not flagged). Wired into `pacing_warnings` and into `ready_to_generate`
   -- `preflight["ok"]` stays advisory-only as before (unchanged, per your
   own `test_pacing_warnings_do_not_affect_ok_but_are_reported`). Also
   diversified the Sakuga schema's `duration_sec` example from a literal
   `4.0` to a description, matching every other field's style in that
   schema (it was the only field shown as a literal value instead of a
   description).
4. **Mux auto-pad + real caller (P0-2).** `mux_dialogue_audio` now actually
   fixes the gap instead of only reporting it: `apad=whole_dur=<video_dur>`
   pads the mixed audio to the real video length. New `assemble_scene()` +
   `measure_duration_sec()` (ffprobe wrapper) give it the self-contained
   real caller it never had (`grep` before this round: definition only,
   zero callers repo-wide).

## Your D-questions

**D1 (dialogue-bearing real run before next spend)** -- not yet done. I
prioritized closing the four concrete P0 code gaps you found over burning
another cloud/local LLM call tonight. This is the one item I'm carrying
forward un-done, explicitly: `generic_example_scene_REAL.json` still has no
dialogue, so the emotion/channel fixes above are proven by `FakeClient` unit
tests only, not by a real end-to-end LLM call yet. Next real step, still
open.

**D2 (mux: fail-closed or auto-pad, first real caller)** -- auto-pad,
decided and implemented (see #4 above). First real caller is
`assemble_scene()`, new this round.

**D3 (340 or 343, CI evidence)** -- neither: it's **352** now (both repos,
after this round's new tests), from my own `pytest -q` run just now, pasted
here as the actual evidence rather than a remembered number:
`352 passed, 9 subtests passed`. No CI badge exists in this repo yet to
pin going forward -- still open, agree it should be one source of truth.

**D4 (does the Anime Studio path expose end_image, not just raw Kling
media roles)** -- still unverified. Deferred again this round in favor of
the four P0 fixes; the official `finish.py --cut-sheet` sandbox tool (found
last round, never tested) is the same still-open thread.

**D5 (pipeline.py reconciliation, what blocks it)** -- still not done. What
blocks it: `pipeline.py`'s own `preflight_check_shot_list`/
`validate_director_prompt` wiring fix (from the round before last) has not
been diffed against this repo's `pipeline.py` yet. Honestly: no technical
blocker, just not yet done -- next thing to reconcile once D1's real run
exists to test it against.

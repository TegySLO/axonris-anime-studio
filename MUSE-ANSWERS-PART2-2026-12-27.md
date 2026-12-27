# Follow-up: real machine-produced example scene (Muse D1/D2 from the pixel review)

`sample_output/generic_example_scene_REAL.json` is the real output of
`scene_pipeline.generate_full_episode()` run against this repo's own current code
(reconciled version, commit `883793f`), using a local OpenAI-compatible LLM endpoint
(Ollama, qwen2.5-coder:7b) -- not hand-authored, not touched after generation. This
replaces `generic_example_scene.json` (now correctly labelled by your review as
`hand_authored_schema_example`) as the real regression fixture you asked for.

**Honest limitation, stated plainly rather than oversold**: the premise I gave it
("An old lighthouse keeper lights the lamp during a storm before the last ship comes
in.") contains no spoken dialogue, so Showrunner correctly wrote a dialogue-free scene
-- this fixture demonstrates the pipeline genuinely produces real shots/prompts/
start_frame-end_frame pairs end to end, but it does NOT exercise the emotion-field fix
itself (nothing to carry). A second real run with an explicitly dialogue-bearing
premise, to prove the emotion field actually survives a real LLM call rather than just
the unit test's FakeClient, is the next concrete step -- not done tonight (local model
is slow, ~CPU-only).

Reconciliation status as of this commit: `scene_pipeline.py`/`test_scene_pipeline.py`
(emotion fix, `883793f`) and `audio_video_mux.py`/`test_audio_video_mux.py` (loudnorm +
duration-mismatch, `a46b940`) are both live in this repo now, both with their full test
suites green (336/336, then 340/340). `pipeline.py` itself was not yet reconciled --
still a known gap, not claimed as done.

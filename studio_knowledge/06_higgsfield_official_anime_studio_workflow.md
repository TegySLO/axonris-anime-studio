# Higgsfield's own "Anime Studio" workflow -- a gap found 2026-12-26

Source: `get_preset_instructions` with `preset: "/anime-studio"`, `"/anime-studio/references/direction"`,
`"/anime-studio/references/video"` (Higgsfield's own MCP server, read live 2026-12-26). This is
Higgsfield's **official, built-in** tool for exactly this use case -- it was never consulted before
tonight. Everything below is a direct, verified finding, not a guess.

## 1. What this pipeline (production_bible.py / scene_pipeline.py) does NOT use that Higgsfield already ships

- A whole sandbox (`/home/user/.higgsfield/workflows/anime-studio/scripts/`) with `episode.py`
  (compile + schedule a multi-scene run), `finish.py` (cuts the reference sheet off a raw render,
  can downsample fps / mute), `contact.py` (makes a contact sheet of frames for a REAL visual QA
  pass before you describe a result as correct).
- An exact, tested director prompt format for `kling_4_5_preview` (`direction` reference): fixed
  block order (SOUND / REFERENCE SHEET / title / CHARACTERS / EDITING / LOOK / SHOTS / TALK), shot
  line syntax, camera-angle vocabulary, shot-count-by-tempo table, hold/speed rules, an 800-word /
  5,050-character hard cap (counted with `wc -w -m`).
- A reference-sheet + start-frame mechanism for character consistency across shots (`cast`,
  `library`, `pictures` references) -- an alternative to re-describing every hex code by hand in
  every prompt the way this project's `visual_anchor.txt` does today.
- `Takes` / `Deliverables` folder convention, `resolve_project_assets` verification step.

**This is a real architectural gap, not a bug** -- deciding whether to move this pipeline onto
Higgsfield's official workflow is a bigger call than a quiet-loop tick should make unsupervised
(it touches every stage of the pipeline). Flagged for Blaz; not attempted tonight.

## 2. Content-policy hard rules (direction reference, section 1) -- these are NOT optional

General platform rules every project on this pipeline should check its own canon against:

- **"When a fighter is a child or teenager, the fight stays and blows land, with no blood and no
  wounds shown."** Any project whose lead or cast includes a minor should check this against its
  own canon (see `shot_spec.check_prompt_against_world_rules()` for the deterministic-guard
  mechanism -- the actual rule content is project-local data, never hardcoded here).
- "No names of real directors, animators, studios or artists in a prompt, and never 'in the style
  of' anyone: describe the technique instead." -- relevant any time a prompt tries to anchor a
  look by naming a real studio/artist (e.g. "Shinkai-style", "Ghibli-esque"). Not yet encoded as a
  deterministic check (would need a maintained name list -- a project-local addition, not core
  mechanism, if this project ever starts doing that).
- "A job the service stops (nsfw, policy) is reported with its job id. Never resend it with the
  characters disguised or renamed to get past the check." -- an operational rule for whoever is
  running generations by hand, not something code can enforce.
- "No rooftops: never set a clip on a rooftop ... unless the request names one or the user's own
  place picture shows one." -- Higgsfield-specific override behavior (their own system defaults to
  avoiding this), not relevant to this project's medieval-slum setting, noted for completeness.

## 3. What this means right now, concretely

- This file is the record of a real gap for whoever picks this up next: Higgsfield's official
  workflow exists, this pipeline never adopted it, and a real decision about whether/how to adopt
  it is still open.
- Any project using this pipeline should check its own `studio_knowledge/00_world_physics.md` (or
  equivalent canon doc) against section 2's platform rules, and add project-local
  `world_physics_rules.json` entries for anything that applies -- `check_prompt_against_world_rules()`
  already supports this, no code change needed per project.

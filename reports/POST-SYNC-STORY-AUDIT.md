# AXONRIS Anime Studio — post-sync review + story-craft audit

Repo: `TegySLO/axonris-anime-studio`, master `61c1a6b` (2026-12-27).
Scope: this repo only. Read-only; nothing written to the repo.
Method: files fetched via GitHub connector to `review/post-sync/`; edge cases
reproduced locally in Python against the fetched copy; test suite run with a
stub `openai` module: **225 tests, OK** (pytest/openai absent in this VM).
Builds on REVIEW / PROMPT-LIBRARY-AUDIT / HIGGSFIELD-ANIME-STUDIO /
SC01-SH01-COMPILER-REVIEW; fixed items are credited, not repeated.

**Credited as fixed since prior reports:** shot-level dialogue assignment with
exact-match Counter check, Ten asked-for-2 on first attempt + retry
enforcement, camera-stage palette exclusion, world-physics presence
reporting, avant anchor ban, condition pass-through, CI on push,
`providers_used` honesty.

---

# A. Analysis

## A1. The 3-commit diff (6139110..61c1a6b)

`e24822d` (pre_reveal, shot-level dialogue, climax pacing, reveal-color leak
fixes) + `61c1a6b` (story-name cleanup). Happy paths work. Confirmed defects:

### pre_reveal — flagship feature, zero tests, fails on own sample anchor
- **P1 [HIGH] Trimming destroys identity.** `_anchor_without_reveal`
  (`scene_pipeline.py:583-585`) drops any sentence containing an excluded
  hex. The sample anchor packs identity + coat `#15100c` + eye-ring
  `#ff8a3d` in sentence 1, gauntlet in sentence 2, so trimming `#ff8a3d`
  yields only *"Clean dark linework, orange forge light against deep
  shadow."* Age/build/coat/face gone; the word "orange" survives. Commit
  message promises base identity kept — false for this anchor shape.
  Single-sentence/semicolon anchors trim to `''`.
- **P2 [HIGH] Leak via non-hex description.** Only hex-bearing sentences are
  stripped: *"Orange gauntlet on right hand. Its core glows #ff8a3d."* keeps
  the gauntlet sentence. Trait nouns/color words leak.
- **P3 [HIGH] Excluded-color config never validated.** Typo/3-digit/absent
  color → trimming is a no-op and `_palette_rule` actively offers the reveal
  hex as allowed. `pre_reveal=True` with no colors configured: anchor
  silently dropped, palette allows reveal hex, zero warnings (reproduced).
- **P4 [HIGH] LLM slots can reintroduce excluded hex — note only.**
  Foreign/excluded hex in `_write_prompt` check (`:688-701`) is a warning;
  `ready_to_generate` ignores warnings. Reproduced pre_reveal prompt with
  `#ff8a3d` in lighting slot, `errors=[]`, warning text also wrong ("colors
  not in the Visual Anchor"). Sakuga lighting text, action and start/end
  frames never scanned for reveal traits.
- **P5 [MED] Sentence splitter** `(?<=[.!?])\s+`: abbreviations orphan
  fragments ("Dr. Forge…" → "Dr. Scar." kept, coat lost); substring hex match
  (`#ff8a3d00`, `x#ff8a3dy` match); empty result silently valid. Decimals
  and Slovenian diacritics are safe (verified).
- **P6 [MED] Bool-strict flags, unsafe direction.** `s.get("pre_reveal") is
  True` (`:364`); `"true"`/`1` from the model → False → full post-reveal
  anchor leaks. Same `is_avant` (`:245`).
- **P7 [MED] No state-sequence validation.** pre_reveal after post-reveal,
  alternating, all-shots-pre_reveal, pre_reveal inside avant, and the gaining
  shot itself (gets full anchor from frame 1) all pass. No ledger.
- **P8 [MED] Settei ref leak.** `settei.assign_image_refs:146`
  `needs_character_ref = not is_avant` ignores pre_reveal → full sheet
  (gauntlet included) as reference. Function also uncalled.
- **P9 [MED] `grep pre_reveal test_*.py` → 0 tests.**

### Shot-level dialogue — assigned, then dead-ends
- **D1 [HIGH] Dialogue never reaches generation.** Sakuga task (`:492-540`)
  has no dialogue: it picks duration/tier/role blind to speech — a speaking
  shot can be `PARALLAX_FREE` (frozen photo, no mouth), `PILLOW_ENV`, or
  2.0 s for a 30-word line. VideoPrompt brief (`:659-661`) omits dialogue;
  no TALK block, no `silent_mouth_postdub` anywhere in code (grep: zero).
  Adapter prerequisite is half-met: assignment yes, compilation no.
- **D2 [MED] Order unchecked.** Counter verifies multiset only; reversed
  line assignment passes (reproduced). Duplicates handled correctly.
- **D3 [MED] Exact-match brittleness kills scenes.** Speaker case, missing
  final period, double space, curly apostrophe → hard failure after the one
  retry, whole scene lost (reproduced).
- **D4 [MED] Dialogue check masked** by other errors (`if not errors:`,
  `:347`) — retry feedback incomplete, wasting the single correction.
- **D5 [LOW] No capacity/speaker sanity.** Unlimited words per shot,
  dialogue on invisible-anchor shots, speaker unchecked vs cast.

### Ten ≥2 shots — enforced in retry, dead in preflight
- **T1 [HIGH] Preflight climax check dead in production.**
  `generate_full_episode:782` calls preflight without `scenes=`, so
  `check_minimum_cuts_for_climax` always sees `[]` (`pipeline.py:92`). Same
  for `world_rules_path` — never passed by any production caller.
- **T2 [HIGH] Pacing warnings invisible + non-gating.** `pacing_warnings`
  never rendered in the production bible; `ready_to_generate` ignores it.
  Sample: warnings exist, sample says `ready_to_generate: true`. A human
  approving credits never sees them. Avant errors likewise unrendered.
- **T3 [MED] Relabel evasion.** Only ≥1 Ten required; model can label a
  trivial scene Ten and the real climax Sho with 1 shot. Single-scene
  episodes need no Ten at all.
- **T4 [MED] Exact-string fragility** downstream (`== "Ten"`); hand-edited
  `"ten"` silently gets 1-shot minimum (reproduced).
- **T5 [MED] Disproportionate failure.** Ten-1-shot after retry drops the
  whole scene instead of degrading to a loud warning.
- **T6 [LOW]** Ten shot durations unchecked (doc 2–3 s vs task 2–5 s);
  duplicated threshold constants in two files.

## A2. Full-logic deep-dive (beyond the diff)

- **F1 [HIGH] No LLM cost gate.** `llm_client.complete:56-59`: no
  temperature/seed/max_tokens/timeout/response_format, new client per call,
  usage discarded. Style notes trigger a second paid call even when attempt
  1 was valid. Worst case ≈ `2 + 14·num_scenes` calls; `--scenes`
  unbounded; no estimate, cap, or usage in output. Credit estimate covers
  Higgsfield seconds only (hardcoded 2.5 cr/s). At ~100 credits this is the
  money hole.
- **F2 [MED] Inconsistent error semantics.** Showrunner failure aborts
  episode; storyboard failure drops a scene; camera/prompt failure keeps
  shot invalid. API exceptions (429/auth/timeout) uncaught, no backoff, no
  checkpointing — mid-episode 429 loses all paid work. Corrupt lessons file
  crashes every persona; missing persona doc = FileNotFoundError mid-run.
- **F3 [MED] Validators raise instead of returning errors.**
  `_check_camera:445-451` TypeError on `duration=None`+INSERT_MACRO+paid
  (reproduced); `validate_shot_spec` TypeError on string duration;
  `_assemble_prompt` KeyError on missing keys.
- **F4 [MED] Dead code presented as live.** No production caller:
  `validate_director_prompt`, `detect_yoin_hold`, all settei image-ref
  builders, `frame_chain` (stitch drops audio, concat quoting breaks on
  `'`, temp file leaked), `lessons_learned.add_lesson` (lessons read, never
  written), Settei + Seiyuu personas. README promises six personas,
  `requirements.txt`, `.env.example` (absent in snapshot); sample_output is
  schema-stale (no dialogue/pre_reveal/shot_role/condition, Ten with 1 shot,
  `ready_to_generate: true`) and **no test loads it**.
- **F5 [MED] Regex fragility.** Frozen-photo verbs match "run**ic**
  keyboard" (the show's own prop), `close-up`, `rune`, `cute`; miss mouth
  moving, nodding, hair sway, flame dancing. Avant transition regex:
  metaphor false-positives, Slovenian false-negatives, and
  `requires_avant = num_scenes > 1 and …` means the original `--scenes 1`
  world-merge incident still silently happens. Placeholder regex rejects
  "a todo list", `<Kai> stands`. Slot validators are substring-presence:
  empty/duplicated/out-of-order slots pass.
- **F6 [LOW] Magic numbers** in three disagreeing sources (doc 03 tempo
  2.5–4 s, doc 05 single action 4–5 s, code 2–5 s; prompt 60–80 asked,
  50–95 tolerated, counted on LLM slots only so assembled prompt with
  anchor can far exceed; director caps 800 words / 5050 chars vs 5000
  elsewhere, unverified).
- **F7 [LOW] Hand-off gaps.** Sakuga: no function/dialogue/scenario.
  VideoPrompt: full scenario (can reintroduce reveal paraphrase) but no
  dialogue/story_trigger. Ekonte/Showrunner get full post-reveal anchor even
  for avant/pre_reveal scenes. Lessons/world-physics injected uncapped.
- **Test quality:** 225 tests, good fake-client harness, but presence-heavy
  (90 `assertIn`); newest features thinnest (pre_reveal 0, dialogue 3,
  Ten 2 task-wording only); no golden files, no sample re-validation, no
  fuzz/property tests; several tests assert the warning exists rather than
  the defect is blocked, encoding weak semantics.

## A3. Story-craft depth — the main concern

**Verdict: Showrunner is not grounded as a trained screenwriter/mangaka. It
is a structural labelling checklist plus two production constraints** (AVANT
split, everyday-magic inserts) around a premise the author already wrote.
Zero material in any doc or task text on dialogue craft, subtext, character
voice, want vs need, scene objective/obstacle, thematic argument,
setup/payoff, episode-vs-series arc (grep confirms absence).

| Doc | Lines | Story depth | What it is |
|---|---|---|---|
| 01 Showrunner | 96 | 2/10 | Kishōtenketsu definitions + canon guard + AVANT rule (~35 lines are settei-contamination guard, not dramaturgy) |
| 02 Settei | 49 | 1/10 story, 5/10 visual | Anchor format only; no interiority, voice, want/need |
| 03 Ekonte | 72 | 3/10 | 4 koma-wari bullets + good measured tempo; no page craft |
| 04 Sakuga | 198 | 7/10 camera | Deepest doc; measured, sourced, rules became validators |
| 05 7-slot | 64 | compiler spec | Adequate; intention dropped at compile |
| 06 Seiyuu | 50 | 2/10 | Wrong production model (see below), half LUFS, never called |

198 lines on where the camera sits, 0 on what a character wants.

Key evidence:
- Doc 01's Kishōtenketsu is honestly hedged (`01:17-22`) but definition
  without application: no worked example, no test for whether a Ten actually
  reframes Ki/Shō, no failure modes. "1 scene = 1 turn" (`01:24-28`)
  operatively means one function *label*; nothing requires value change.
- Canon guard checks against `world_bible.json` (`01:32-40`) — a file that
  does not exist in code and is never passed to the persona.
- **Showrunner is forbidden to write** (`01:93-96`; task `:195-197` "Do not
  invent…"). Canon protection is legitimate, but it means nobody in the
  pipeline is responsible for the story being good: premise beats are
  distributed into labelled boxes, downstream faithfully storyboards them.
- Ten quota: code requires a Ten whenever `num_scenes > 1`, so a 2-scene
  episode is forced Ki+Ten with no Shō/Ketsu — a mandatory twist label, not
  Kishōtenketsu. Structure as quota.
- Doc 02: no voice sheet (register, tics, never-says, want/need/flaw),
  expression mentioned once (`02:11`), absent from sheet spec; state
  variants missing — the gap `pre_reveal` later patched downstream.
- Doc 03: no page unit, hence no page-turn reveal (manga's strongest
  structural device), no silent panels, gutter closure, balloon flow,
  dialogue density. "Start/end frames = manga page" (`03:29-30`) unfounded.
  Persona numbering drift (`03:71` "Sakuga DP (persona 5)").
- Doc 06 teaches the wrong model for anime: dialogue-first is Western
  practice; Japanese anime overwhelmingly uses **afureko** (record to
  picture) — which is exactly Yugi's silent-mouth + post-dub route doc 06
  argues against. No delivery direction; LUFS spec in a persona doc; persona
  never called; forbidden from fixing unspeakable lines (`06:47-48`).

**Sample output as story evidence** (`axonris_2_scenes.md`, "all automatic
checks passed"): function labels inverted (sc01 "Ki" contains the whole
climax; sc02 "Ten" contains no turn, just repetition + resolution — quota
produced the label); scenario paraphrases premise (same events/order/wording);
the single dialogue line states the theme aloud, no interlocutor/subtext/
voice; unfilmable interiority ("he realizes…", "determination in his eyes")
despite "only what is seen and heard"; no obstacle/stakes/antagonist after
shot 1; doc 01's own everyday-grounding rule violated; canon (past-life
identity, age) silently dropped; FORGE worn pre-forging via anchor. Every
defect is invisible to every validator, because validators check form, never
story. This is the expected output of current docs+schema, not an LLM failure.

## A4. Library deep-dive + detail hunt

- **Completeness ~40% stands; do not raise.** Zero new knowledge docs, zero
  gold examples since last audit; new code mostly uncalled. Only 4 of 6 docs
  ever reach an LLM. Library 3,808 words / ~6,780 tokens; gold
  input→output examples: **0 in all six docs** (every persona zero-shot).
- **Doc↔code contradictions (confirmed):** doc 01 names files/fields that
  don't exist (`script_scenes.json`, `world_bible.json`,
  `use_protagonist_settei`), AVANT spec (4–8 s, 2–4 shots, anchor on last
  avant shot) vs code (max 3 shots, anchor banned from all avant, no sc00),
  everyday inserts 1–1.5 s vs `MIN_SHOT_SEC=2.0`. Doc 04 role durations
  mostly below `MIN_SHOT_SEC`; yoin ~10 s hold unreachable under 5 s cap +
  3 shots/scene; anti-monotony rule can only trigger across scenes while
  Sakuga sees one shot. Doc 05 "60–80 words" vs 60–100-word anchor inserted
  into SUBJECT (assembled ≈120–180); "OBVEZNA" anti-aura sentence is opt-in
  default-off; Type-B carry fields don't exist; LLM asked for
  environment_lock slot then discarded. Doc 06: `sfx_cues`, Kokoro, MMAudio
  absent; `loudnorm=-14 LUFS` is invalid ffmpeg syntax.
- **Routing flaw:** `persona_prompt.py:28-49` injects only the persona's own
  doc whole, uncapped — but Ekonte needs doc 04 roles, VideoPrompt needs 04
  lens + 02 anchor rules. Gaps patched by task-string fragments: a second,
  invisible library. ~23,700 system tokens per 2-scene episode before tasks;
  every retry resends the full doc. Rule-ID/coverage: **0%**, unchanged;
  only unresolvable `G-1246…G-1257` provenance tags, decision log not in repo.
- **Terminology drift:** Ten = preobrat/vrhunec/twist/**climax** in code,
  while doc 01 says Ten need not be climax — semantic drift with enforcement
  attached. avant/pre_reveal conflated in comments though distinct
  mechanisms. Persona numbers off-by-one vs doc numbers. "Bible" = three
  artifacts. `start_frame` = text/file/chain-input. No dataclasses — "ShotSpec
  contract" is implicit in `.get()` calls.
- **Language drift:** docs/README Slovenian, code/prompts/errors English,
  `_JSON_RULE` forces English answers from Slovenian system docs; dialogue
  language never specified in Showrunner task; placeholder detection
  English-only.
- **Missing topics:** acting/expression, lighting design, color script
  (condition enum exists, never applied downstream), background direction,
  editing rhythm/assembly, sound, continuity ledger, dialogue craft,
  generator dialects/negative prompts, compositing, glossary, failure-mode
  catalogue.
- **Code rules with no doc:** era coherence, world-rules checker, director
  validator, image tiers, pre_reveal, dialogue assignment, credits model. A
  library reader cannot predict actual validation.
- **Schema drift:** sample output stale yet `ready_to_generate: true`, README
  presents it as current example; no schema version field; production bible
  direct-indexes and will KeyError on older/partial JSON.
- **Story leakage in "generic" code:** `#ff8a3d` examples, hardcoded `03:14`
  era regex in shot_spec (contradicting its own "canon never hardcoded"),
  Glowing Elemental choice, names in comments — mechanism/story separation
  the project elsewhere insists on.

## A5. Missing persona: Script Editor / Story Doctor?

**Yes — add one, as a diagnostic gate, not a second writer; and enrich doc
01/02 simultaneously** (the editor cannot invent voice sheets/want-need inputs
Showrunner lacks). Not either/or.

- Folding into Showrunner fails: the existing self-correction loop is the
  experiment already run — same persona, own output in context, formal errors
  → fixes form, anchors on its story choices. No fresh-eyes pass exists.
- Cost is decisive in favour: ~29 LLM calls per 4-scene episode today;
  editor = 1 call/episode (must see all scenes for arc/setup-payoff), +1
  rewrite only on FAIL ≈ +7% LLM cost, zero Higgsfield credits, and it gates
  *before* Ekonte so a failed story stops burning the other ~28 calls.
- Risks/mitigations: editor invents canon → notes-only structure, line
  proposals marked as proposals, canon rule applies verbatim. Editor flattens
  Kishōtenketsu into 3-act conflict advice (LLM default) → doc 07 forbids
  "add a fight" as default note; Ten judged on reframing. Non-convergence →
  cap 1 editor pass + 1 rewrite + deterministic re-check; WARNs to human.
  Rubber stamp → structured findings with mandatory evidence quotes.
- Architecture: Showrunner → deterministic story metrics (free) → Script
  Editor (verdict PASS/WARN/FAIL, findings[], line_proposals[]) → FAIL routes
  to Showrunner rewrite (max 1) → Ekonte. Editor malformed output retries
  via `_ask`; story FAIL is data, never `LLMOutputError`.

---

# B. Recommendations (prioritised)

## Must-fix (before spending credits on a reveal/dialogue scene)
1. **pre_reveal structured anchor.** Replace sentence-trimming with
   identity/reveal-trait fields (or clause-level trim + minimum-identity
   assertion + empty-result error). Validate `exclude ⊆ anchor hexes` at
   entry; `pre_reveal` + empty exclude = error. Excluded hex/trait in any
   slot/frame of avant/pre_reveal shot = retry error, final assembled-prompt
   scan in preflight. Add the 9 missing tests (sample anchor trim, trait
   without hex, typo color, `"true"` flag, sequence ordering, settei ref).
2. **Dialogue reaches generation.** Pass dialogue to Sakuga (duration floor
   from line length; ban PARALLAX_FREE/PILLOW/INSERT for speaking shots) and
   to VideoPrompt/adapter with explicit mode incl. `silent_mouth_postdub`
   (SOUND/TALK templates, dub payload in generation.json). Sequence-order
   check; normalize comparison (casefold speaker, whitespace, quotes) while
   storing canonical scene text; always run Counter check.
3. **Wire the safety net.** Pass `scenes=` (and world_rules_path or delete
   it) at `scene_pipeline.py:782`; render pacing/avant findings in bible;
   decide gating for `ready_to_generate`. Sample re-validation test in CI
   (approved earlier, still absent); regenerate stale sample.
4. **LLM cost gate.** Temperature ~0.2–0.4, max_tokens per persona, timeout,
   usage accounting in episode dict, `--scenes` cap, pre-run estimate.
   Notes-only retry should not re-ask a valid answer.
5. **Script Editor gate + story metrics + voice sheets** (doc 07 skeleton in
   appendix; deterministic metrics: line-length capacity, exposition markers,
   unfilmable-interiority lexicon, premise-paraphrase overlap, value-change,
   setup/payoff accounting — heuristics as notes, hard errors only for
   capacity/value/unplanted-payoff). Schema fields: `objective`, `obstacle`,
   `turn`, `value_in/out`, `setups[]`, `payoffs[]`.

## Should-fix
6. Enrich doc 01 (scene anatomy, dialogue rules, gold + annotated-bad example
   pair — current sample annotated is ideal), doc 02 voice sheets, fix
   Ten-quota for 2-scene episodes (allow honest Ki+Ketsu).
7. Correct doc 06 afureko model; wire Seiyuu (line measurement → duration)
   or remove its promises; move LUFS to mix spec.
8. Wire or delete dead code (director validator, yoin, settei refs,
   frame_chain, add_lesson); README truth pass (requirements/.env.example,
   six-persona claim, new mechanisms).
9. Regex hardening: frozen-photo stems (word boundaries, mouth/nod/sway
   verbs, scan all motion text), avant `--scenes 1` hole, placeholder
   Slovenian terms, slot validator structure (order/duplicates).
10. Validators return errors, never raise (F3 crash class); one documented
    error policy; checkpoint scenes; validate lessons/world-rules at startup.
11. Rule IDs + coverage test; single source for duplicated constants/rules
    (doc↔task↔validator hand-copies); schema version field.

## Nice-to-have
12. Doc 03 page craft (page-turn Ten placement, silent panels, McCloud
    transitions) or drop manga-page claim; fix persona numbering.
13. Gold few-shot examples per persona (still zero); per-persona doc subsets
    under token cap instead of whole-doc injection.
14. Episode/series arc fields once multi-episode state exists; state ledger
    (character/prop/palette/geography) across scenes.

## Sources (real; extract, don't copy)
McKee *Story* (value-change, subtext); Truby *The Anatomy of Story*
(want/need, moral argument); Egri *The Art of Dramatic Writing* (premise as
argument); Field *Screenplay* (contrast case); Snyder *Save the Cat* (board
process, not 15 beats); Mamet *On Directing Film* (objective/obstacle/why
now); McCloud *Understanding Comics* + *Making Comics* (gutter, transitions,
silent panels); Lamarre *The Anime Machine*; Glebas *Directing the Story*.
Search topics (verify before citing): Kishōtenketsu scholarly treatment
beyond blogs; Tezuka panel rhythm; Toriyama craft interviews; afureko
practice; manga page-turn reveal (mekuri); writers'-room breaking-story
process.

## Appendix: doc 07 skeleton (copy-paste)

```markdown
# Script Editor / Story Doctor -- svež pogled PRED ekontejem
Vir: standardna praksa script editorja (sveže oči, ne avtor) + hišna
struktura Kishōtenketsu (01). Ta persona NE piše zgodbe in NE spreminja
kanona -- diagnosticira in vrne Showrunnerju.

## Vloga
Prebereš VSE scene epizode skupaj. Naloga ni "bolj razburljivo", ampak:
vsaka scena nekaj SPREMENI, Ten PREOKVIRI Ki/Sho (ne samo stopnjuje),
dialog govori v podtekstu, vsak setup dobi payoff ali carry-over.

## Prepovedi
- Ne izmišljuj likov/pravil/dogodkov. Predlagaš smer, ne nove zgodbe.
- Ne vsiljuj 3-aktnega konflikta; "dodaj boj" ni privzeti nasvet.
- Vsaka ugotovitev MORA citirati dokaz iz scene.

## Kontrolni seznam (PASS/WARN/FAIL + dokaz)
1. VREDNOST: stanje začetek != konec. "Predstavi lik" ni sprememba.
2. TEN: spremeni pomen Ki/Sho. Večja eksplozija/ponovitev ni Ten.
3. KETSU: spravi Ki/Sho s Ten; ni samo konec.
4. WANT/NEED: lik zasleduje want; zgodba pritiska na need.
5. SETUP/PAYOFF: vsak setup poplačan/carry-over; payoff posajen.
6. DIALOG: podtekst; nihče ne razlaga tistemu, ki že ve; glasovi
   ločljivi brez imen; replika izgovorljiva v dolžini kadra.
7. POKAŽI, NE POVEJ: brez nefilmabilne notranjosti v scenariju.
8. KANON + GLAS: world_bible in voice sheeti.
9. VSAKDANJA KODA (01): sistem v majhnem dejanju pred demonstracijo.

## Izhod
JSON: verdict, findings[] {scene_id, rule_id, severity, evidence_quote,
problem, fix_direction}, line_proposals[] {scene_id, original, proposed,
reason}. FAIL pri 1,2,5,8. Struktura → Showrunner prepis (max 1 krog);
line_proposals so predlogi, ne ukazi.
```

---

# C. Risks

- **Credit burn on invisible defects:** pre_reveal identity loss/leak,
  dialogue-blind tier/duration, and unrendered pacing warnings all pass
  `ready_to_generate` today; at ~100 credits one reveal scene can waste a
  meaningful fraction before a human sees why.
- **Story quality ceiling:** without voice sheets, scene anatomy, or a
  fresh-eyes gate, output quality is capped at premise paraphrase with
  correct labels — the sample is the proof, and more prompt prose in docs
  03–05 will not move it.
- **Editor flattening Kishōtenketsu** into conflict-escalation if doc 07
  doesn't explicitly forbid it; LLMs default to Western advice.
- **Drift compounding:** docs, task strings, validators, README and sample
  each describe a slightly different pipeline with no rule IDs/version stamp
  to detect it; every sync adds mechanism faster than docs/tests follow
  (pre_reveal shipped with 0 tests).
- **Silent failure modes:** `--scenes 1` world-merge, dead preflight checks,
  lessons never written — the system reports readiness it has not verified.
- **Suspicion (unverified):** 5050 vs 5000 director cap; doc 04 pacing stats
  threshold sensitivity; Slovenian docs measurably degrading English JSON
  output (needs A/B); Ekonte omitting/misplacing `pre_reveal` in live runs.

# D. Questions back for Claude

1. pre_reveal: structured anchor fields, or clause-trim + identity assertion?
   Which anchor shape will real projects use — is the sample anchor typical?
2. Dialogue mode: where does `silent_mouth_postdub` compile — VideoPrompt
   task, adapter stage, or both? Who owns line-length→duration floor?
3. Was `scenes=` omission at preflight call intentional (monorepo divergence)
   or a sync gap? Same for world_rules_path.
4. Sample regeneration + re-validation test: approved earlier — what blocks it?
5. Script Editor: accept doc 07 gate + 1-rewrite cap? Where do voice sheets
   live (doc 02, world_bible, per-project JSON)?
6. Doc 06: correct to afureko model and wire Seiyuu, or retire the persona?
7. Ten semantics: is Ten=climax intended, or should the ≥2-shot rule key on
   a separate climax flag so a quiet Ten stays legal?
8. LLM budget: acceptable calls/episode and cost ceiling? Temperature/model
   choice rationale for gpt-4.1?
9. Rule IDs: color/avant only or whole library (Yugi's open decision) — what
   does implementation cost each way?
10. Which dead code is scheduled wiring vs deletion (director validator,
    yoin, settei refs, frame_chain, add_lesson)?

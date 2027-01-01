# AXONRIS — Missing Roles and Key Changes (deep analysis for Claude)

## Kratek povzetek za Blaza (SL)

Pipeline ne rabi 25 novih agentov. Rabi **tri manjkajoče ustvarjalne vloge** (Enshutsu — režiser epizode, ki odobrava kadre; Sakkan — korektor, ki lovi odstopanja lika; Onkyō — zvočni režiser), **dve aktivirani** (Settei, Bijutsu), **montažo pred generiranjem** (animatic lock) in **deterministično kodo** namesto person za sledenje, kontinuiteto, paleto, arhiv in QC. Največje nevidno tveganje: ~100 kreditov ne zadošča za epizodo ob ponovitvah, drugo pa je 12-letni junak kot policy površina na YouTubu in generatorjih. Najhitrejši dobički: odobreni keyframei pred video porabo, ena objava z dvema jezikovnima zvočnima sledema namesto dveh objav, in pogojna objava (unlisted test) za AI oznako.

---

*Method: web research 2026-12-27 against primary/professional sources; prior reports (POST-SYNC-STORY-AUDIT, TOOLS-STRATEGY, HIGGSFIELD-ANIME-STUDIO) skimmed to avoid duplication. Known gaps from the brief (dialogue lost before VideoPrompt, no `silent_mouth_postdub`, MAX 3 shots/scene, scene-level `is_avant`, shallow Showrunner, missing Script Editor, library ~40%, no reference pack, no state ledger, no LLM cost gate, stale samples) are NOT repeated as findings. Verified fact vs opinion is labelled; unconfirmed is marked. Prices/rates are as reported on cited check dates — re-verify before spending. Not legal advice.*

# A. Analysis

## A1. Missing agents/roles — verdict per candidate

Core finding (opinion): real studios separate **creative judgment** (personas) from **tracking, checking, assembling, archiving** (code). An LLM persona reporting status, continuity, palette compliance, loudness or file versions can hallucinate the very facts it must guarantee. AXONRIS needs ~6 persona additions/activations and ~8 code systems, not 25 personas.

### Adopt as persona

| Role | Real-studio function (verified) | Here: in → out, position | Absence costs |
|---|---|---|---|
| **Enshutsu** (episode director) — most valuable missing role | Creative/coordinative supervision of an episode: approving layouts with the animation director, overseeing compositing/art/CG, directing action, coherence across episodes. Sakuga Blog glossary https://blog.sakugabooru.com/glossary/page/2/ ; AJA, *Manual for TV Anime Series Production Assistants* https://aja.gr.jp/download/ | Showrunner intent + Ekonte shots → approved/rejected shot list with staging/acting/camera/cut-length notes, retake reasons. Between Ekonte and Sakuga/VideoPrompt, and again reviewing takes. Must have veto. | Ekonte proposes and approves its own staging; nobody owns "does this sequence play cut to cut" before credits are spent. |
| **Sakkan** (animation director / on-model corrector) | Supervises animation quality/consistency, correcting cuts that deviate from designs; chief sakkan enforces series-wide look. Sakuga Blog (above); Anime News Network, *Guide to Anime Ending Credits* https://www.animenewsnetwork.com/feature/2016-03-16/your-ultimate-guide-to-anime-ending-credits-part-i/.99852 | Settei sheets + start/end frames + takes → on-model verdict per cut (face, hair silhouette, age/proportion read, costume, FORGE state), correction notes as regeneration deltas. After keyframes and after generation. Needs vision input; verdicts are triage, not ground truth (reliability **unconfirmed**). | Identity drift is discovered by the audience, not the pipeline. Sakuga proposes motion; nobody corrects. |
| **Onkyō** (sound director) | Manages all sound: dialogue, effects, BGM. AJA manual (above). | Locked shot list + dialogue/durations → per-shot sound plan (silence/ambience/effect/music cue, in/out, intelligibility under post-dub). Parallel to Ekonte so shot lengths serve sound; finalised after edit lock. Absorbs sound designer, voice director, composer brief. | Sound pasted on after picture lock; pauses/impacts/music have no designed relation to cuts. |
| **Henshū** (editor / animatic editor) | Editors connect cuts, adjust to fixed duration; same material, different edit, different impression (AJA). Western animatic editor: timed boards+audio, locked animatic, edit list. Animation Insider, *Animatic Editor – DreamWorks* https://www.animationinsider.com/2016/10/animatic-editor-dreamworks/ | Shot durations + scratch dialogue/music → **animatic lock before generation**; takes → picture lock, trim/extend, retake list, EDL. Two entries: pre- and post-generation. | Shot lengths decided by generation defaults; rhythm is an accident; timing errors found after credits spent. |
| **Settei** (character/prop designer) — activate, don't invent | Reference materials: model sheets for characters/mecha/props, background art; designer draws sheets, design creates worldview. Gundam Unofficial, *Process Glossary* https://www.gundamunofficial.com/production/process.html | Character/world bible → versioned reference pack (turnaround, expressions incl. mouth shapes, costume states, age/proportion lock, NEVER list). Pre-production, before Ekonte. | Every shot re-invents the character in prose; VideoPrompt inherits inconsistency it cannot fix. |
| **Bijutsu** (art/background director) | Decides background style, art boards set atmosphere/palette, checks finished backgrounds. AJA; Gundam Unofficial. | Location + time/weather/story state → art board / background plate brief, geography/light-source continuity. Parallel to Settei. Owns color-script artifact. | Locations are generic prompt scenery; geography flips between cuts. |
| **Localization adapter** (post-lock only) | Timed-text style guides: duration limits, line breaks, KNP consistency tables. Netflix Partner Help, *Timed Text Style Guide* https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements | Locked SL dialogue+timings → EN subtitles / adapted dub lines fitted to same mouth windows; terminology glossary. After lock, never before. Slovenian reading-speed limits **unconfirmed** — don't import English numbers. | Terminology drift; English version becomes a second inconsistent canon. |
| **YouTube packaging/retention analyst** (post-lock/post-publish only) | CTR = clicks per thumbnail/title impression; retention = drop-off points; high CTR + low retention = promise not delivered. YouTube Insider, *4 metrics* https://blog.youtube/creator-and-artist-stories/master-these-4-metrics/ | Locked episode + title/thumbnail candidates → packaging that promises what the episode keeps; after publish, retention postmortem → next episode's hook. No pre-lock authority over story. No CTR thresholds invented — own-channel baseline only. | Packaging guesswork; drop-off points never become production knowledge. |

### Adopt as deterministic code (not personas)

| System | Real function (verified) | Here |
|---|---|---|
| **Production desk / shinkō tracker** (= Western production manager) | PA oversees episode process: assets, schedule, budget, assignments; production desk for whole series. AJA manual. | All outputs/jobs/approvals/retakes/costs → cut status table, blocked-by, next-action queue, spend log. Wraps pipeline, no creative authority. Absence: no authoritative answer to "what is approved/generated/dubbed/edited?" |
| **Script supervisor / continuity ledger** | Maintains script integrity and continuity, running-time estimates, breakdowns, dialogue accuracy, editorial documentation. Screen Ireland, *Script Supervisor Competency Framework* https://www.screenireland.ie/images/uploads/general/Booklet_14_-_Script_Supervisors_Department_2024.pdf | Per-shot state record (positions, costume/damage/prop, screen direction, time, approved vs dubbed dialogue), conflict flags before VideoPrompt and edit lock. |
| **Shikisai palette enforcement** | Color designer sets series palette + light-condition variants; per-episode coordinator assigns scene palettes; checker verifies. AJA; Gundam Unofficial. | Color law as named tokens → per-scene palette injected into prompts/briefs; post-generation palette sampling as flag-for-review (auto-reject **unconfirmed** until tested). Creative palette decisions merge into Bijutsu/Settei. |
| **Satsuei compositing execution** | Marriage of elements into finished picture with harmonising filters/effects. Sakuga Blog; AJA. | Clips + approved grade/glow/join recipe → composited, color-matched sequence, recipe recorded per shot. Effects *specification* merges into VideoPrompt. Absence: raw generations read as separate AI clips, not one film. |
| **Afureko recording-package generator** | Voice recorded after animation near-complete; script reformatted into recording script by cuts. Gundam Unofficial. | Locked edit + dialogue/mouth windows → recording sheet (line, character, target duration, timecode, intent from Onkyō, guide track) + measured-take placement report. Matches creator's silent-mouth post-dub route exactly. |
| **QA/QC delivery gate** | Automated checks (codec/fps/resolution/loudness/integrity) + manual review. Secondary delivery-QC summaries; platform specs **unconfirmed** for YouTube until target written. | Master+subs+thumbnail → decode, black/freeze, silence, loudness/true-peak, dialogue-onset vs mouth window, subtitle timing, naming/version. Gate before upload; lighter per-take QC after generation. |
| **Asset registry / archivist** (= settei seisaku) | Documents setting needs, orders/collects sheets, delivers to animators (Gundam Unofficial); archive lead: taxonomy, metadata, preservation (Aardman role profile https://jobs.aardman.com/popups/displayfile.aspx?StoredFilePathID=sfK9IKuMHFK6FLH9HtNStQ). | Asset order list from breakdown (missing sheets block generation) + registry of approved versions: stable IDs, hashes, provenance (model/settings/seed), rights log. |
| **Metrics/cost ingestion** | — | Retention/CTR import, credit spend per finished second; feeds analyst persona and desk tracker. |

### Merge into existing (no new seat)

- **Layout** → Ekonte as mandatory output fields (framing, positions/scale, background area, camera, start/end composition). Anime layout = refined storyboard per cut worked on separately by background/key animators (Gundam Unofficial). Absence: Ekonte describes action, not composition; model invents staging, frames can't chain.
- **Color script** → artifact owned by Bijutsu, enforced by Shikisai code. Pixar practice: painted frame per scene showing light/color progression and emotional arc (Khan Academy/Pixar, *Color scripts* https://en.khanacademy.org/computing/pixar/art-of-lighting/introduction-to-virtual-lighting/v/colorscripts). Critical here because color carries story meaning (blue compilation vs black/orange FORGE).
- **Background art director (Western)** = Bijutsu. **Sound designer, voice director, composer brief** = Onkyō. **Western editor** = Henshū.

### Reject as separate role

- **Seisaku / production committee / producer persona** — business producer = investors, money, contracts (AJA). Creator keeps greenlight/budget; code tracks. A producer persona would re-narrate the creator's decisions and could launder unapproved spend into apparent approval.
- **Western storyboard artist** — Ekonte already occupies the seat with stricter timing discipline (numbered cuts, dialogue, estimated duration: Gundam Unofficial). Two personas = two competing shot lists. Borrow only the animatic step.
- **Music supervisor** — finds/budgets/licenses existing music (Composer Culture https://composerculture.com/articles/film-music-team-roles-guide). No catalogue to clear at this scale; licensing commercial tracks is rights risk without benefit. Composer *brief* lives in Onkyō.

### Resulting pipeline (opinion)

```text
PRE-PRODUCTION: Settei + Bijutsu (+color script) → asset registry (code) → reference packs
PER EPISODE: Showrunner → [Script Editor, prior report] → Ekonte (+layout fields)
  → Enshutsu approval → Henshū animatic lock → Onkyō sound plan (parallel)
  → Sakuga → Sakkan frame check → VideoPrompt → generation → Sakkan take check
  → Satsuei compositing (code) → Henshū picture lock → Afureko package (code)
  → creator post-dub → mix → QA/QC gate (code) → Localization → packaging
  → publish → retention postmortem → next episode
WRAPPING (code): production desk · continuity ledger · palette checker · asset registry
```

Design rules: every persona must be able to **reject** with structured reasons (comment-only = decoration); every code role writes one authoritative record personas read but cannot overwrite by assertion; Enshutsu/Sakkan/Henshū exist because proposer ≠ approver; Onkyō/Henshū enter **before** generation, afureko/localization/retention only **after** lock.

## A2. Key changes that most raise final-product quality

1. **Approved stills before video spend.** Higgsfield images ~0.5 credits each (Nano Banana 3 1K, checked 23 Dec 2026) vs Kling 4.0 720p 2.5 credits/s — keyframe iteration ~1/25 the cost of a 5 s clip. Settei sheet + background plates + approved keyframes first; video only animates approved frames. [Higgsfield Credits per Model, Dec 2026](http://getborderready.com/higgsfield-credits-per-model/) Reference-sheet contents: turnaround, expressions incl. mouth shapes, palette hexes, ALWAYS/NEVER block, age-proportion lock. [Adobe Firefly, *Character design sheets*](https://www.adobe.com/uk/products/firefly/discover/character-design-sheet.html)
2. **Right consistency stack; wrong tools named.** Base IP-Adapter (subject-agnostic, Apache-2.0) + per-character LoRA + ControlNet depth/lineart. **Do not** build on IP-Adapter-FaceID/InstantID/PuLID for a stylised 12-year-old anime face — human-face embedding systems; may not detect the face at all (**unconfirmed** for this design, test one still). [Nebula/Higgsfield Identity synthesis, 2026-05-30](https://github.com/justinperea/nebula-nodes/blob/HEAD/docs/perplexity-research/Nebula%20Character%20+%20Higgsfield%20Identity%20—%20Research%20Synthesis.md) LoRA: 10–30 images, rank 16–32 typical; cloud FLUX.1 fast training $2/run/1,000 steps (fal, checked Dec 2026) — cheaper and safer than local training under BSOD risk. [fal, *Fine-Tune FLUX*](https://fal.ai/learn/devs/how-to-fine-tune-flux-with-the-api) FLUX.1 [dev] licence: outputs commercial, weights/derivatives non-commercial — verify before monetised release. Seed ≠ identity; log seed+params+reference version per shot for reproducibility only. [SkillVeris, *Control Beyond the Prompt*](https://www.skillveris.com/blog/image-generation-control)
3. **Plate-first backgrounds.** One approved empty plate per location/angle reused as reference/start frame/compositing plate; ControlNet depth fixes layout, lineart fixes outlines. Even so, ontology drift persists — structural control reduces, doesn't eliminate. [Springer, *Ontology Inconsistency in AIGC*](https://www.springerprofessional.de/discussion-on-the-ontology-inconsistency-and-3d-model-generation/51968772)
4. **Animatic + sound plan before generation** (Henshū/Onkyō, A1). Timing and dialogue duration decided when fixing costs a dragged panel, not credits. Retention: Intro = % watching after 30 s; promise in first frame/line, first micro-payoff before 0:30, no logo cold open. [YouTube hooks, first 30 seconds](https://idyllcreative.com/blog/youtube-hooks-first-30-seconds/) Benchmarks (≥60% at 0:30) are opinion, not official.
5. **Finishing layer (Satsuei).** DaVinci Resolve free: node grade, Fusion compositing, Fairlight, UHD export no watermark; Studio $295 one-time only if Magic Mask/noise reduction recurs (checked Oct–Dec 2026). One show LUT/node tree, shot-matching before creative grade, qualifier fixes for locked palette. [DaVinci Resolve Free vs Studio](https://pacinghouse.com/guides/davinci-resolve-free-vs-studio/)
6. **Upscale keepers only, interpolate per-shot.** Free Video2X/REAL Video Enhancer (Real-ESRGAN/Real-CUGAN/Anime4K + RIFE) run on Vulkan — correct route for RX 7800 XT, no ROCm needed; speed on this card **unconfirmed**; chunk by shot under BSOD caution. RIFE warps fast sakuga motion; native 24 fps may look better. Topaz $299/yr only if free fails QA. [Free Topaz alternatives, checked 14 Dec 2026](https://freeaiswap.com/guides/topaz-video)
7. **Audio discipline.** Master −16 to −14 LUFS integrated, true peak ≤−1 dBTP; YouTube turns loud down, never quiet up; measure exported file. [Best LUFS for YouTube, Oct–Dec 2026](https://ytmath.com/blog/best-lufs-for-youtube/) Music/SFX: YouTube Audio Library + CC0/CC-BY Freesound with per-file licence log; Epidemic €7.99/mo or Artlist €9.99/mo (yearly, checked 23 Dec 2026) only when catalogue gaps cost more time. [Epidemic vs Artlist](https://tallyterms.com/blog/music-licence-subscriptions-for-creators)
8. **One upload, two languages.** Multi-language audio: SL master + EN dub track + localised title/thumbnail/subtitles on one video; needs Advanced-features access; delete auto-dub before manual track. [YouTube Help, *Add multi-language features*](https://support.google.com/youtube/answer/13338784?hl=en-GB) Slovenian support/eligibility **unconfirmed** — check Studio → Languages. Separate SL/EN uploads split signals and invite reused-content optics. Own-voice dub is also a trust asset after 2025 AI-dub backlash. [AI dubbing and audience trust, 26 Dec 2026](https://kompozy.io/guides/ai-dubbing-and-audience-trust)
9. **Lip-sync as repair, not plan.** MuseTalk (MIT, commercial-usable) / LatentSync 1.6 (Apache 2.0, 18 GB VRAM) free; Wav2Lip weights non-commercial — avoid for monetised YouTube; Sync Labs $0.05/s paid repair (~$3 per 60 s dialogue). All human-face systems; anime-face performance and ROCm support **unconfirmed** — test one shot before designing around it. [Free AI Lip Sync Generators 2026](https://percify.io/blog/the-best-free-ai-lip-sync-video-generators-for-instant-content-creation)
10. **Archive like a studio.** Git LFS free 10 GiB storage+bandwidth/mo fits packs/keyframes/LoRAs/masters, not all raw takes (checked Oct–Dec 2026). [Git LFS costs](https://www.interlinkedfiles.com/research/git-lfs-storage-and-bandwidth-costs) Keepers+manifests in LFS, raw takes local+backup, versioned naming (`ep00_sc01_sh01_v003_720p_kling40_seed12345.mp4`), never overwrite QA'd/published versions. Never let the only character sheet live in a vendor UI.

## A3. Tools (free first; per-episode cost, ~3 min)

| Need | Free | Paid (only if free fails) | RX 7800 XT |
|---|---|---|---|
| Keyframes/sheets/plates | ComfyUI + SDXL anime + base IP-Adapter + ControlNet; Higgsfield images 0.5 cr | fal LoRA $2 one-time | ROCm Windows now supported: RX 7800 XT explicitly listed (gfx1101), Win11, portable AMD build; prefer safetensors, CUDA-only nodes break. [Forge PC, *ComfyUI on AMD Windows*, docs read 2 Dec 2026](https://forgepc.co.uk/how-to/how-to-run-comfyui-amd-radeon-windows) |
| Edit/grade/composite/mix | DaVinci Resolve free | Studio $295 once | AMD/Windows standard; perf. **unconfirmed** |
| Upscale/interpolate | Video2X / REAL (Vulkan) | Topaz $299/yr | Vulkan route, no ROCm |
| Lip-sync repair | MuseTalk / LatentSync | Sync $5/mo + $0.05/s | **Unconfirmed** ROCm/anime |
| Music/SFX | YT Audio Library, Freesound CC0/CC-BY | Epidemic €7.99/mo, Artlist €9.99/mo | n/a |
| Subtitle timing QC | Whisper/faster-whisper offline (CPU int8 on AMD; GPU paths CUDA-oriented) | — | CPU route |
| Tracking/archive | GitHub Projects + LFS 10 GiB free | — | n/a |

**Episode arithmetic (rates checked 23 Dec 2026, re-verify):** Kling 4.0 720p 2.5 cr/s → 180 s = 450 cr single-pass; Flash/Wan 720p 1.5/s → 270; 1080p 3.75/s → 675. At 2–3 takes/keeper: 900–1,350 cr ≈ one Plus month (1,200 cr, $59/mo, $45 yearly). Starter 270 cr doesn't cover one episode even single-pass. ~100 cr on hand ≈ 40 s at 720p single-pass — a proof/trailer budget, not an episode. Anime Studio scene-group rate **unconfirmed**; read Generate-button cost in UI. Everything else can be $0; optional LoRA $2 reusable. [Higgsfield Credits per Model](http://getborderready.com/higgsfield-credits-per-model/)

Local scope on 16 GB (opinion): SDXL + IP-Adapter + ControlNet keyframes, Vulkan upscale, Whisper CPU — yes. FLUX inference quantised — plausible, **unconfirmed** speed/stability. FLUX LoRA training / local video — experimental capped tests only (BSOD history), not production path.

# B. Recommendations (prioritised)

## A — now (key difference, small effort)

1. **Budget gate with takes-per-shot.** Estimator: credits = seconds × rate × expected retakes; block when > balance; log cost per finished second. *Next step:* define the funded deliverable honestly (30–60 s proof at 480p/Flash draft → keepers re-rendered), hard takes cap per shot, before any generation.
2. **Enshutsu + Sakkan as reject-capable reviewers** (persona docs with structured verdict schema). *Next step:* doc skeletons mirroring Script Editor doc 07 pattern; Enshutsu gate between Ekonte and Sakuga, Sakkan gate on keyframes/takes.
3. **Animatic lock (Henshū) + sound plan (Onkyō) before generation.** *Next step:* timed boards/start frames + scratch SL dialogue + temp sound; edit list becomes duration contract for VideoPrompt.
4. **Settei/Bijutsu activation + asset order list (code).** Generation blocked when required sheet/plate missing or superseded. *Next step:* sheet spec with NEVER block + age lock; plate per location/angle.
5. **Production desk tracker + continuity ledger + asset registry (code, one record each).** *Next step:* SQLite/JSON schemas; personas read, code writes.
6. **Minor-lead policy checklist in preflight** (see C2): not-made-for-kids positioning, metadata discipline, no blood/wounds/sexualisation/romance/bedroom-bathroom for lead, thumbnail check. *Next step:* deterministic keyword/metadata scan + human sign-off field.
7. **Unlisted test upload** before Episode 0: check C2PA auto-labelling, multi-language eligibility, Slovenian support. *Next step:* one 30 s test, screenshot results into rights log.
8. **Rights/licence log per episode** (script drafts, reference provenance, plan tier + governing terms screenshot, music licence proof, voice recording dates). *Next step:* template in repo; confirm commercial rights tier in writing before monetised publish.
9. **Finishing recipe:** Resolve free show grade + Fairlight −14 LUFS/−1 dBTP + Vulkan upscale of keepers; QC gate code (decode/black/silence/loudness/subtitle timing). *Next step:* one recipe file + QC script run on proof scene.
10. **One-upload language plan:** SL master + EN MLA track + both SRTs; fallback EN primary + SL subtitles, never duplicate upload. *Next step:* verify Advanced features in Studio.

## B — next

- Shikisai palette tokens + sampling flags; color script per episode (Bijutsu).
- Satsuei compositing recipe recorded per shot; afureko package generator.
- $2 cloud character LoRA once settei dataset is curated; local ComfyUI ROCm capped test (safetensors, one SDXL keyframe, monitor thermals) before any batch.
- Localization persona + KNP glossary; packaging analyst with A/B title/thumbnail (winner by watch-time share; unavailable for MFK/mature — [growthlens summary](https://growthlens.me/learn/youtube-titles-thumbnails-ab-testing)).
- Lip-sync repair test on one anime shot (MuseTalk local/CPU or hosted) before relying on it.
- Retention postmortem loop with qualitative viewer feedback until ≥100 views unlock key-moments data.

## C — nice to have

- Resolve Studio / Topaz / Epidemic subscriptions when free route demonstrably costs more time.
- CLIP-based take ranking as Sakkan triage assist (validate against human verdicts first).
- Shorts funnel experiments (claim **unconfirmed** until tested on own channel).
- English dub via localization adapter once SL pipeline is stable.

# C. Risks (unseen, ranked)

1. **Budget reality.** ~100 credits cannot produce an episode once retries count (A3). Biggest risk: spending everything on unusable Scene 1 takes with no publishable unit. Post-mortem pattern: per-finished-episode cost, not per-generation price, is the metric; consistency anchoring is where episodes are won/lost. [dev.to, *Per-episode cost*](https://dev.to/mikao_zhao_8253a39fc2a76c/per-episode-cost-is-the-metric-ai-drama-teams-actually-track-ipp) 16-episode AI anime post-mortem: one decent clip ≠ 16 watchable episodes; QA/defect-hunting ate the schedule; text bible alone couldn't hold consistency; mid-clip morphing ~2.5 s. [liyuk.com, Dec 2026](https://liyuk.com/en/writing/2026/12/ai-anime-production-pipeline-s1/)
2. **Minor-lead policy stacking.** 12-year-old lead + dark violence touches four systems at once: made-for-kids designation (intended-audience test; animated general-audience = not MFK; wrong call = COPPA exposure) [YouTube Help, *Made for kids*](https://support.google.com/youtube/answer/9528076?hl=en); child-safety/misleading-family-content rules (cute lead + family-cartoon packaging + violence = age-restriction/feature limits) [YouTube Help, *Child safety*](https://support.google.com/youtube/answer/2801999); advertiser tiers (blood/wounds on lead, gore thumbnail); generator filters (Higgsfield terms prohibit minors depicted inappropriately — limited ban, not depiction ban; exact Kling wording **unconfirmed**; don't evade by misdescribing age). [aivideorated, Higgsfield minors, checked 21 Dec 2026](https://aivideorated.com/ratings/minors/higgsfield/)
3. **Duplicate-language uploads** split signals, invite reused/inauthentic optics (A2.8).
4. **Commercial-rights ambiguity.** Governing terms for Anime Studio-on-Kling output and whether current tier carries commercial rights are **unconfirmed**; "user owns output" ≠ copyrightable (US Copyright Office: human authorship required, mere prompts insufficient; EU/Slovenia rules not researched) ≠ non-infringing; non-Enterprise inputs/outputs may train vendor models; invisible C2PA may embed. [US Copyright Office, *Copyright and AI*](https://copyright.gov/AI/) · [genaipicks, Higgsfield vs Kling terms, verified 21 Dec 2026](https://genaipicks.com/blog/higgsfield-vs-kling-ai/)
5. **Channel-level inauthentic-content judgement.** "Inauthentic content" (renamed Jul 2025): original character/narrative explicitly allowed; same characters/situation/outcome episode after episode, templated mass production, shock-stitched clips not monetisable; judged on catalogue, not one video. Distinct situation+outcome per episode is a monetisation requirement. [influencermetric, Help read 14 Dec 2026](https://influencermetric.com/blog/can-you-monetize-ai-videos-on-youtube)
6. **Auto-labelling.** Non-realistic animation doesn't require AI disclosure [YouTube, *AI disclosure updates*, 27 May 2026](https://support.google.com/youtube/blog/424874071), but C2PA/detection may auto-label prominently and non-removably; YouTube says recommendations/monetisation unaffected, while a 2026 SSRN preprint (not peer-reviewed) associates labels with lower selection/watch time, concentrated in small channels. [SSRN 6885980](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6885980) EU AI Act Art. 50 from 2 Aug 2026: fictional anime ≠ deepfake on definitions found; solo-creator deployer status **unconfirmed**, needs legal check; don't strip provenance metadata. [European Commission, *Transparency rules*](https://digital-strategy.ec.europa.eu/en/node/17082/printable/pdf)
7. **Retention cold start.** Lore-first opening + no key-moments data under ~100 views = blind iteration.
8. **Music/Content ID ambush.** Free-tier AI music/unlicensed SFX can claim a breakout video; licence is dispute evidence, not immunity; never Content-ID-register non-exclusive tracks. [solotoolkit, AI music monetisation](https://solotoolkit.com/blog/ai-music-tools-creators/)
9. **QA labour sink / burnout.** Serialisation magnifies defects; scope creep and studio-grade quality bar kill solo series. Smallest shippable unit, locked scope, ship-then-iterate.
10. **Vendor/platform drift.** Model shutdowns, filter tightening on minor depiction, pricing/terms changes, EU enforcement maturing. Local archive of assets/settings; policy re-check before each release.

**Explicitly unconfirmed:** Kling minor-policy wording; Anime Studio rates and C2PA behaviour; Higgsfield terms current date; Slovenian MLA eligibility; EU deployer status; EU copyrightability; anime CTR benchmarks; SSRN effect sizes; ad-tier treatment of animated violence against fictional minor; FaceID/PuLID failure on this design; lip-sync on anime face/ROCm; palette-sampling gate reliability; Sakkan vision-judgement reliability.

# D. Questions for Claude

1. Enshutsu/Sakkan/Henshū/Onkyō: persona docs in studio_knowledge with reject schemas — which first, and do Enshutsu and Script Editor merge or stay separate gates (story vs staging)?
2. Production desk/continuity/registry: one SQLite store or three JSON records? Who writes — pipeline stages or a single desk module?
3. Budget gate: takes-per-shot assumption (2? 3?) and funded deliverable definition — 30–60 s proof, or buy one Plus month for production month?
4. Animatic stage: boards from local ComfyUI, Higgsfield images, or Muse keyframes — and scratch dialogue from Piper or creator rough take?
5. Settei dataset: curate 10–30 images for $2 cloud LoRA now, or wait until reference pack schema lands?
6. Local ComfyUI ROCm test: who runs the capped SDXL test on the RX 7800 XT, with what abort criteria (temp/time/BSOD)?
7. Policy checklist ownership: preflight code scan + whose human sign-off for minor-lead/metadata/thumbnail?
8. Rights log: confirm current Higgsfield plan tier and governing terms (Anime Studio vs Kling) — screenshot into repo before monetised publish?
9. Multi-language: does the channel have Advanced features, and is Slovenian MLA supported? Who checks Studio → Languages?
10. Sakkan vision input: which model/tool judges frames, and how are its verdicts validated against creator judgement before it can block a take?

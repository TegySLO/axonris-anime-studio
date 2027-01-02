# AXONRIS pipeline audit za Clauda — 2027-01-02

Statični pregled kode v axonris-anime-studio (master de0c880). Koda ni bila pognana.
Zaklenjeni workflow: manga → reference → prikaz kadra → Blaževa potrditev → generiranje → cel QC.
Zaklenjena časovnica: 02:30 pisarna, pot domov, 02:45 dom (ena ura, prazen hladilnik, ista posoda ramena iz omare do jedi), 02:55 igra, smrt točno 03:00 samo v kadru smrti.

## Zaključek
Pipeline ima gradnike, a ne zagotavlja workflowa. Validatorji so otoki brez klicatelja, opozorila ne blokirajo, potrditev uporabnika ni zapisana, dejanskega generiranja in obveznega QC po generiranju ni. `ready_to_generate=True` ni dokaz, da bo blok pravilen.

## P0 napake
1. Lažna zelena luč: `scene_pipeline.py:893-904` in `pipeline.py:144-160` ignorirata angle/reference/complexity/minor-safety warninge, manjkajoče reference, budget, potrditev, odprta vprašanja, časovnico in kontinuiteto. Testi to zaklenejo (`test_pipeline.py:37-40,74-79`, `test_scene_pipeline.py:387,397`). Popravek: en GenerationGateResult z blokatorji; test: brez reference / enak kot / odprto vprašanje → ready=False.
2. Ni stanja workflowa: ni manga panela, prikazanega kadra, potrjevalca, časa, hasha referenc. `production_gates.py:22-30` verjame vhodom. Popravek: BlockState MANGA_READY→REFERENCES_READY→SHOWN→USER_CONFIRMED→GENERATION_ALLOWED→GENERATED→QC; sprememba reference po potrditvi razveljavi potrditev.
3. Ni modela bloka: `scene_pipeline.py:30-32,311-344` do 9 kadrov, brez vsote ≤10 s; `_to_shot()` (480-516) ne nastavi block_id, camera_angle, reference_pack, clock, location, props. `pipeline.py:133-142` kadre brez block_id preskoči pri kotih. Popravek: GenerationBlock, 3 kadri, vsota ≤10 s, vsa polja obvezna.
4. Reference pack ne vidi slik: `reference_pack.py:64-87` preverja samo trajanje, število in vlogi start/end. Ne obstoj datoteke, 16:9, različnost, triptih, vrstni red, uro, hladilnik, posodo. Mid ni obvezen; ista slika 3x gre skozi. `pipeline.py:112-116` preverja na kader (1–2 referenci), ne na blok (3). Popravek: strukturirane reference s path/sha256/dimenzijami/panel_count/clock/food; triptih zavrni.
5. Kompleksnost zahteva 5+ referenc (`reference_pack.py:34-39`), razdelitev šele pri 8+ (45-61), orodje pa dovoli 3. Popravek: trda meja 3, sicer split/simplify.
6. Koti: `pre_generation_gate.py:28-44` ujame samo enak sosednji string; A-B-A, sinonimi, manjkajoč kot gredo skozi. camera_angle se v produkciji ne nastavi, shot_size ni kot. Popravek: enum kotov, len(set)==3.
7. Kanon nekonsistenten: smrt 03:14 v `projekt/lik/LIK.md:3`, `project_profile.json:20`, testi; igra 03:00 v CASOVNI-MODEL. `episode_ledger.py:105-115` preverja samo monotonost, manjkajočo uro spremeni v 00:00, in nima klicatelja. Popravek: en kanonični vir časovnice + točne vrednosti po blokih.
8. Ura v promptu: `episode_ledger.py:141-151` search() ujame samo prvo uro; "02:45 + 03:00" gre skozi; obvezna ura lahko manjka; analogna/telefonska ura nevidna. Popravek: clock_policy required/forbidden + expected + max 1, vseh polj in slike/videa.
9. Hrana/posoda: ni validatorja za prazen hladilnik, vir omara, vrečka vs posoda, isti design zaprta→odprta, dodatno hrano. `check_prop_continuity()` (43-54) gleda samo held_props, brez klicatelja. Popravek: prop ledger ramen_cup_01, design_id, source, state, location; testi za vrečko, hladilnik, steklenico, dodatno škatlo.
10. Budget ni povezan: `credit_budget.py` brez klicatelja; production_bible šteje 1 take, budget modul 2, številki se razlikujeta. Popravek: en izračun, dejanska kotacija in stanje, trda meja.
11. QC po generiranju ni obvezen; `vision_qc.py` samo contact sheet + barve, brez klicatelja. Contact sheet select not(mod(n,9)) pri 10 s/24 fps pokrije samo prve ~3,4 s. Popravek: vzorčenje čez celo trajanje + strukturiran QC po kadrih.
12. Color continuity primerja prvi kader s prvim, ne zadnjega s prvim (`color_continuity.py:20-30,42-51`). Frame chain ni povezan, stitch izgubi zvok, ni normalizacije fps/resolucije (`frame_chain.py:38-68`).
13. Manga/animatic/review so vsebinsko slepi: manga_layout gleda samo različne velikosti panelov; animatic manjkajoč zvok = 0; review gates ne gledajo kadrov/ur/hrane/potrditve.
14. Fail-open: kader brez prompta preskoči 7-slot; brez world_rules_path se pravila ne preverijo; neobstoječa datoteka pravil vrne [] (`pipeline.py:75-84`, `shot_spec.py:415-419`).
15. Monolog: `scene_pipeline.py:752-754` vedno "lips moving", čeprav je odrasli Axonris notranji monolog z mirnimi usti (KNJIGA-GLASOV). Popravek: channel po vrstici.
16. Lokacija/chain validatorja brez klicatelja; kadri nimajo location polja, vsi None gredo skozi kot ena lokacija.

## Vrstni red
P0: BlockState+potrditev, trda zapora ready, reference kot slike, enum kotov, en kanon časovnice, validator ur, validator hrane/posode, budget, obvezen QC + contact sheet.
P1: color zadnji→prvi, frame chain z zvokom in hashi, manga povezana s kadri, fail-closed pravila, mirna usta, meja 3 reference.
P2: posodobi teste in zastarele dokumente (03:14), poenoti warnings/errors.

## Dodatek: editing agent / montaža
Pipeline nima pravega editing agenta z navodili za rez. `frame_chain.py` zna izrezati zadnji kader in zlepiti clipa, a stitch izgubi zvok, ni normalizacije fps/resolucije, ni tipa prehoda in ni QC reza. Zato nastane trd rez brez razloga.

Vsak rez mora imeti zapis: from_shot, to_shot, cut_type (hard/match_on_action/dip_to_black/crossfade), duration_frames, reason, end_pose, start_pose, screen_direction, light_side, audio_bridge (J/L cut, zvok čez rez), reference_hash naslednjega kadra. Privzeto: rez na akcijo/reakcijo, zvok čez rez, brez crossfada med različnima kotoma, dip samo kot kratek blink (4+4 sličice) kadar ni match akcije.

QC montaže: trajanje in zvok nespremenjena, ni črnih sličic razen načrtovanega dipa, ni ghostinga, smer pogleda in svetloba se ne obrneta, ura/rekviziti se čez rez ne podvojijo. Test: blok 1, reza pri 3.000 s in 6.958 s, dip 0.167 s ven + 0.167 s noter, audio copy, skupaj 10.000 s.

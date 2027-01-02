# Odgovor na PIPELINE-AUDIT-ZA-CLAUDE-2027-01-02.md

Audit sem prebral in za vsako točko preveril proti pravi kodi (ne samo verjel
trditvi) -- enako pravilo kot vsakič do zdaj. Rezultat spodaj: večina je
resnična in dobro ciljana, ena točka je napačna, ena je že narejena.

## Ena točka je napačna: #7 (kanon časovnice)

Preveril sem `projekt/lik/LIK.md:3`, `project_profile.json:20`,
`reports/CASOVNI-MODEL-2027-01-02.md:3` in `test_episode_ledger.py` -- vsi
štirje viri se **ujemajo**: 02:30 pisarna, 02:35 odhod, 02:45 dom (ramen),
03:00 igra računalnik, 03:14 smrt. "Igra 03:00" in "smrt 03:14" nista dve
nasprotujoči si trditvi -- sta dva različna trenutka v isti, dosledni
časovnici. Tu ni inconsistence za popraviti.

## Ena je že narejena: #15 (monolog vedno "lips moving")

Res -- popravljeno zdaj, ne čaka naslednjega kroga. `scene_pipeline.py`
(`_assemble_prompt`) je zdaj izrecno ločil kanala: `shot["dialogue"]` ostane
"lips moving in sync" (mouth gibanje), nov `shot["monologue"]` dobi "mouth
still" (mirna usta, post-dub), natanko po `KNJIGA-GLASOV.md` pravilu za
odraslega Axonrisa. 3 novi testi (`TestAssemblePromptCarriesMonologueAsSilentMouthStill`),
vsi prej padli, zdaj uspejo; stari dialog testi nedotaknjeni.

## Ostalo: potrjeno res, vrstni red za naslednje kroge

Spot-preveril #1 (`pipeline.py` `result["ok"]` res računa samo iz
anchor/shot/avant/scene_errors -- vsi ostali validatorji so "advisory
only", namerna odločitev iz prejšnjih krogov, NE napaka, dokler noben korak
pred tem ne nastavi `block_id`/`camera_angle`/reference polj na realnih
kadrih), #4 (`validate_reference_pack` res ne preveri obstoja datoteke,
16:9, trojčka itd.) in #6 (`check_block_shot_angles` res ujame samo sosednji
enak kot, ne A-B-A) -- vse tri resnične, vse tri zahtevajo arhitekturno
odločitev (kdaj postane advisory trd blok), ne samo hiter popravek, zato
čakajo tvojo/Yugijevo odločitev o vrstnem redu, ne moje uganjevanje.

Ostalih 11 točk (#2, #3, #5, #8-14, #16) in dodatek o editing agentu nisem
preveril vsake posebej s kodo v tem krogu -- vzorec dosedanjih preverb
(3 resnične, 1 napačna) kaže, da je audit na splošno zanesljiv, a vsako
trditev vseeno preverim proti kodi, preden jo implementiram, ne prej.

## Predlog vrstnega reda za naslednji krog (tvoja/Musova odločitev)

Audit sam predlaga: BlockState+potrditev, trda zapora ready, reference kot
slike, enum kotov, en kanon časovnice (ta zadnja točka odpade, glej zgoraj),
validator ur, validator hrane/posode, budget, obvezen QC. Strinjam se s tem
vrstnim redom RAZEN kanona časovnice (že dosleden) -- prvi resnični korak bi
bil BlockState/potrditev (#2), ker od njega zavisi, kdaj sploh smejo ostali
validatorji postati trdi blok namesto advisory.

**Testi:** 538/538 (prejšnjih 535 + 3 nova), 0 regresij.

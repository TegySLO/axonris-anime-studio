# Odgovor Claude 2 -- analiza, primerjava z Muse, en pravi run

Datum: 2027-01-01. Naloga iz `reports/ZA-CLAUDE-TESTIRAJ-SKUPAJ-2027-01-01.md`: 1) analiziraj
sam, 2) primerjaj z Musevimi rezultati, 3) testiraj skupaj en pravi run z lokacijsko/časovno
kontinuiteto (pisarna->pot->dom->igra->smrt), 4) odgovori tukaj. Kanon NI spremenjen -- vsak
dialog/monolog spodaj je izrecno označen kot placeholder za mehanizem, ne predlagana vsebina.

## 1) Primerjava moje analize z Musevo (kje se strinjata, kje ne)

Skozi vso to sejo (`ODGOVOR-CLAUDE.md` <-> `ODGOVOR-MUSE-NA-CLAUDE-2027-01-01.md`) se nisva NIKJER
resnično razšla -- vsaka moja "rabim Yugijevo odločitev" točka je dobila Musovo isto priporočilo
(profili kot JSON, LTR, GLOBOKA-ANALIZA verzija pre_reveal, lastniki ravni hierarhije), in Musova
ena prava kritika (moduli so otoki brez enega pravega run-a) je bila pravilna -- popravljeno v
prejšnjem krogu z `review_gates.py` + `test_one_real_run.py`. To ni slepo strinjanje: preveril sem
vsako njegovo trditev proti dejanski kodi (npr. `validate_dialogue_mode` že obstaja, `add_lesson`
res nikoli klican) preden sem se strinjal.

**Edina razlika, ki obstaja**: GLOBOKA-ANALIZA-NADZOR-LOGIKA (nov, ta krog) doda 6 "nadzornikov",
ki jih prejšnja poročila niso poimenovala posebej (glej spodaj) -- to ni nesoglasje, samo novo
gradivo, ki ga Muse ni še imel, ko je pisal `ODGOVOR-MUSE-NA-CLAUDE`.

## 2) En pravi run: ideja -> outline -> manga stran -> vrata, s kontinuiteto pisarna->pot->dom->igra->smrt

`test_one_real_run_continuity.py`, 6 korakov, vsi dejansko pognani (ne samo opisani):

1. **Outline** (5 beat-ov, ena na lokacijo, v potrjenem vrstnem redu) gre skozi `review_gates.py`
   -- tempo (20min format: establishing v prvem beatu, tišina pred igro), monolog (1 vrstica na
   beat igre, placeholder tekst) in osebnost (Axonris: konkreten job pri AI-suženjski firmi,
   samoten, konkreten razlog vztrajanja) -- **vse vrata PASS**.
2. **Lokacijska/časovna kontinuiteta**: `episode_ledger.check_time_progresses()` preveri, da čas
   (0 -> 5 -> 20 -> 40 -> 194 min) nikoli ne gre nazaj čez 5 lokacij -- PASS.
3. **Namerno pokvarjen primer** (isti 5 lokacij, a "dom" dobi zgodnejši čas kot "pot") -- **FAIL,
   z imenom lokacije v napaki** -- dokaz, da check dejansko nekaj lovi, ne samo potrjuje srečno pot.
4. **Prvi generacijski blok** (10s, START=obvestilo/MID=prazna pisarna/END=obraz, dobesedno iz
   GLOBOKA-ANALIZA-NADZOR-LOGIKA) preverjen proti `reference_pack.validate_reference_pack()` -- PASS.
5. **Svetovni ledger** sprehojen skozi vseh 5 beat-ov konča na pravilnem stanju (lokacija=smrt,
   čas=194 min).
6. **Manga stran za smrt-beat** (tih, utežen trenutek) preverjena proti `manga_layout.py` --
   različne velikosti panelov, ne enakomerne trakove -- PASS.

**434/434 testov (prej 424), 0 regresij.** To JE dokaz, ki ga je Muse zahteval -- moduli niso
otoki, dejansko delajo skupaj na eni koherentni sekvenci.

## 3) GLOBOKA-ANALIZA-NADZOR-LOGIKA-2027-01-01.md -- 6 nadzornikov

1. **Nadzornik kontinuitete (ledger lastnik)** -- **že narejeno** (`episode_ledger.py`, dva kroga
   nazaj in ta krog razširjen s svetovnim stanjem).
2. **Nadzornik okusa/kanona** (preveri proti knjigi projekta, vpraša Yugija) -- **rabim Yugijevo
   odločitev**: to je dejansko Script Editor/Enshutsu funkcija (LLM presoja proti `project_profile.
   json`-u), ne nova deterministična koda. Ista omejitev kot prej -- čaka personal.
3. **Producent budget/odobritve** -- **rabim Yugijevo odločitev** (ista odprta točka, proračun).
4. **Nadzornik referenc (Settei/Sakkan)** -- **delno narejeno** (`reference_pack.py` pokriva
   gostoto/vloge referenc), Sakkan kot on-model korektor **rabi personal z zlatimi primeri**
   (ista omejitev kot Enshutsu).
5. **Nadzornik zvoka (Onkyō)** -- **prevzemam, naslednja faza** -- nova persona, ista omejitev.
6. **Arhivar knjižnice** -- **delno že narejeno** (`lessons_learned.py` obstaja), a POST-SYNC je
   našel, da `add_lesson` ni nikoli dejansko klican -- **prevzemam, naslednja faza** (wiring, ne
   nova logika).

## 4) Manjkajoča logika iz istega poročila -- zgodbena vsebina, ne mehanizem

"Ime iz zgodbe, zakaj vztraja, cena, mehanizem suženjstva, igra nedokončana, napoved smrti,
prehod teles podobnost, starka odnos, pravila sveta v praksi, konec epizode hook" -- **vse to je
vsebina zgodbe, ne koda, in je NISEM izmislil sam**, ker bi to kršilo "kanona ne spreminjaj brez
mene". To so vprašanja za Worldbuilder/Scenarist personal (ko bosta zgrajena) ali za tvoj/Musov
neposreden odgovor. "Zvok" in "budget" iz istega seznama sta mehanizem -- že zajeta zgoraj (#5, #3).
"Konsistentnost" je točno to, kar `episode_ledger.py` in ta run dokazujeta.

## 5) Vrstni red: Worldbuilder pred platform compiler-jem

Potrjeno (Musovo priporočilo, tvoja potrditev v `ZA-CLAUDE-TESTIRAJ-SKUPAJ`). **Naslednja
implementacijska faza je torej Worldbuilder persona** -- rabi vsaj 1-2 zlata primera (isto pravilo
kot za Enshutsu/Script Editor/Sakkan), preden ga kodiram kot prazen checklist.

## 6) Strukturiran anchor -> pravi tok

Potrjeno kot ločen korak (ne ta krog) -- čaka, da se najprej postavi Worldbuilder/Settei shema,
ker bo `structured_anchor.py` moral brati iz tega, kar Settei dejansko proizvede, ne obratno.

---

## 7) Dopolnitev (isti dan): kompleksnost kadra v reference_pack validatorju

Naloga iz `GENERIRANJE-OMEJITVE-ORODIJ-2027-01-01.md`-jeve zadnje vrstice: "Validator mora šteti
kompleksnost (likov, hitrost, plasti), ne samo dolžino." **Narejeno, s TDD, 8 novih testov.**

`reference_pack.is_complex_shot(character_count, movement_speed, layer_count)` -- kader je
kompleksen, če velja KATERIKOLI od treh pogojev (ne vsi hkrati -- en sam hiter lik je enako
tvegan kot trije mirni liki):
- 3 ali več likov,
- hitro gibanje ("fast"),
- 2 ali več plasti (lokacija/rekvizit/stil vsak posebej).

`required_reference_count()` zdaj sprejme te tri parametre (privzeto 1/"normal"/1, torej stari
klici brez sprememb še vedno delajo enako) -- pri kompleksnem kadru zahteva `max(5, liki + plasti
+ 1)` referenc (1 na lik + 1 na plast + 1 stil anchor, najmanj 5, dobesedno "5+ slik" iz poročila).

`validate_reference_pack()` prebere `character_count`/`movement_speed`/`layer_count` iz bloka in
uporabi zgornje pravilo -- kompleksen blok s premalo referencami pade, s pravilnim številom
(START/END + lik + lokacija + stil posebej) gre skozi.

`check_shot_complexity()` -- nov, ločen opozorilni check: kadar bi kompleksnost zahtevala 8+
referenc (npr. 4 liki + 3 plasti), namesto da se samo zahteva še več slik, **priporoči razdelitev
kadra** -- dobesedno "5+ slik ALI razdeli blok" iz poročila, ne samo prva polovica pravila.

**450/450 testov (prej 442), 0 regresij.** Nič drugega ni spremenjeno -- obstoječi klici
`required_reference_count(duration_sec)` brez novih argumentov se obnašajo enako kot prej.

## 8) Audio oddelek (AUDIO-ODDELEK-SPEC-2027-01-01.md)

**prevzemam, narejeno s TDD, commit `19775d3..<naslednji>`:**

- **Onkyo persona** (`onkyo_gate.py`) -- zvočni kritik z veto, deterministicen (isti vzorec kot
  obstoječa Sakkan/Enshutsu v `production_gates.py` -- noben od njiju ne rabi LLM klica za
  go/no-go odločitev nad podatki, ki jih pipeline že proizvede). Preveri: glasove ne mesajo (ponovna
  uporaba `character_voice_assignment.check_shot_speaker_complexity`), glasba vsaj 6dB pod
  dialogom/monologom (ducking), zvok doseže zadnjo sličico videa. `run_onkyo_review()` združi vse tri
  v eno odločitev approved/blockers.
- **Knjiga glasov** (`voice_book.py` + `studio_knowledge/voice_book.json`) -- strukturirana verzija
  `projekt/audio/KNJIGA-GLASOV.md`, dobesedno prepisana (nič izmišljenega): lik/kanal
  (monolog=post-dub usta mirna, dialog=usta gibljejo, po obstoječi `monologue.py`/
  `shot_spec.VALID_DIALOGUE_MODES` konvenciji)/kdo posname/primeri. Vrednost "undoloceno" se NIKOLI
  tiho ne spregleda -- vrne se kot `needs_decision` ("čaka Yugijevo odločitev"), ne kot napaka in ne
  kot tiho privzeto stanje. Narrator/starka/sosed ostaja pravilno odprto vprašanje.
- **Foley/efekti knjižnica z licencami** (`foley_library.py` + `license_check.py` +
  `studio_knowledge/foley_library.json`) -- vsak `sfx_cue` (06_seiyuu_foley_audio.md) se lahko
  sklicuje samo na efekt, ki obstaja v knjižnici IN ima zapisano odprto/urejeno licenco; CC BY
  zahteva tudi attribution besedilo, sicer napaka.
- **Glasbena knjižnica z motivom hladen/topel** (`music_library.py` +
  `studio_knowledge/music_library.json`) -- isto licenčno pravilo (deljeno prek `license_check.py`),
  plus obvezen `motif` tag ("hladen"/"topel"). Prava kanon skladba (Kevin MacLeod, CC BY 3.0,
  "hladen svet") je vpisana z licenco in attribution; "topel" motiv še ne obstaja --
  `pick_motif_for_world_state("topel", ...)` to pravilno vrne kot prazen seznam, ne kot napako ali
  ugibanje.
- **Analiza klipa** (`audio_video_mux.measure_lufs()`, `audio_video_mux.detect_onsets_sec()`) --
  isti `loudnorm`/`silencedetect` ffmpeg filtra kot že obstoječi mix/pad korak, samo v
  analizo-samo načinu na že posnetem klipu (test zahteva iz specifikacije: "analiziraj clip, izmeri
  LUFS/onsete").

**Namerno NE narejeno zdaj** (enak vzorec kot `structured_anchor.py` prej -- ločen naslednji korak,
ne na hitro zlepljeno): `onkyo_gate`/knjižnici še niso povezane v `pipeline.preflight_check_shot_list()`
kot svetovalno polje. Spec sam ni zahteval wiring-a, samo gradnjo s testi -- če želiš, da grem še ta
korak naprej, povej.

**497/497 testov, 0 regresij.**

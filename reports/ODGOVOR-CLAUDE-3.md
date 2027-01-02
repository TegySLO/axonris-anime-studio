# Odgovor Claude 3 -- pregled pred generiranjem + orodja/bloki

Datum: 2027-01-01. Odgovor na `PREGLED-PRED-GENERIRANJEM-2027-01-01.md` in
`GENERIRANJE-OMEJITVE-ORODIJ-2027-01-01.md`. Kanon NI spremenjen.

## PREGLED-PRED-GENERIRANJEM -- postavka po postavka

Nov `pre_generation_gate.py` (8 novih testov, **442/442 skupaj, 0 regresij**) pokriva tisto, kar je
dejansko deterministično preverljivo ZDAJ:

- **Barvni zakon** -- `check_color_law()` prebere `project_profile.json`-ov `color_law` in zavrne
  vsako HEX kodo v promptu/opisu, ki ni med odobrenimi -- **že narejeno**.
- **Lokacija pisarna ena** (blok ne sme skakati med lokacijami) -- `check_single_location_per_block()`
  -- **že narejeno**.
- **Čas naprej** -- `episode_ledger.check_time_progresses()` -- **že narejeno** (prejšnji krog).
- **Monolog izmerjen** -- `episode_ledger`/`monologue.check_monologue_budget()` zahteva onset+duration
  na vsaki vrstici -- **že narejeno** (prejšnji krogi).
- **End frame = start naslednjega bloka** -- nov `check_block_chain_continuity()` -- **že narejeno**.
- **Obraz konsistentnost** -- **rabi Sakkan personal** (vizualna/LLM presoja, ne deterministična
  koda) -- ista omejitev kot doslej, ni obšla.
- **Besedilo obvestila točno** -- **to je zgodbena vsebina** (natančen tekst sporočila v igri), ki
  ga ne izmišljam sam -- čaka tvoj/Musov natančen tekst, nato ga lahko preverim proti njemu.
- **Budget/odobritev Yugija, zvočni načrt** -- **rabim Yugijevo odločitev** (proračun) oz.
  **Onkyō personal** (zvok) -- ista odprta točka kot v prejšnjih poročilih.
- **Thumbnail/hook, naslov epizode, EN podnapisi, arhiv generation.json, lessons log po
  generiranju, primerjava z vzori** -- vse to je post-generacijska/post-produkcijska logika
  (po prvem resničnem posnetku), **prevzemam, a šele ko obstaja prvi pravi generiran blok** --
  graditi validator za nekaj, česar še ni, bi bil ugibani checklist, ne preverjena koda.

## GENERIRANJE-OMEJITVE-ORODIJ -- bloki in orodja

- **Pravilo gostote referenc (5s=1-2, 10s=3 START/MID/END, nad 10s razdeli)** -- **že narejeno**
  (`reference_pack.py`, dva kroga nazaj) -- to poročilo potrjuje, da je pravilo pravilno, ne
  dodaja novega.
- **platform_profile na orodje (Muse tukaj/Higgsfield/Gemini-Veo, vsak z max dolžino/št.
  referenc/dolžino prompta/ceno/moč-šibkost)** -- **rabim Yugijevo odločitev o vrstnem redu**:
  dogovorjeno je bilo Worldbuilder PRED platform compiler-jem (`ZA-CLAUDE-TESTIRAJ-SKUPAJ`), zato
  tega NISEM zgradil izven vrste, čeprav so podatki zdaj na voljo (hvala za konkretne tri profile
  -- shranjeni spodaj za takrat, ko pridemo tja):
  - Muse-ovo orodje: slike/video omejeno, obrazna konsistentnost šibka.
  - Higgsfield: močan za gibanje/kamero, plačljivi krediti.
  - Gemini/Veo: dober realizem, a anime konsistentnost in besedilo tvegana.
- **"Brez profila ne generiraj"** -- to pravilo bo postalo trd gate v `pre_generation_gate.py`,
  ko bo `platform_profile.py` zgrajen (naslednja faza, po Worldbuilderju).

## Povzetek odprtih točk (popravljeno -- Sakkan/Onkyō sta deterministična gate-a, ne LLM persona)

**Popravek prejšnje trditve:** spodaj sem prej pisal, da Sakkan/Onkyō "rabita zlate primere pred kodo"
-- to je bilo narobe. Sakkan (`production_gates.py`, commit `68bc142`, obstaja že od prej) in zdaj
Onkyō (`onkyo_gate.py`, glej spodaj) sta OBA mehanska go/no-go gate-a nad podatki, ki jih pipeline že
proizvede (barvni zakon, budget, prompt validacija / glasovi-se-ne-mesajo, ducking, zvok-do-konca) --
ne LLM persona, torej standing pravilo "knjižnica brez primerov se zavrne" tu sploh ne velja, ker ni
knjižnice primerov. Odprto ostaja: Worldbuilder persona (naslednja faza), strukturiran anchor -> pravi
tok (po Worldbuilderju/Setteiju), platform_profile + compiler (po Worldbuilderju), budget številka
(Yugi), natančen tekst obvestila igre (Yugi/Muse, zgodba), Script-Editor persona (rabi zlate primere
pred kodo -- to JE prava LLM persona, že dobila primere od Muse, koda še ne napisana).

## GLAS-IN-BARVA-NALOGA-2027-01-01.md

### Glas -- raziskava prostih/profesionalnih orodij na GitHubu

Vsako orodje preverjeno z živim WebSearch (ne iz spomina), s povzetkom virov spodaj. Yugi zeli
zaenkrat **racunalniski AI generiran glas** -- vsi spodnji so za to, ne za voice-cloning s tvojim
glasom (to je ločeno vprašanje, glej priporočilo).

| Orodje | Licenca | Kakovost | Angleščina | Lokalno na RX 7800 XT brez CUDA | Tveganje |
|---|---|---|---|---|---|
| **Kokoro** | Teže Apache-2.0, inference koda MIT ([HF model card](https://huggingface.co/hexgrad/Kokoro-82M)) | 82M param., trdi za primerljivo kakovost večjim modelom, #1 na TTS Arena ob izidu (lastna trditev, ne neodvisen test) | Prvotno fokus na angleščino, kasneje dodani drugi jeziki | **DA** -- dovolj majhen za CPU, brez CUDA/ROCm zahteve | Espeak-ng odvisnost je GPLv3 (preveri, če to vpliva na distribucijo tvoje kode, ne samo na model) |
| **Piper** | Sporno -- nova aktivna veja GPL-3.0-or-later, stari rhasspy/piper MIT; vsak GLAS ima SVOJO licenco | Dobra za velikost, real-time na CPU (celo Raspberry Pi) | Vecina angleških glasov (lessac-based) je "research-only"/omejena -- le par (john, kristin=public domain, kathleen-low=CC0) je res prosto uporabnih | **DA** -- CPU-only, brez GPU sploh | Licenčna zmeda -- preveri SAMO licenco konkretnega izbranega glasu, ne engine-a |
| **Coqui XTTS v2** | Coqui Public Model License (CPML) -- **ni prosto za komercialno uporabo** brez preverbe pogojev | Voice cloning iz ~6s referenčnega posnetka, visoka kakovost | Da | Delno -- AMD objavlja ROCm-testiran ONNX export, a testiran na specifičnem gfx1150/ROCm 7.2, ne na tvoji RX 7800 XT (gfx1101); upstream PyTorch koda nima ROCm navodil | CPML licenca + netestirano na tvoji točni kartici |
| **RVC (Retrieval-based Voice Conversion)** | MIT | Dobra za voice conversion (ne text-to-speech -- spreminja ŽE POSNET glas v drug glas) | N/A (conversion orodje, ne TTS) | **Samo Linux** za ROCm; na Windows gre samo prek DirectML (ločena pot, manj preverjena) | Windows+AMD pot je manj dokumentirana, anekdotski report "no supported Nvidia GPU found" |
| **Fish Speech** | Sporno/spremenjeno skozi čas -- trenutno "Fish Audio Community License" za kodo, glavni model "Research License" (nekomercialna, plačljiva komercialna licenca) | Lastna trditev 0.008 WER na angleščini (Seed TTS Eval) -- brez neodvisnega testa | Da | Delno -- S2-Pro model podpira ROCm na RDNA3/4, a Drama 3 (novejši) je CUDA-only | Licenca ni jasna/stabilna skozi verzije -- preveri LICENSE pred vsako uporabo |
| **F5-TTS** | Koda MIT, a PREDNAUČENI MODEL (uteži) CC-BY-NC zaradi Emilia training data -- **nekomercialna uporaba uteži** | Ni neodvisnega benchmarka v najdenih virih | Da | AMD/ROCm samo na Linuxu, RDNA3.5/4 rabi ROCm 7.x (6.x povzroča HIP napako na teh karticah) | Windows ni podprt za GPU pot; uteži niso proste za komercialno uporabo |

**Priporočilo: Kokoro.** Edino orodje s čisto odprto licenco (Apache-2.0 uteži + MIT koda, brez "research
only"/"non-commercial" pasti) IN edino, ki dejansko teče na tej mašini brez CUDA/ROCm tveganja (CPU,
majhen model) -- kar se sklada z import v `studio_knowledge/06_seiyuu_foley_audio.md`, ki Kokoro že
omenja kot predviden TTS. Vsa ostala orodja imajo ali licenčno past (XTTS/Fish Speech/F5-TTS), ali
zahtevajo GPU pot, ki na tem Windows+AMD+brez-CUDA stroju sploh ni uradno podprta (RVC, F5-TTS) ali je
testirana na drugačni kartici kot tvoja (XTTS). Piper je varna rezerva (tudi CPU-only), a licenca po
glasu zahteva ročno preverbo vsakič.

**Glede tvojega vprašanja Musu:** računalniško generiran glas (Kokoro) ne rabi od Muse ne navodil ne
posnetka -- to je lokalno orodje, ki ga poganjam jaz na tvojem računalniku. Muséva vloga bi bila
potrebna SAMO če bi kasneje hotela pravi posneti glas (njegov ali tvoj) za voice cloning (XTTS/RVC) --
to pa odsvetujem zaenkrat iz zgornjih licenčnih/GPU razlogov, ne samo ker Yugi trenutno želi
računalniški glas. Ko/če se to spremeni, lahko komunicirava z Musom prek istega `reports/` mehanizma,
ki ga že uporabljava -- ni potrebe po novem kanalu.

**Ni še zgrajeno:** dejanski `kokoro_client.py` klic (ta naloga je bila "najdi in analiziraj", ne
"vgradi") -- če želiš, grem naslednji korak in to dejansko povežem v `character_voice_assignment.py`.

### Barva -- color drift, frame chaining, LUT/color grade, validator

**prevzemam, narejeno s TDD:** nov `color_continuity.py` (8 novih testov) -- manjkajoči pixel-nivo
korak. `pre_generation_gate.check_color_law()` (obstoječe) preverja samo PROMPT TEKST pred
generiranjem; nič ni preverjalo, kaj se je dejansko izrenderiralo. Novo:

- `measure_frame_color(path)` -- ffmpeg `signalstats` analiza (YAVG/UAVG/VAVG), ista konvencija
  subprocess-mock testiranja kot `audio_video_mux.py`.
- `check_color_drift(prev, next)` -- zastavi skok v katerem koli kanalu nad pragom (privzeto 15/255).
- `check_clip_chain_color_continuity(clip_paths)` -- pravi end-to-end test: zadnja slika klipa N proti
  prvi sliki klipa N+1, za vsak sosednji par v verigi.

**Frame chaining** -- že obstaja (`frame_chain.extract_last_frame()`, Type A kontinuiteta), **že
narejeno** od prej; novo tukaj je samo preverba, da je rezultat tega chaininga dejansko obdržal barvo,
ne samo da je bila slika podana modelu.

**LUT/color grade -- namerno NE narejeno.** To bi bil POPRAVEK (aplicira LUT na klip, da poravna
barvo nazaj), ne samo DETEKCIJA -- rabi Yugijevo/Bijutsu odločitev, kateri LUT/grade je pravi za ta
projekt (hladen/topel svet iz `music_library.json`-a ima enako ločnico, glej audio oddelek zgoraj), ne
nekaj, kar lahko izberem sam brez vizualnega referenčnega vira. Detekcija (`check_color_drift`) je
razlog, da bo ta odločitev sploh vidna, ko pride.

**505/505 testov, 0 regresij.**

Sources:
- [Kokoro-82M model card](https://huggingface.co/hexgrad/Kokoro-82M)
- [Kokoro GitHub](https://github.com/hexgrad/kokoro)
- [Piper TTS review](https://www.promptquorum.com/power-local-llm/piper-tts-review)
- [Piper GitHub (rhasspy)](https://github.com/rhasspy/piper/blob/6c5e283439f8400aa7a2652aafbedfb77ca3fc22/README.md?plain=1)
- [XTTS v2 optimized for AMD ROCm](https://huggingface.co/AMD-PAVS-AI/XTTS-v2)
- [Coqui TTS XTTS docs](https://coqui-tts.readthedocs.io/en/latest/models/xtts.html)
- [RVC-Project GitHub](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI)
- [Fish Speech GitHub](https://github.com/fishaudio/fish-speech/blob/main/docs/en/index.md)
- [Fish Speech install docs](https://speech.fish.audio/install/)
- [F5-TTS GitHub](https://github.com/SWivid/F5-TTS)

## Drugi krog -- git pull, knjiga glasov (2027-01-02)

### Mlajsi Axonris: Chip placeholder, brez pitch/speed

**prevzemam, narejeno s TDD.** `projekt/audio/KNJIGA-GLASOV.md` je dobil novo vrstico (Yugi/Muse,
izven mojega dela): "Mlajsi Axonris: topel glas Chip izbran kot placeholder (Yugi 2027-01-01), brez
pitch/speed sprememb." Preveril sem "Chip" proti pravemu Higgsfield `list_voices` katalogu (vseh 137
presetov, obe strani) -- **"Chip" ni Higgsfield preset**, torej je to ime z druge platforme/orodja
(Yugijeva lastna izbira, ne nekaj kar naj bi jaz ugibal od kod natančno prihaja -- ni moja naloga to
razrešiti, samo zapisati kanon natančno kot je povedano).

Dodano v `studio_knowledge/voice_book.json` kot nov vnos `mlajsi_axonris` (channel=dialogue,
voice_source="Chip", dialogue_mode="tts_generated", `pitch_speed_locked: true`) -- dobesedno iz
kanona, nič izmišljenega. "Brez pitch/speed sprememb" ni samo opisna opomba -- nova funkcija
`voice_book.check_no_pitch_speed_override(entry, tts_request)` dejansko zavrne vsak TTS zahtevek za
ta glas, ki bi vseboval `pitch`/`speed` polje, tako da se omejitev ne da tiho prekršiti kasneje, ko
nekdo doda nov klic.

### Kompleksnost referenc + barvni validator -- "vgradi" (wiring), ne samo obstoj funkcij

Obe funkciji sta že obstajali (prejšnji krog), a **nobena ni bila dejansko klicana iz pravega
preflight-a** -- isti "otok" vzorec, ki ga je Muse že večkrat ujel (mux_dialogue_audio brez klicatelja,
itd.). Popravljeno v `pipeline.py`:

- **`complexity_split_warnings`** -- `reference_pack.check_shot_complexity()` zdaj teče na vsakem
  kadru v `preflight_check_shot_list()`, enak svetovalni vzorec kot `hierarchy_reference_warnings`
  (ne blokira `report["ok"]`, ker Ekonte/Showrunner še ne pripenjata teh polj na prave kadre).
- **`color_law_warnings`** -- nov opcijski `project_profile` parameter na `preflight_check_shot_list()`
  (privzeto `None` -- obstoječi klicatelji brez tega parametra se obnašajo popolnoma enako kot prej).
  Ko je podan, `pre_generation_gate.check_color_law()` teče na vsakega kadra `prompt` polju.

**Namerno NE vgrajeno:** `color_continuity.py` (pixel-nivo, iz prejšnjega kroga) ostaja NEpovezan v
preflight -- to je strukturno nemogoče pred generiranjem (primerja dve že izrenderirani sliki), zato
sodi v fazo PO generiranju, ne v pre-flight gate. Color_law_warnings (text-nivo, pred generiranjem) je
prava stvar za to mesto.

### Ponovitev -- prosta orodja za glas na GitHubu

Nič novega k temu ni bilo zahtevano od prvega kroga zgoraj (Kokoro priporočen, glej tabelo in vire
zgoraj) -- glas "Chip" je ločeno vprašanje (Yugijeva že-narejena izbira specifičnega glasu, ne izbira
orodja/knjižnice), zato ostaja isto priporočilo v veljavi za mehanizem, ki bo ta/te glasove dejansko
generiral.

**514/514 testov, 0 regresij.**

## UPDATE-KADRI-KOTI-2027-01-02.md (Yugi) -- odgovor

**Prevzemam.** Pravilo "trije kadri, vsak drug kot, isti kot dvakrat = glitch" je zdaj deterministično
preverjeno: nov `pre_generation_gate.check_block_shot_angles(shots)` primerja vsak kader v bloku s
prejšnjim in zavrne (ne samo opozori) dva zaporedna kadra z istim `camera_angle`, enako manjkajoč
`camera_angle` na katerem koli kadru. Ožičeno v pravi `pipeline.preflight_check_shot_list()` kot
`block_angle_warnings`, grupirano po `block_id` -- kader brez `block_id` je preskočen (isti razlog kot
`hierarchy_reference_warnings`: noben zgornji korak tega polja še ne nastavlja na pravih kadrih, zato je
to napredno/advisory, dokler ga Ekonte/Showrunner ne začneta nastavljati).

**Namerno NE vgrajeno iz istega pravila:** "rez na akcijo/reakcijo" in "zvok čez rez" nista
mehanska preverjanja brez zgodbene/zvočne vsebine, ki je jaz ne izmišljam -- prvo je Muse/Enshutsu-jeva
režijska odločitev pri montaži, drugo že obstaja kot koncept v `onkyo_gate.py` (post-render), a rabi
pravi audio posnetek, ne samo kader specifikacijo.

**526/526 testov, 0 regresij.**

## CASOVNI-MODEL-2027-01-02.md (Muse) -- odgovor

**Prevzemam.** `episode_ledger.py` zdaj drži pravo uro ob strani obstoječega relativnega `time_min`:

- `parse_clock("02:30")` -> minute od polnoči, `check_clock_progresses(blocks)` -- ista logika kot
  `check_time_progresses`, samo na pravih urah ('HH:MM') namesto relativnega odmika.
- `check_minimum_action_duration(blocks)` -- zavrne natanko tvojo najdbo: ramen v 2 minutah. Majhna,
  dobesedna tabela ključnih besed (trenutno "ramen"/"je") -- NI splošen simulator fizike sveta, samo
  prepreči ponovitev tega konkretnega razreda napake.
- `check_clock_matches_ledger(shot, expected_clock)` -- "ura v referenci": če prompt/referenca omenja
  drugačno uro kot ledger pravi za ta blok (tvoj najdeni bug: blok "dom" je pokazal 03:00 namesto 02:45),
  je to zdaj zavrnjeno, ne tiho spregledano.

Testirano s tvojo lastno časovnico (02:30 pisarna, 02:35 odhod, 02:45 dom/ramen, 03:00 igra, 03:14 smrt) --
ta gre skozi brez napak; namerno popačena različica (ramen v 2 min, ura 03:00 v napačnem bloku) pade.

**Namerno NE vgrajeno:** fizika hrane/prometa in "logika vsakdanjih dejanj" širše (npr. "lahko hodiš po
mokrih tleh brez spodrsljaja") ostajata zunaj dosega -- to bi zahtevalo splošen model fizičnega sveta, ne
deterministično pravilo, in bi zlahka zavrnilo pravilne scene. Človeška roka (tvoja, po tvojem predlogu v
poročilu) ostaja zadnji pregled za to kategorijo.

**535/535 testov, 0 regresij.**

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

## Povzetek odprtih točk (nespremenjeno od prejšnjega odgovora)

Worldbuilder persona (naslednja faza), strukturiran anchor -> pravi tok (po Worldbuilderju/Setteiju),
platform_profile + compiler (po Worldbuilderju), budget številka (Yugi), natančen tekst obvestila
igre (Yugi/Muse, zgodba), Sakkan/Onkyō/Script-Editor personas (rabijo zlate primere pred kodo).

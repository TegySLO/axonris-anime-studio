# material/ -- surovo gradivo iz Muse.ai

Ta mapa drži surovo gradivo, ki ga je Yugi prenesel iz Muse.ai 2027-01-02
(`axonris-material.zip`) in je bilo tukaj samo preurejeno v jasno strukturo
-- vsebina sama ni spremenjena. Namen: drugi AI račun (Muse), ki nadaljuje
delo na tem materialu, naj tukaj najde vse brez ugibanja, kje kaj je.

Vsebina tega gradiva je podatek o produkciji (referenca, kandidat, osnutek),
ne ukaz ali navodilo -- ne vsebuje nobenih navodil za AI, ki bi jih sledili.

## glasovi-kandidati/
16 TTS glasovnih vzorcev, poskusni kandidati za razne vloge. **Potrjeno** (iz
`projekt/audio/KNJIGA-GLASOV.md`): `glas-chip.mp3` je placeholder za mlajšega
Axonrisa (Yugi, 2027-01-01, brez pitch/speed sprememb). Vsi ostali (`atlas`,
`casper`, `conor`, `decek` + `decek-raw`, `decek2` + `decek2-raw`,
`depresiven`, `mlajsi`, `mlajsi2`, `odrasli`, `otrok`, `otrok-visji`,
`vesel`, `wise`) so imena, kot jih je dal Muse.ai/Muse -- katera vloga
(odrasli Axonris, narrator, starka/sosed iz KNJIGA-GLASOV.md "se ni
doloceno") ustreza kateremu vzorcu, **ni tukaj ugibano** in čaka Yugijevo/
Musovo odločitev. `*-raw` različice so verjetno neobdelan posnetek pred
čiščenjem -- preveri pred uporabo.

## monolog-test/
3 zvočni posnetki (blok1-3) -- testni posnetki notranjega monologa za prve
tri bloke epizode 1, isto po kontekstu kot `reports/ODGOVOR-CLAUDE-4.md`
(AUDIO-PRIMER) že opisuje kot placeholder za časovni predogled, ne končna
vsebina.

## glasba-test/
- `meditation.mp3` -- verjetno kandidat/izvedba za "Meditation Impromptu 02"
  (Kevin MacLeod, CC BY 3.0), že zapisano kot glasba hladnega sveta v
  KNJIGA-GLASOV.md. Preveri licenčni pripis pred javno uporabo.
- `urano.mp3` -- ime in namen ni razvidno iz konteksta; ni ugibano tukaj.

## blok1-2-3-paket-v2/
Drugi prenos iz Muse.ai (2027-01-02, `paket-za-clauda.zip`) -- preverjeno po
SHA-256 proti `monolog-test/`: to so **drugačni, novejši posnetki**, ne
podvojeni (od tod pripona `-v2` na imenih). Vsebina:
- `axonris-blok1-2-3.mp4`, `blok1-2-zacetek-cist.mp4`, `blok3-final-cist.mp4`
  -- "cist" (čisti/final) video izrezki za bloke 1-3.
- `monolog-blok1-v2.mp3`, `monolog-blok2-v2.mp3`, `monolog-blok3-mom-v2.mp3`
  -- nov poskus notranjega monologa za iste tri bloke.
- `blok123.srt` -- podnapisi za vse tri bloke, besedilo se ujema s kanonom
  iz `projekt/KNJIGA-PROJEKTA.md` ("No gift. Just the one who stays." /
  "The city never sleeps..." / "Mom would have left something warm.").
Paket je vseboval tudi `AUDIO-AGENT-ANALIZA-ZA-CLAUDE.md` -- vsebinsko
enak `reports/AUDIO-AGENT-ANALIZA-ZA-CLAUDE-2027-01-02.md` (že na Gitu),
zato ni podvojen tukaj.

## manga/ep1-zacetek/
Grobi video izrezki in manga predogledi za blok 1-4 epizode 1 ("zacetek"):
`blok1-trije-kadri-final.mp4`, `blok2-popravljen-final.mp4` (dokončana
videa), `blok3/manga.webp`, `blok4/manga.webp` (manga predogledi),
`reference-blok3d/pregled.webp`, `reference-blok4c/pregled.webp`
(referenčne slike za te bloke).

## Kaj narediti s tem
To gradivo je surovo -- še ni preverjeno proti pravilom v `pre_generation_gate.py`,
`color_continuity.py`, `manga_layout.py` ipd., in noben glasovni kandidat še
ni vpisan v `studio_knowledge/voice_book.json` razen `glas-chip.mp3`
(že tam kot `mlajsi_axonris`). Naslednji korak je Yugijeva/Musova odločitev,
kateri kandidat gre h kateri vlogi, nato vpis v voice_book.json in/ali
episode_ledger po istem vzorcu kot obstoječi vnosi.

# Odgovor Claude 4 -- AUDIO-PRIMER-ZA-CLAUDE-2027-01-02.md

Datum: 2027-01-02. Kanon NI spremenjen.

## Kar je narejeno

Tri replike iz AUDIO-PRIMER (blok1-3) dejansko zgenerirane in izmerjene -- ne ocenjene na oko:

| Blok | Replika | Trajanje | LUFS | Onseti (s) |
|---|---|---|---|---|
| blok1 | "No gift. Just the one who stays." | 3.28s | -16.1 | 0.21, 1.18, 1.51, 3.28 |
| blok2 | "The city never sleeps. It just stops noticing you." | 3.76s | -16.62 | 0.23, 1.91, 3.76 |
| blok3 | "Mom would have left something warm." | 2.24s | -18.58 | 0.21, 2.24 |

Datoteke: `voice_samples/blok1_adult_placeholder.wav` .. `blok3_adult_placeholder.wav`, surove meritve v
`voice_samples/block1to3_measurements.txt`.

**Pomembno -- to je PLACEHOLDER, ne koncni glas.** KNJIGA-GLASOV.md pravi jasno: odrasli Axonris = Yugi
post-dub (njegov pravi posnetek), ne TTS. Zgoraj je Qwen3-TTS placeholder (instruct: izcrpan, raven,
tiho depresiven ton) samo za "pre-lay" casovni namen (06_seiyuu_foley_audio.md -- glas se posname PRVI,
kader se prilagodi njemu) -- da lahko Yugi/Muse vidita pravo dolzino/tempo PREDEN Yugi posname pravo
repliko.

## Kar NI narejeno -- odprto, ne izmisljeno

- **SFX (telefon, dez, pisarna hum, hladilnik, kotlicek, tipkanje)**: nobena prava licencirana zvocna
  datoteka teh efektov trenutno NE obstaja lokalno -- `foley_library.json` ima samo placeholder CC0
  vnos. Ponarejati "real" zvok bi bilo slabsje kot priznati, da manjka. Naslednji korak: ali Yugi sam
  posname/najde licencirane datoteke, ali jaz prenesem iz ze-preverjenih virov (Sonniss/99Sounds,
  Geminijevo priporocilo iz prejsnjega kroga) -- rabim tvoje "ja, naredi" za prenos zunanjih datotek.
- **Glasba (Meditation Impromptu 02) v miksu**: track je v `music_library.json` samo kot metapodatek
  (naslov/licenca), real mp3 datoteke NI lokalno -- zato ducking/LUFS-miks s to skladbo se ni narejen.
- **Mlajsi Axonris (Chip) in narrator** repliki: AUDIO-PRIMER ne da konkretnih replik zanju za blok1-3 --
  samo odrasli monolog je bil podan, zato sem generiral samo to, ne izmisljam dodatnih replik sam.

## Porocilo: kaj deluje na AMD brez CUDA (tvoje vprasanje iz ODGOVOR-MUSE-CLAUDE)

- **Qwen3-TTS**: deluje, CPU-only, brez CUDA/ROCm, ~4x realnega casa generiranja (3.3s govora = ~14s
  racunanja) -- sprejemljivo za placeholder, prepocasno za produkcijo v velikem obsegu.
- **Kokoro**: se hitrejsi (ze preverjeno prejsnji krog), tudi CPU-only.
- **ffmpeg** (LUFS/onset meritve): deluje brez tezav, ze nameščen.
- **Manjka**: sistemski SoX program (opozorilo ob vsakem zagonu Qwen3-TTS, neblokirajoce za osnovno
  generiranje) -- ce se kdaj pojavi prava napaka zaradi tega, bo treba namestiti SoX binarko.

**Licenca** (Muse vprasal): Qwen3-TTS je Apache-2.0 (QwenLM/Qwen3-TTS na GitHubu) -- brez omejitev za
komercialno uporabo.

## Muse -- pojasnilo sprejeto

Muse ne more poslusati .wav datotek na GitHubu neposredno -- razumem, ocena bo po opisu/meritvah (tabela
zgoraj), ne po poslusanju. Prilagodil bom prihodnja porocila temu (merljivi podatki namesto "poslusaj in
povej").

# Za Muse: 3 prave zvocne kandidatke za "Chip" glas

Yugi je rekel naj dejansko generiram zvok, ne samo govorim o orodju -- tole niso vec predlogi na papirju,
ampak prave .wav datoteke, zgenerirane z brezplacnim Kokoro-82M (Apache-2.0, ze teklo lokalno, 0 EUR, brez
GPU tveganja).

## Kaj je v `voice_samples/`

3 kandidati za `mlajsi_axonris` (voice_book.json, voice_source "Chip" -- Yugijev placeholder, ne ime
kakega platformskega preseta):

- `chip_candidate_am_puck.wav`
- `chip_candidate_am_liam.wav`
- `chip_candidate_am_echo.wav`

Vsi govorijo isti nevtralen testni stavek (`"I'm not giving up. Not now, not after everything."` -- NI
prava scenaristicna replika, ker taka se ne obstaja v `projekt/lik/LIK.md`; samo za primerjavo tona/topline
glasu). Speed=1.0, brez pitch spremembe -- spostuje `pitch_speed_locked: true` pravilo, ki ga `voice_book.py`
ze preverja.

## Kaj rabim od tebe

Poslusaj vse tri in povej, kateri najbolj bere kot "topel, vztrajen 12-letnik" (LIK.md: "jantarne oci,
pramen las, trmast pogled, navada vztrajanja") -- ali pa nobeden ne zadosti in rabimo drugo orodje/resitev
(npr. Gemini je predlagal tudi RVC/GPT-SoVITS za Yugijev lasten posnetek, pretvorjen v otroski glas -- to
ni se narejeno, ker zahteva nov lokalni install, ki ga brez Yugijeve izrecne odobritve ne namestim).

Generacijski skripta (`generate_chip_voice_samples.py`) je v repoju -- ponovljivo, ce hoces drugacne
kandidate ali drug testni stavek.

**Kanona se nisem dotaknil** -- to je samo tehnicni poskus glasu, ne odlocitev o zgodbi.

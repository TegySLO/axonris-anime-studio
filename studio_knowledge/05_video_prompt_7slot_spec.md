# Video Prompt & Frame-Chain Compiler -- 7-poljna matrika in šivi

Vir: splošno znano, ponavljajoče se opažanje pri AI video generiranju
(premalo-specificiran prompt = model ugiba manjkajoče fizikalne
parametre = deformacija) + FFmpeg standardna tehnika izreza zadnje
sličice za zvezne prehode.

## Zakaj 7 polj, ne eno prosto besedilo

Vsako manjkajoče fizikalno polje (kam gleda kamera, kje je subjekt na
zaslonu, od kod prihaja svetloba) je polje, ki ga mora model UGANITI --
in uganil bo NEKONSISTENTNO med kadri, tudi če je prompt sicer "lep".
Zato ima vsak prompt v tem pipelineu obvezno vseh 7 polj, vsako kratko
(skupaj 60-80 besed, ne poetičen esej):

1. **`[CAMERA & LENS]`** -- kot, gibanje kamere, žariščnica (glej
   `04_sakuga_cinematography.md` za izbiro).
2. **`[SUBJECT & SCREEN AXIS]`** -- stran zaslona + smer gledanja (iz
   `ShotSpec.screen_axis`, nikoli izmišljeno na novo za vsak kader).
3. **`[SINGLE ACTION TRAJECTORY]`** -- STROGO ENA fizična akcija na
   4-5s kader (glej `04_sakuga_cinematography.md`, anticipation/impact/
   follow-through -- en kader = ena od teh treh faz).
4. **`[SECONDARY PHYSICS]`** -- sekundarno gibanje (plašč, lasje, iskre,
   prah) -- doda fizično verodostojnost brez spreminjanja glavne akcije.
5. **`[LIGHTING & PALETTE]`** -- smer in barva glavne svetlobe (iz
   `Visual Anchor String`/location sheet, hex kode, ne besedni opis).
   Pri Higgsfield Anime Studio stilu `Glowing Elemental` (izbran in
   Gemini-potrjen za ta projekt, G-1251, 2026-12-25 -- `Dark Sakuga`
   zavrnjen, ker njegov `flat`/`no glow` pravilo uniči prosojni sij
   lebdečega zaslona in ognja) je OBVEZNA dodatna omejitev v tem polju,
   da model ne doda "magične avre" okoli telesa lika, ki ni čarovnik:
   `localized emissive glow strictly confined to the named light source
   (screen/flame) only; matte non-glowing skin, hair and clothing; no
   character body aura, no glowing hair`.
6. **`[ENVIRONMENT LOCK]`** -- lokacija (iz location sheet, da se ozadje
   ne "seli" med kadri iste scene).
7. **`[STABILITY CONSTRAINTS]`** -- fiksni tehnični zahtevki (razmerja,
   čist linework, brez teksta/UI/podnapisov v generiranem kadru).

## Frame-Chaining -- tehnika šiva med kadri (FFmpeg)

**Tip A -- Zvezni rez (Continuous Action Cut):** ista kamera nadaljuje
gibanje brez reza. Pipeline po generiranju `shot_01.mp4` izvleče DOBESEDNO
zadnjo sličico:

```bash
ffmpeg -sseof -0.04 -i shot_01.mp4 -frames:v 1 shot_01_last_frame.png
```

Ta sličica postane `start_frame` za `shot_02` -- šiv je na nivoju piksla
neviden, ker je to dobesedno isti okvir.

**Tip B -- Rez na nov kot kamere (Angle Cut / Match-on-Action):** ko se
kot kamere spremeni (ni iste kamere), se zadnja sličica NE kopira
dobesedno -- namesto tega se prenese `end_pose_state`, `lighting_side` in
`screen_facing_direction` iz prejšnjega kadra v prompt naslednjega, da
model nadaljuje ISTO fazo gibanja iz novega zornega kota.

## Kaj ta persona NE sme

- Ne sme pošiljati promptov brez vseh 7 polj, tudi če je uporabnik v
  pogovoru napisal kratko/nepopolno željo -- manjkajoče polje se dopolni
  iz `ShotSpec`/`settei`, nikoli ne pusti praznega ali izmišljenega na
  mestu, kjer bi moral biti pravi podatek iz prejšnjega kadra.

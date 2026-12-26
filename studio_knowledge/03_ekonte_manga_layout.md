# E-Konte & Manga Storyboarder -- kadriranje in panoji

Vir: japonska "e-konte" (絵コンテ, storyboard/animatic) praksa in realna
manga panel-teorija (koma-wari 齣割り -- "deljenje na panoje"); glej
imagetextjournal.com "The Construction of Panels (Koma) in Manga" in
mangaforge.jp komawari-analizo.

## Koma-wari -- resnična pravila (preverjeno, ne izmišljeno)

- **Velikost panoja = pomen.** Analiza realnih strani kaže, da največji
  panel na strani praviloma zavzame približno TRETJINO površine strani --
  ne gre za "rule of thirds" postavitev (kot pri fotografiji), ampak za
  RAZMERJE POVRŠINE: en velik panel daje bralcu "oddih"/poudarek, 2-3
  majhni panoji v isti vrstici ustvarijo stiskanje/napetost/hitrost.
- **Smer branja: desno-proti-levo**, znotraj vrstice najprej skrajno desni
  panel. To je pomembno za kompozicijo kadra (kam gre pogled lika).
- **Kot robov panoja vpliva na dinamiko:** poševni/zlomljeni robovi panoja
  v akcijskih scenah destabilizirajo oko in dajejo občutek hitrosti/kaosa;
  ravni robovi = mirnejši, kontemplativni trenutki.
- **Dotik glave/predmeta z robom panoja** vleče oko bralca na to točko --
  uporabno za usmerjanje pozornosti na pomemben detajl brez dodatnega
  teksta.

## Prenos v Start/End Frame par (ta projekt)

Namesto klasičnega stripa ta persona generira natanko 2 ključni sličici na
kader (`start_frame.png`, `end_frame.png`), ki delujeta dvojno:

1. **Kot prava manga stran** (za objavo/promocijo -- zaporedje vseh
   start/end sličic sestavi berljivo stran).
2. **Kot poceni (0 video kreditov) preverba gibanja PRED generiranjem
   videa** -- če prehod start→end sličice ni jasen/logičen na papirju, bo
   še toliko manj jasen generiranemu AI videu.

## Sakuga priprava na udarec (anticipation → impact → follow-through)

Vir: standardna animacijska terminologija (glej `04_sakuga_cinematography.md`
za polno specifikacijo). V panojih to pomeni: akcijski kader naj v
start/end paru pokaže JASNO razliko stanja (npr. start = zamah nazaj v
pripravi, end = trenutek stika) -- ne dveh skoraj enakih poz, iz katerih AI
model ne more sklepati gibanja.

## Tempo -- koliko kadrov dejansko rabi en prizor (2026-12-26, real najdba)

Real pipeline test (2026-12-26) je Ten (preobrat/vrhunec, jedro kishōtenketsu
strukture -- glej `01_showrunner_dramaturgy.md`) sceno razbil na SAMO 1 kader.
To je manj kot katerakoli real izmerjena anime stopnja spodaj -- rezultat
deluje kot en AI video-clip, ne kot anime rez.

**Real izmerjeno s PySceneDetect na uradnih klipih** (glej
`04_sakuga_cinematography.md` za polno metodologijo in vire):
- Mirna/dialoška scena (Frieren "Only 10 Years"): osnovni ritem ~3.3s/kader.
- Akcijska scena (JJK "Gojo vs Sukuna"): osnovni ritem ~2.5s/kader.

Enako potrjuje Higgsfieldova lastna uradna tempo-tabela (direktorski format,
`get_preset_instructions("/anime-studio/references/direction")`): mirne/
dialoške scene rez vsakih 2.5-3.5s, akcijske/vrhunec scene rez vsakih 1.5-2s.

**Pravilo za to persono:** vsak kader naj bo ciljano 2.5-4s (mirna/dialoška
scena) ali 2-3s (akcijska/vrhunec scena) -- NE privzeto 4-5s za vse. Vsak
Ten-prizor (preobrat/vrhunec) MORA dobiti VSAJ 2 kadra, ne glede na to, kako
kratek je sam dogodek -- en sam kader tu ne zadostuje (enforced determinist
čno v `shot_spec.check_minimum_cuts_for_climax`, poroča kot pacing warning).
Znotraj obstoječe omejitve `MAX_SHOTS_PER_SCENE = 3` (do 15s skupaj na
sceno) je to vedno dosegljivo -- gre za IZBIRO kratkih kadrov, ne za novo
omejitev kode.

## Kaj ta persona NE sme

- Ne sme spreminjati kompozicije lika/prizora, ki jo je določil Settei
  Designer (persona 2) ali Sakuga DP (persona 5) -- samo razporeja njun
  material v panoje in Start/End pare.

# Odgovor na audio nalogo (2027-01-02)

Vir: Yugijevo direktno navodilo (D-request preko paket-za-clauda.zip),
`reports/AUDIO-AGENT-ANALIZA-ZA-CLAUDE-2027-01-02.md`,
`reports/ANATOMIJA-ROK-DODATEK-ZA-CLAUDE-2027-01-02.md`,
`projekt/KNJIGA-PROJEKTA.md`.

## Kar je dejansko narejeno (s pravimi orodji, ne na roko)

1. **audio_score agent v pipeline** -- nov modul `audio_score.py` (TDD, 13
   testov): preverja, da generirani video zvok ni nikoli ponovno
   uporabljen, da lip sync test velja samo za gibajoča usta, da foley
   drži 2-sličični toleranco, in da dva RAZLIČNA prostora ne delita iste
   ambience (točno bug, ki ga je Muse ujel v blokih 1-3). Trije pravi
   `audio_score` zapisi so v `projekt/audio/audio_score_blok{1,2,3}.yaml`
   -- vsi trije grejo skozi `run_audio_score_review()` brez napak.

2. **Generiran zvok iz videa je PREVERJENO zavržen, ne samo obljubljeno.**
   Z `faster-whisper` sem dejansko transkribiral izvirni vgrajeni zvok
   `axonris-blok1-2-3.mp4` -- res vsebuje govorjenega pripovedovalca vseh
   treh vrstic ("No gift, just the one who stays." / "The city never
   sleeps..." / "...something warm."), kar potrjuje Musovo trditev z
   dokazom, ne samo z zaupanjem. Finalni video je zgrajen z `-map 1:a`
   (samo nov zvok), izvirni `0:a` ni nikoli mapiran -- mehansko
   zagotovljeno, ne "stišano".

3. **Ambience ločen po prostoru.** Zgrajen s `ffmpeg` sintezo (NE
   licenciran SFX -- glej "Kar NI narejeno" spodaj): pisarna = 60Hz hum +
   bel šum, suh, brez reverb; ulica/dež = rjavi šum + highpass/lowpass +
   `aecho` (moker asfalt odboj); kuhinja = tih bel šum + 90Hz hladilnik
   pulz. Meja pisarna->ulica ni uganjena -- zaznana z `ffmpeg` scene-cut
   detekcijo na 13.2s (se ujema z vrstico 2 SRT-ja, ki se začne na 13.5s).

4. **Monolog zamenjan z mojim studijskim glasom**, onseti NISO premaknjeni:
   - blok1 "No gift..." onset 5.5s, izmerjena dolžina 5.77s
   - blok2 "The city never sleeps..." onset 13.5s (absolutno), dolžina 5.18s
   - blok3 "Mom would have left..." onset 1.2s (relativno na blok3), dolžina 2.89s
   Glas: Qwen3-TTS-12Hz-0.6B-CustomVoice, speaker `eric`, instruct
   "depressed, calm, low-pitched, slow, exhausted, resigned", dodatno
   upočasnjen `atempo=0.8` za težji tempo. Usta mirna (post-dub, po
   KNJIGA-GLASOV.md) -- preveril sem s transkripcijo finalnega mixa, da so
   vse tri vrstice razumljive in na pravem mestu (glej spodaj).

5. **Glasba: hladen 4-tonski padajoč motiv** (A3 G3 F3 D3), tih
   (-26dB), čez celoten video, ducked pod glas z `sidechaincompress`
   (>=6dB headroom, isto pravilo kot `onkyo_gate._DUCKING_MIN_HEADROOM_DB`).

6. **LUFS normalizacija**: cilj -14 LUFS / -1.5 TP, izmerjeno na finalnem
   mixu **-14.67 LUFS** (`audio_video_mux.measure_lufs`, obstoječa funkcija).

## Nov sestavljen video

`audio_build/axonris-blok1-2-3-FINAL-MIX-v1.mp4` (30.33s, enak video kot
`material/blok1-2-3-paket-v2/axonris-blok1-2-3.mp4`, samo zvok je nov).
Transkripcija finalnega mixa (faster-whisper, pravi test, ne trditev):
```
[0.0-13.8]  No gift, just the one who stays.
[13.8-21.7] The city never sleeps, it just stops noticing you.
[21.7-28.7] Now we would have left something warm.  (ASR negotovost "Mom"/"Now we" -- ista negotovost je imel tudi na ORIGINALNEM posnetku)
```

## Lip sync test -- NISEM izmeril, in povem zakaj namesto da ugibam

Rule 5 zahteva "en kratek kader govora z **gibajočimi usti**". V celotnem
trenutnem gradivu (bloki 1-3) je ves monolog odraslega Axonrisa **mirnih
ust** po kanonu (post-dub, KNJIGA-GLASOV.md) -- noben obstoječi posnetek
nima dejansko gibajočih ust med govorom. `audio_score.check_lip_sync_offset()`
je napisan in testiran (4 testi, vključno z mejnim primerom pri točno
80ms), toda real meritev na pravem kadru trenutno ni mogoča, ker tak kader
še ne obstaja. **Vprašanje za Yugija**: ali obstaja kakšen obstoječi
posnetek otroka ali drugega lika z vidnim govorom, na katerem bi to
izmeril, ali naj počakam na prvi tak kader, ko bo zgeneriran?

## QC poslušanja -- kaj je dejansko preverjeno (orodje, ne uho)

- Izvirni vgrajeni zvok dejansko VSEBUJE pripovedovalca (transkripcija
  zgoraj) -- zato je pravilo "nikoli ne uporabi" upravičeno, ne samo
  prepisano iz poročila.
- `ffprobe` potrjuje natanko 1 video + 1 audio stream v finalni datoteki
  -- stari trak ni podvojen niti ostal zraven.
- `ffmpeg silencedetect` (-35dB, 0.3s prag) ni našel nobene nenamerne
  tišine -- ambience je neprekinjen, duck pod glasom pa je nivojski, ne
  popolna tišina (to je pravilno za "Ma" koncept iz poročila, ne napaka).
- **Pravega človeškega poslušanja (subjektivna kvaliteta, čustvo) nisem
  nadomestil** -- priporočam, da Yugi dejansko posluša
  `audio_build/axonris-blok1-2-3-FINAL-MIX-v1.mp4`, preden gre to v
  kanon; orodja preverijo mehaniko, ne umetniški vtis.

## Kar NI narejeno (pošteno, ne prikrito)

1. **Foley (telefon, vrata hladilnika, omara, posoda, para, palčke, dih)
   ni narejen.** Nimam licenciranega SFX vira lokalno prenesenega (Sound
   Effect Lab / Sonniss / 99Sounds iz G-1263 priporočila) -- sintetičen
   sinusni "pisk" poimenovan kot pravi foley bi bil zavajajoč, zato ga
   raje pustim prazno (`foley: []` v vseh treh yaml zapisih) kot da
   prikažem lažno kakovost. Naslednji korak: prenesti par realnih CC0/CC
   BY zvokov in jih dejansko vstaviti po `check_foley_sync_tolerance()`.
2. **Ambience ni iz licenciranih posnetkov, je sintetizirana** (ffmpeg
   šum/sinusi/filtri) -- boljše kot prejšnji uniformni dež čez vse, a še
   vedno ne "pravi" zvok prostora. Jasno označeno v vsakem yaml zapisu
   (`reverb` opisuje tehniko, ne vir).
3. **Real lip sync meritev** -- glej zgoraj, čaka ustrezen kader ali
   Yugijev odgovor.
4. **Anatomija rok** (ločen report) -- implementiral sem samo mehanski
   del (`anatomy_gate.py`, deklarirana polja rok na kadru + "ni ob robu
   brez rame" pravilo, 10 testov). Pravo štetje prstov/rok na sliki
   zahteva vizijski model, ki ga deterministična koda ne more nadomestiti.

## Testi

`test_audio_score.py` (13) + `test_anatomy_gate.py` (10) = 23 novih,
vsi zeleni. Celotna regresija (`pytest -q`) poganjana po obeh modulih --
rezultat v commit sporočilu.

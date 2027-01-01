# Globoka analiza: manga, monolog, tempo, hierarhija — za Clauda

Yugi + Muse, 2027-01-01. Namen: pipeline mora iz uporabnikove ideje narediti
režirano zgodbo pravilnega tempa za izbrani format (short / 5 min / 20-min
epizoda), prilagojeno osebnosti uporabnika. Ta dokument je specifikacija
logike, ne predlog za razpravo brez implementacije.

## 1. Hierarhija (manjkajoča hrbtenica)
```
epizoda (format: 20 min) 
  sekvenca (3-6 min, en lok)
    scena (en prostor, en čas, ena funkcija)
      beat (20-40 s, ena informacija ali čustvo)
        kader/cut (2-5 s, ena akcija, ena kamera)
          generacijski blok (klip orodja, 1-3 kadri, reference po dolžini)
```
Vsaka persona mora vedeti svojo pozicijo (position card): serija -> epizoda ->
sekvenca -> scena -> beat -> kader -> blok. Pisatelj brez pozicije piše prehitro
(dokaz: manga v1, 8 enakih panelov, smrt+reinkarnacija+svet v 32 s).

## 2. Trije izdelki, ne eden
1. **Manga (name)** — za uporabnika/bralca: različne velikosti panelov
   (velikost = čas in teža), naracijski okvirčki = monolog, baloni = govor
   navzven, SFX = zvok, obrat strani = nov beat. Stran ≈ 30-45 s zaslona.
   Panel NI kader in NI klip.
2. **E-konte** — produkcija: kader, slika, kamera, akcija start->end,
   dialog/monolog/zvok, čas v sekundah. Tu se beat razbije na kadre.
3. **Čiste reference** — brez teksta, za generator: lik, ozadje, rekvizit,
   slog, start/end frame. Nastanejo iz odobrene mange + e-konteja.

## 3. Tempo po formatu (validator bere format profil)
- Short 30-60 s: hook 2 s, 8-15 kadrov, establishing je napaka.
- 5 min: 70-100 kadrov, kratek establishing, ena zgodba.
- 20 min: 300-400 kadrov, počasen začetek (vsakdan, svet, tišina),
  A/B del, setup/payoff. Pravilo "establishing pred akcijo" velja tu.
Limiti (max kadrov/scena itd.) se izpeljejo iz formata, niso fiksni.

## 4. Monolog sistem (pisatelj + režiser + zvok)
- Dva glasova: notranji glas odraslega (monolog, post-dub, usta mirna) in
  glas navzven (usta se gibljejo, silent_mouth_postdub). Ločeni polji v shemi:
  `monologue` in `dialogue`, vsako s speaker, emotion, onset, duration.
- Pravilo kontrapunkta: če slika pove, monolog molči. Monolog pove samo,
  česar slika ne more (misel, spomin, samoprevara). Max ~1 vrstica na beat.
- Razlaga sveta (exposition) je prepovedana oblika: svet se pokaže z detajli
  (miza za tri/en krožnik, obvestilo firme 02:47), monolog doda samo misel.
- Timing: monolog se izmeri (audio pre-lay) pred določitvijo dolžine kadra;
  kader = vrstica + dih + reakcija. Nikoli metronom enakih dolžin.

## 5. Montaža kot povezava (Henshu)
- Monolog čez sliko (voice-over B-roll), ne namesto slike.
- Zvočni mostovi: zvok prehiteva sliko (J-cut) ali zaostaja (L-cut);
  ambience se nadaljuje čez rez.
- Reakcija po vsaki informaciji (1-3 s tišine/obraz) — v mangi prazen panel,
  v videu pavza. Brez reakcij je tempo prehiter tudi ob pravilnih kadrih.
- Animatic lock pred generiranjem: manga paneli + izmerjen zvok + časovnica
  morajo delovati kot film, preden se porabi en kredit.

## 6. Režiser in pisatelj: kritična zanka
- Režiser (Enshutsu): okus kot pravila, vzori po žanru, veto nad scenarijem,
  mango/e-kontejem in rezom. Uporabnik da idejo in odobri smer (okus),
  režiser naredi obrt.
- Pisatelj: dialog, subtekst, want/need, setup/payoff, monolog po pravilih zgoraj.
- Vsak agent: identiteta/okus + knjižnica z zlatimi in anti-primeri +
  pogodba vhod/izhod + rubrika z vetom + spomin odločitev uporabnika.
- Zanka pred uporabnikom: avtor samopregled -> režiserjeva ocena z razlogi ->
  popravek (max 2-3) -> ponoven pregled. Uporabnik vidi samo, kar gre skozi,
  plus poštene slabosti. Ocena brez dokaza (kader, vrstica, meritev) ne velja.

## 7. Profili (personalizacija)
Vsaka persona bere: profil uporabnika (okus, vzori, anti-vzorci, orodja,
budget, preference log) + profil projekta (žanr, kanon, barvni zakon) +
profil formata (dolžina, platforma, tempo, limiti). Ista knjižnica,
drugačni parametri.

## 8. Podatkovni model (dodati/popraviti)
- `format_profile`, `user_profile`, `project_profile` kot podatki, ne prompt tekst.
- Hierarhija z ID-ji: episode/sequence/scene/beat/shot/block, parent povezave.
- Na beat: funkcija, informacija, čustvo, monolog vrstice, ciljni čas.
- Na kader: kamera, akcija start->end, dialogue/monologue ločeno,
  reference_pack, pre_reveal/reveal stanje, zvok (ambience/SFX/tišina).
- State ledger čez epizodo (lik, prostor, rekviziti, ura, svetloba).
- generation.json na blok: model, seed, prompt, reference verzije, strošek, poskusi.

## 9. Validatorji (deterministična koda)
- Tempo: kadrov/minuto in dolžine proti format profilu; enakomerne dolžine = napaka.
- Beat brez reakcije po informaciji = opozorilo režiserju.
- Monolog: max vrstic/beat, prepoved exposition oblik, onset+duration obvezna.
- Reference: brez reference_pack ni generiranja; gostota po dolžini bloka
  (10 s blok = 3 slike START/MID/END).
- Budget gate: ocena pred, dejanski strošek po, odobritev na generacijo.
- Modul brez klicatelja in polje izgubljeno upstream = FAIL, ne opozorilo.

## 10. Vrstni red produkcije
Ideja -> režiser predlaga smeri -> uporabnik izbere -> outline epizode ->
manga/name (odobritev) -> e-konte -> audio pre-lay (izmerjen) -> animatic lock ->
reference -> generiranje scena za sceno (budget gate) -> montaža z zvokom ->
QA z dokazi -> lessons learned v knjižnice.

## 11. Sprejemni testi
1. Iz ideje "programer umre ob 3:14, zbudi se kot deček" pipeline za format
   20 min naredi outline z beat-i, kjer prvih 6 minut vsebuje establishing,
   vsakdan, tišino in max 1 monolog vrstico na beat. Za short format isti
   vhod da hook v 2 s brez establishinga.
2. Manga stran ima različne velikosti panelov; nobena stran ni 4 enaki trakovi.
3. Vsak kader ima pozicijo v hierarhiji in reference_pack ali je blokiran.
4. Animatic časovnica se ujema z izmerjenim zvokom; ni tihega repa.

## 12. Odprte odločitve za Yugija (Claude jih ne odloča sam)
- Potrditev novega začetka (moderni svet, AI suženjstvo, survival igra) kot kanon.
- Smer branja mange (predlog levo->desno).
- Budget epizode in orodje za generiranje.

# Poročila za Clauda — manjkajoče zadeve v pipelineu

Zbral Muse na Yugijevo zahtevo 2027-01-01. Vse, kar v pipelineu še ni narejeno,
se zbira tukaj kot poročila. Claude jih pregleda, doda svoja priporočila in
sprogramira v pipeline. Yugi odloča o smeri; poročilo ni odobritev implementacije.

## Naloga za Clauda
1. Preberi vsako poročilo spodaj.
2. Za vsako točko odgovori v `reports/ODGOVOR-CLAUDE.md`: prevzemam / zavračam (zakaj) /
   že narejeno (commit) / rabim Yugijevo odločitev.
3. Dodaj svoja priporočila, ki jih poročila ne pokrivajo.
4. Implementiraj po prioriteti; vsaka sprememba s testom. Modul brez klicatelja
   in polje, izgubljeno upstream, sta napaki, ne napredek.

## Poročila (po prioriteti)
-2. **VODENJE-UPORABNIKA-VRATA-PREGLEDA-2027-01-01.md** — sistem vodi uporabnika;
   obvezna vrata pred dostavo (primerjava z vzori, osebnost lika, tempo, monolog,
   kontinuiteta, kritik); uporabnik odloča o okusu, ne obrti.
-1. **GLOBOKA-ANALIZA-MANGA-MONOLOG-TEMPO-2027-01-01.md** — hierarhija epizoda->blok,
   manga/e-konte/reference, monolog sistem, tempo po formatu, podatkovni model,
   validatorji, sprejemni testi.
0. **FORMAT-IN-OSEBNOST-PROFILI-2027-01-01.md** — profil uporabnika/projekta/formata;
   short vs 5 min vs 20-min anime epizoda (Yugijeva odločitev za AXONRIS);
   delovni dogovor Yugi+Muse -> Claude.
1. **REZISER-IN-SPECIALISTI-SPEC-2027-01-01.md** — kritični režiser (Enshutsu) z okusom
   in vetom; uporabnik da samo idejo, režiser razvije zgodbo; vsak agent knjižnica +
   specializacija + rubrika + veto + spomin odločitev; personalizacija.
2. **MANGA-REVIZIJA-pocasen-zacetek.md** — manga ≠ e-konte ≠ čiste reference;
   počasen začetek (establishing, tišina, vsakdan pred dogodkom), layout pravila strani.
3. **ANALIZA-LOGICNE-VRZELI-2026-12-31.md** — 40 manjkajočih logičnih elementov;
   vsak rabi lastnika, podatke, validator in dokaz.
4. **ANALIZA-REFERENCE-IN-PISATELJ-2026-12-31.md** — gostota referenc po dolžini bloka
   (10 s = 3 slike), shot->block compiler, position card za vsako persono.
5. **MANJKAJOCE-VLOGE-IN-KLJUCNE-SPREMEMBE.md** — Enshutsu, Sakkan, Onkyo, Henshu;
   deterministična koda za ledger/validatorje/budget; budget realnost.
6. **POST-SYNC-STORY-AUDIT.md** — Showrunner je checklist, ne scenarist; knjižnica
   ~40 % kompletna, 0 zlatih primerov, rule-ID pokritost 0 %.

## Pravila, ki veljajo vedno
- Kanon in zgodba se ne spreminjata brez Yugija; zgodba ne gre v javni repo.
- Generiranje/krediti samo z Yugijevo odobritvijo na generacijo, ocena prej, dejanski strošek potem.
- Nič ni "preverjeno" brez dokaza (test, meritev, datoteka+vrstica).
- Angleščina v animeju, silent mouth + Yugijev post-dub; otrok brez krvi/ran.

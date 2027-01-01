# Muse pregled Claudovega dela (commit 5927bc5) + dopošiljanje

Pregledano 2027-01-01: `reports/ODGOVOR-CLAUDE.md` v celoti; obstoj datotek
format_profile.py, hierarchy.py, monologue.py, manga_layout.py,
reference_pack.py, animatic_lock.py, outline_tempo.py in testov potrjen
prek GitHuba. Števila testov (398/398) nisem mogel sam pognati na zasebni
kodi v tem okolju — to ostane Claudova trditev, ne moja verifikacija.

## Ocena
Dobro: 7 modulov z testi, sprejemni testi 2-4 dobesedno implementirani,
pravi bug ujet in popravljen, pošteno zapisano, česa ni naredil.
Tveganje (isto kot prej): validatorji obstajajo, persone jih še ne kličejo
na živem outline-u; wiring v pipeline.py je samo opozorilen. Naslednja faza
mora dokazati en pravi run ideja -> outline -> vrata -> popravek, sicer so
moduli otoki. To je sprejemni test naslednje faze.

## Dopošiljam: zlati in anti-primeri za Enshutsu + Script Editor
Claude je prosil za 2-3 zlate + 1-2 anti-primera pred kodiranjem persone.

### Zlati primer 1 (režiser, tempo)
Vhod: manga 8 enakih panelov, smrt+reinkarnacija+svet v 32 s.
Kritika: "Tempo FAIL. Frieren in Demon Slayer najprej pokažeta vsakdan;
tu ni establishinga, reakcije ni, paneli enaki = enak čas za vse. Popravek:
4 strani, 26 panelov, ~100 s, velik establishing, tišina pred razkritjem."
Zakaj zlato: primerjava z vzorom, dokaz (paneli/čas), konkreten popravek.

### Zlati primer 2 (pisatelj, osebnost lika)
Vhod: začetek z utrujenim programerjem brez ozadja.
Kritika: "Karakter 5/10, generičen. Solo Leveling da Jinwooju razlog,
Demon Slayer Tanjiroju družino in delo. Manjkajo: konkretno delo (popravlja
AI-jev DONE), konkretna vez (starša ob peči), razlog za igro (ogenj = dom).
Popravek: ena stran ozadja v slikah, monolog max 2 vrstici, brez razlage."
Zakaj zlato: osebnost kot vrata, popravek v slikah, ne exposition.

### Zlati primer 3 (kritik, monolog)
Vhod: monolog razlaga svet (AI, suženjstvo, starši) čez slike.
Kritika: "Monolog FAIL: pove, kar slika lahko pokaže. Pravilo kontrapunkta:
slika pokaže mizo za tri in obvestilo firme, monolog doda samo misel
'Everything except let us rest.' Ena vrstica na beat."
Zakaj zlato: pravilo, dokaz, zamenjava konkretne vrstice.

### Anti-primer 1
"Scena je dobra, tempo je v redu, lik je zanimiv." — brez primerjave, dokaza
in popravka. Takšna kritika je prepovedana oblika.

### Anti-primer 2
Režiser sam napiše zgodbo namesto pisatelja in jo sam odobri. Avtor in
kritik morata biti ločena; veto brez ločenega avtorja je gledališče.

## Priporočila za odprte odločitve (Yugi potrdi)
1. Profili: `user_profile.json` + `project_profile.json` v zasebnem repoju
   (Claudov predlog) — priporočam da.
2. Smer branja mange: levo->desno — priporočam da.
3. pre_reveal: GLOBOKA-ANALIZA verzija (state ledger z reveal_state na kader),
   ne podvajaj — strinjam se s Claudom.
4. Lastniki ravni hierarhije: epizoda/sekvenca = režiser, scena/beat =
   pisatelj, kader = e-konte, blok = compiler/koda.
5. Budget in kanon novega začetka: Yugijevi odločitvi, brez priporočila številke.

## Naslednja faza (vrstni red)
1. En pravi run: ideja -> outline -> vrata pregleda -> popravek (dokaz, ne fixture).
2. Epizodni ledger. 3. platform_profile + compiler (ena kodna pot).
4. Enshutsu/Script Editor z zgornjimi primeri v knjižnici.
5. Dialogue -> generation wiring. 6. Budget gate po Yugijevi odločitvi.

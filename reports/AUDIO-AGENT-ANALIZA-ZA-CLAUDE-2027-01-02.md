# Audio agent: globoka analiza in navodila za Clauda (2027-01-02)

## Cilj
Audio ni dodatek na koncu. V animeju je zvok polovica režije: tišina, dih, prostor in en sam zvok ob pravem kadru naredijo čustvo. Cilj studia: prepoznaven zvočni podpis čez serije, ki ga gledalec čuti, ne opazi. Vsak blok mora imeti zvočno partituro pred montažo, ne po njej.

## Kaj je šlo narobe v blokih 1-3 (dokazi)
1. Generiran video je imel vgrajen odmev pripovedovalca. Uporabnik ga je slišal, QC ga ni ujel, ker QC ni poslušal, samo gledal sličice.
2. Ambience je bil enakomeren šum dežja čez vse, brez prostora: pisarna, ulica in kuhinja so zvenele enako.
3. Monolog je bil položen na sekundo po občutku, brez izmerjenega onseta glede na akcijo (rez, pogled, zapiranje vrat).
4. Glasba je bila samo tiha podlaga, brez motiva, ki bi se vrnil v naslednjih blokih.
5. Ni bilo foleyja vezanega na vidne akcije: telefon, vrata hladilnika, omara, posoda, palčke, para.
6. Lip sync še ni testiran. Odrasli Axonris ima monolog z mirnimi usti, otrok govori zunaj, torej lip sync pride v poštev šele pri otroku in drugih likih. Ne testirati na odraslem.

## Kako delajo profesionalni anime studii (principi)
1. **Zvok pred sliko (pre-lay)**: dialog/monolog se posname in izmeri pred animacijo kadra. Timing kadra sledi glasu, ne obratno.
2. **Ma (tišina)**: pavza je zvok. Pred pomembno vrstico se ambience umakne, gledalec se nagne naprej.
3. **En zvok, en pomen**: vsak ponavljajoč se zvok ima pomen (vibracija telefona = firma, hladilnik = praznina, ogenj = toplina). Ne dodajaj zvokov brez pomena.
4. **Prostor**: vsak prostor ima svojo akustiko (reverb, frekvence). Pisarna = suh hum in tipke daleč, ulica = dež in odboj od mokrega asfalta, kuhinja = majhen prostor, hladilnik, para.
5. **Foley je igra**: dih, požirek, obleka, koraki povedo čustvo, ko obraz ne sme.
6. **Glasba kot motiv**: kratek motiv (3-5 tonov) za lik/svet, ki se vrača v različnih aranžmajih. Hladen svet = piano/synth, topel svet = isti motiv na drugem instrumentu.
7. **Dinamika**: glasnost se gradi čez epizodo, ne vsak blok posebej na maksimum. LUFS -14 za dostavo, ampak znotraj bloka mora biti kontrast tiho-glasno.
8. **Ducking z namenom**: glasba in ambience se umakneta pod glas, ampak ne mehanično; včasih zvok okolja preglasi lik, ko je lik nemočen.

## Zvočni podpis studia (neopazen, ponovljiv)
- Motiv: 4 toni navzdol za hladen svet, isti toni navzgor za topel svet/ogenj.
- Tišina pred vsako monolog vrstico: 0,4-0,8 s umika ambiencea.
- Dih lika slišen enkrat na blok, ob čustvenem obratu.
- En sam nizek ton ob uri (02:30, 02:45, 02:55, 03:00), vedno isti, gledalec ga bo nezavedno povezal s časom.
- Dež kot rdeča nit prvega sveta, ogenj kot rdeča nit drugega.

## Pipeline: audio agent (P0)
Vsak blok ima `audio_score` zapis pred montažo:
```yaml
block: 3
space: kitchen_small
ambience: {type: rain_window, level_db: -28, reverb: small_room}
foley:
  - {at: 0.0, sound: fridge_hum, sync_to: door_open}
  - {at: 3.2, sound: fridge_door_close, sync_to: cut}
  - {at: 3.6, sound: cupboard_creak, sync_to: hand_reach}
  - {at: 6.7, sound: steam, sync_to: cup_open}
voice:
  - {line: "Mom would have left something warm.", onset: 1.2, measured_duration: 3.37, mouth: still, silence_before: 0.6}
music: {motif: cold_4tone, level_db: -24, duck_under_voice_db: -6}
loudness: {target_lufs: -14, true_peak: -1.5}
```
Pravila:
1. **Generiran zvok iz videa se nikoli ne uporablja.** Vedno se zavrže in naredi ambience posebej. QC mora poslušati: transkripcija zvoka brez glasu mora biti prazna, sicer je v njem skrit govor/odmev.
2. **Izmerjen timing**: onset in trajanje glasu iz dejanske datoteke, ne ugibanje. Podnapis iz iste meritve.
3. **Sync točke**: vsak foley vezan na vidno akcijo z časom iz kadra, toleranca 2 sličici.
4. **Prostor po kadru**: ambience se menja z rezom, zvočni most čez rez (J/L cut) 0,3-0,8 s.
5. **Lip sync gate**: samo za govor z gibajočimi usti. Test: en kratek kader otroka, izmeriti zamik ust proti glasu, sprejemljivo pod 80 ms. Če model tega ne zmore, govor gre čez hrbet/profil/reakcijo drugega lika, kot delajo studii.
6. **QC poslušanje**: cel blok se posluša brez slike (ali z zaprtimi očmi v zapisu): ali se razume prostor, čustvo, vrstica; ali je kaj prenasičeno; ali tišina deluje.
7. **Glasovi**: Claude ima studio in svoje glasove, naj naredi bolj realne posnetke, ampak timing, onset, tišina pred vrstico in mešanje morajo slediti temu zapisu, da bo rezultat enak ali boljši. Vsak glas ima karakteristiko: odrasli depresiven miren nizek, počasen; otrok topel; narrator storyteller.
8. **Arhiv**: vsak blok shrani audio_score, vire zvoka in licence (Meditation Impromptu CC BY kredit).

## Testni protokol za Clauda
1. Vzemi blok 3 final kot referenco timinga, zamenjaj samo glas s studijskim, ne premikaj onseta.
2. Naredi lip sync test na enem kadru govora, poročaj izmerjen zamik.
3. Naredi ambience za tri prostore posebej in pokaži razliko.
4. Vrni blok z audio_score zapisom in QC poslušanja.

# Analiza: referenčne slike glede na dolžino kadra + pisatelj ne ve, kje je
Datum: 2026-12-31. Vir: izkušnje iz FeelRooty demo videov (28.–29. 12.) + stanje AXONRIS pipelina.

## 1. Yugijeva opazka (potrjena v praksi)
Eksterno orodje generira max 10 s in sprejme max 3 referenčne slike. Ko je kader 10 s, ena sama referenca ne zadošča: liki izginejo, se spremenijo, akcija se izgubi. Pravilno je delovalo šele, ko so bile 3 slike za 10 s.
Sklep: število referenc ni fiksno, ampak funkcija dolžine generacije in števila likov/akcij.

## 2. Pravilo referenčne gostote (novo, za validator)
- Generacija do 5 s: 1–2 referenci (start frame + lik ali start+end).
- Generacija 10 s: 3 reference z vlogami: START (začetna poza/kompozicija), MID (ključna akcija ali drugi lik), END (končna poza, kamor mora priti).
- Generacija nad 10 s: ne obstaja kot ena enota; razdeli na kadre 3–5 s ali na 10 s bloke, vsak s svojim paketom.
- Vsaka referenca ima tip: character / location / prop / style / start / mid / end. Validator zavrne generacijo brez START in END pri dolžini nad 5 s.
- Referenca mora fizično dovoljevati akcijo (vrata dovolj velika in odprta, površina poimenovana, liki na mizi). Preveri pred generacijo, ne po njej.
- Omejitve iz prakse: max ~5 likov na kader, 1–2 jasni akciji, kratek prompt. Dolg prompt = več napak, ne manj.

## 3. Enota generacije ni enota kadra
Pipeline misli v kadrih 3–5 s, eksterno orodje v klipih do 10 s, Higgsfield Anime Studio v scenah 3–45 s.
Manjka prevajalnik (compiler): kadri -> generacijski bloki glede na platformo.
Platforma je podatek, ne koda: platform_profile {max_duration_s, max_refs, prompt_max_chars, dialogue_languages, start_end_frames: bool}.
Compiler združi kadre v blok, izbere reference po pravilu gostote, napiše kratek prompt v dialektu platforme in zabeleži, kateri kadri so v bloku.

## 4. Pisatelj ne ve, kje je (glavna vrzel)
Zdaj: Showrunner je strukturni checklist (Ki/Sho/Ten/Ketsu), Ekonte reže kadre. Nihče nima jasne slike, kje v epizodi smo in zakaj scena obstaja.
Manjka hierarhija z lastnikom in izhodom na vsaki ravni:
1. Serija (bible): svet, pravila, lok. Lastnik: Showrunner. Izhod: series_bible.
2. Epizoda: want/need, akti, obrat, cliffhanger. Lastnik: Showrunner + Script Editor (diagnostika). Izhod: episode_outline.
3. Sekvenca: več scen, en cilj. Izhod: sequence_card.
4. Scena: funkcija (kaj se spremeni), vstop/izstop stanje. Lastnik: scenarist. Izhod: scene_card.
5. Kader: ena akcija, start/end stanje. Lastnik: Ekonte/Sakuga. Izhod: shot_spec.
6. Generacijski blok: platforma, reference, prompt. Lastnik: compiler (koda, ne persona). Izhod: generation.json.

Vsaka persona dobi "position card" (kje sem): epizoda, akt, scena X/Y, funkcija scene, prejšnja in naslednja scena, stanje likov (state ledger), proračun.
Brez tega pisatelj piše sceno brez konteksta in kader brez funkcije. To je vzrok za metronom 3x4.0 s in plamen, ki gori pred prižigom.

## 5. Kaj še manjka (iz prakse 28.–29. 12.)
- State ledger čez scene (lik, oblačila, rekviziti, paleta, geografija), ne samo prev_shot.
- Feedback zanka: zavrnjen kader gre nazaj k lastniku napake z imenom napake, ne v splošni retry.
- Lessons log, ki se dejansko bere pred naslednjo sceno (napaka -> pravilo -> validator).
- Audio modul: izmerjena pripoved proti oknom kadrov, podnapisi na izmerjene segmente govora, glasnost na končni datoteki.
- Montaža: ponovno kodiranje celote, nikoli stream-copy združevanje (pokvari časovne oznake, predvaja samo prvi del).
- QC na končni datoteki: decode, blackdetect, silencedetect, kadri okoli spojev, govor slišen na svojem mestu.

## 6. Vrstni red popravkov (predlog)
P0: position card + scene_card funkcija; pravilo referenčne gostote v validator; platform_profile + compiler kadri->bloki.
P1: state ledger; feedback zanka z lastnikom napake; lessons log v branje.
P2: audio modul; montaža/QC modul.
Dokaz: ena scena od outline do generiranega bloka brez izgube polja, z 10 s blokom in 3 referencami, ki prestane QC.

## Copy-paste za Clauda
Implementiraj v pipelinu: (1) platform_profile kot podatek (max_duration_s, max_refs, prompt_max_chars, dialogue_languages, start_end_frames); (2) compiler kadri->generacijski bloki, ki po pravilu referenčne gostote zahteva START/MID/END reference za blok nad 5 s in zavrne blok brez njih; (3) position card za vsako persono (epizoda, akt, scena X/Y, funkcija scene, prej/naslednja, state ledger, proračun) in scene_card s funkcijo ter vstop/izstop stanjem; (4) hierarhijo serija->epizoda->sekvenca->scena->kader->blok z lastnikom in izhodno datoteko na vsaki ravni. Acceptance test: ena scena gre od episode_outline do generation.json brez izgube polja, 10 s blok brez MID reference pade na validatorju, pisatelj v position card vidi, kje v epizodi je. Brez novih modulov brez klicatelja.

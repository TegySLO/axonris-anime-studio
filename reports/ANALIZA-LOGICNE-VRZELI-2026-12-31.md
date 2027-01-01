# Logične vrzeli pipelina: kaj manjka poleg referenc in position card
Datum: 2026-12-31. Načelo: vsak element ima lastnika, podatek, validator in dokaz. Brez tega je želja, ne pravilo.

## A. Kontekst in stanje
1. Position card (kje sem): epizoda, akt, scena X/Y, funkcija, prej/naslednja.
2. State ledger: lik (starost, oblačila, poškodbe, rekviziti v rokah), lokacija, čas dneva, paleta, geografija levo/desno. Posodobi se po vsaki sceni, bere se pred vsako.
3. Reveal state: pre_reveal/reveal na kader, ne na sceno. Kar še ni razkrito, ne sme biti vidno (gauntlet pred FORGE).
4. Knowledge state: kaj lik ve in česa še ne ve. Pisatelj ne sme uporabiti informacije, ki je lik nima.
5. Canon vs invented: vsak element označen canon / invented / placeholder. Izmišljeno se ne sme tiho spremeniti v canon.

## B. Vzročnost in zgodba
6. Scene function: kaj se v sceni spremeni (vstop stanje -> izstop stanje). Scena brez spremembe se črta.
7. Cause chain: vsak dogodek ima vzrok v prejšnjem. Plamen ne gori pred prižigom.
8. Setup/payoff register: vsak setup ima načrtovan payoff in obratno.
9. Want/need + obstacle na epizodo in sceno. Brez ovire ni drame, samo zaporedje slik.
10. Emotional arc: čustvo na vstopu in izstopu scene, emotion obvezno polje, ne okras.

## C. Prostor in kamera
11. Screen geography: levo/desno zaklenjeno, 180-stopinjsko pravilo, smer gibanja čez rez.
12. Shot scale progression: wide/medium/close zaporedje ima razlog, ne naključje. Climax rabi več rezov (Ten min 2 kadra).
13. Affordance check: referenca fizično dovoljuje akcijo (vrata, površina, velikost).
14. Character count + action count limit na kader (iz prakse: ~5 likov, 1-2 akciji).

## D. Čas in ritem
15. Duration from action/dialogue, ne metronom. Enake dolžine kadrov = napaka validatorja.
16. Audio pre-lay izmerjen pred generacijo; dolžina kadra iz izmerjene vrstice + dih.
17. Caption timing iz izmerjenih segmentov govora, nikoli ugibanje.
18. Pacing budget epizode: koliko sekund na akt/sceno glede na proračun kreditov.

## E. Identiteta in kontinuiteta
19. Reference density glede na dolžino (START/MID/END za 10 s).
20. Identity block verbatim, look-variant po stanju (pre/post reveal), age pin (platforma privzeto 22).
21. Re-anchor vsakih nekaj kadrov na character pack, da drift ne raste.
22. Prop continuity: rekvizit v roki ostane v roki, dokler ga kader ne odloži.

## F. Platforma in generacija
23. Platform profile kot podatek: max_duration, max_refs, prompt_max_chars, jeziki dialoga, start/end frames.
24. Compiler kadri -> generacijski bloki, prompt v dialektu platforme, kratek.
25. Generation record: model, seed, prompt, reference verzije, strošek, poskus št.
26. One variable at a time med poskusi; draft pred final.

## G. Zvok
27. Dialogue mode na kader: generated / silent_mouth_postdub / none. Speaker, line, onset, duration, emotion, channel potujejo skozi vse handoffe.
28. Unified soundtrack: generiran zvok stran, glas spredaj, ambience in glasba slišna zadaj.
29. Loudness in govor preverjena na končni datoteki, ne v projektu.

## H. Proračun in odobritve
30. Cost gate: ocena pred, dejanski strošek po, na epizodo. Odobritev na generacijo, ne trajna.
31. Approval gates: zgodba, storyboard, finalna scena. Kdo odobri kaj.
32. Budget-aware writing: pisatelj ve, koliko sekund si lahko privošči, preden piše.

## I. Povratna zanka in učenje
33. Feedback route: zavrnitev gre k lastniku napake z imenom napake.
34. Lessons log: napaka -> vzrok -> pravilo -> validator, bere se pred naslednjo sceno.
35. QC na pikslih: kadri 0/25/50/75/100 %, spoji, usta med govorom, prepovedane barve.
36. Sample re-validation v CI: shranjen vzorec, ki ga nova pravila zavrnejo, je zastarel.

## J. Verzije in sledljivost
37. Vsak izhod ima verzijo in vir (katera persona, kateri commit, kateri vhod).
38. Field trace: vsako polje ima ustvarjalca in porabnika; polje brez porabnika je mrtvo.
39. Module caller check: modul brez klicatelja v produkcijskem toku ne obstaja.
40. Mechanism vs story ločitev: generična logika v shared repo, zgodba nikoli.

## Prioriteta
P0: position card, state ledger, scene function + cause chain, reference density, platform profile + compiler, cost gate.
P1: knowledge state, setup/payoff, feedback route, lessons log v branje, audio modul.
P2: pacing budget, QC avtomatizacija, sample CI.

## Copy-paste za Clauda
Dodaj v pipeline logične elemente A-J iz ANALIZA-LOGICNE-VRZELI-2026-12-31.md, vsakega z lastnikom, podatkovnim poljem, validatorjem in acceptance testom. Začni s P0. Vsak nov modul mora imeti klicatelja v produkcijskem toku in test, ki ga namerno pokvari in mora pasti. Brez polj brez porabnika.

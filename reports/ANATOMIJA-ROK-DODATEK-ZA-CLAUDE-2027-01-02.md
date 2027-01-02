# Dodatek za Clauda: anatomija rok (2027-01-02)

## Kaj se je zgodilo (dokazi iz bloka 3)
1. Kader 2, prvi take: leva roka na levem robu je izgledala odrezana od telesa. Napaka je bila že v referenci (roka ob robu kadra, brez vidne povezave z ramo). Popravljeno s popravljenim anchorjem, ne samo s promptom.
2. Kader 1: podvojena desna roka ob vratih hladilnika. Referenca ima roko, ki drži rob vrat, prsti so nejasni/prekriti z robom vrat; model je med gibanjem zapiranja izumil drugo roko.

## Vzrok
- Referenca ni anatomsko nedvoumna: roka ob robu kadra, roka prekinjena z robom vrat/omare, prsti skriti.
- Prompt z negativnimi navodili ("no extra hands") ne zadošča; model ne šteje rok.
- QC na majhnem contact sheetu pri 2 fps napake ne ujame zanesljivo.

## Pravila za pipeline (P0)
1. **Anatomy gate na referenci pred generiranjem**: vsaka referenca se preveri v polni ločljivosti s cropom rok. Zavrniti, če: roka se dotika roba kadra brez vidne rame, roka je prekinjena z objektom, prsti niso berljivi, število rok ni natanko 2 (ali 1, če je druga namerno skrita za telesom in to piše v shot specu).
2. **Popravljen anchor**: če referenca pade na anatomy gate, se najprej naredi popravljena referenca (roki jasno ločeni, vsaka povezana rama->dlan, ena roka ena naloga), pokaže uporabniku, šele nato video. Nikoli ne generiraj videa iz anatomsko nejasne reference in ne upaj na prompt.
3. **Shot spec za roki**: vsak kader ima polji `left_hand: {task, start, end}` in `right_hand: {task, start, end}`. Ena roka = ena naloga ves kader (npr. desna drži vrata, leva dol ob boku in se ne dvigne). Prompt se generira iz tega speca.
4. **Kompozicija**: roke ne smejo biti ob robu kadra; aktivna roka mora biti v celoti v kadru z vidno ramo in rokavom.
5. **QC po generiranju**: crop rok v polni ločljivosti za vsako sekundo + zadnja sličica; prešteti roke in prste; contact sheet sam ni QC. Zavrnjen take se ne montira.
6. **Error log**: vsaka anatomska napaka se zapiše z vzrokom (referenca/prompt/gibanje) in popravkom, da se isti vzorec ne ponovi.

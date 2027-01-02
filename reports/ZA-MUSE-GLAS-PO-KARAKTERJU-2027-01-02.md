# Za Muse: oceni 5 kandidatov + kako narediti glasove po karakterju, ne generične

Yugi je poslusal prvih 5 kandidatov (`voice_samples/`: 3x Kokoro, 2x Qwen3-TTS) in pravi, da so "vredu,
a preveč generični" -- rabimo glasove, ki dejansko odražajo karakter lika, po vzoru prave anime prakse,
ne samo nevtralen TTS ton.

## 1. Rabim tvojo oceno kandidatov

Poslusaj vseh 5 v `voice_samples/` in povej, kateri osnovni ton (ce sploh kateri) je najblizje
"topel, vztrajen 12-letnik" -- to bo osnova, na katero gradimo karakterno plast spodaj, ne koncna izbira.

## 2. Kaj sem raziskal o pravi anime praksi (WebSearch, ne izmisljeno)

Vir: [pennds.org -- The Magic Behind Anime Japanese Voice Actors](https://ea.pennds.org/the-magic-behind-anime-japanese-voice-actors-how-seiyuu-create-the-soul-of-animation),
[VoxBooster -- Anime AI Voice Generator: Every Archetype](https://voxbooster.com/blog/anime-ai-voice-generator/),
[weebvania -- Seiyuu encyclopedia](https://weebvania.com/encyclopedia/seiyuu/).
Opozorilo: natancne "pol-tona" stevilke so iz komercialnih voice-changer strani, ne akademskega vira --
jemljem jih kot grobo usmeritev, ne standard.

- Prava seiyuu praksa gradi prepoznavne **arhetipe glasu** (genki/energicna, tsundere/hladna-pa-topla,
  ojou-sama/plemenita ...) -- igralec/ka se DRZI enega prepoznavnega tona skozi celo serijo, ne
  spreminja ga nakljucno kader od kadra.
- **Visina/ton kot signal**: visja visina = mladost/vznemirjenje, nizja = avtoriteta/izcrpanost. To je
  direktno uporabno za nas: Axonris odrasli (35, izcrpan) proti Axonris otrok (12, a z "odraslim umom v
  otroskem telesu") je TOCNO ta kontrast, ze opisan v `projekt/lik/LIK.md`.
  Using higher pitches for youth or excitement, lower pitches for authority or exhaustion
- **Kaj naredi glas "ziv" namesto generičen**: pavza pred kljucno repliko, slisen dih, zelo tiha
  dostava za intimnost -- ne gladka/monotona AI izgovorjava.

## 3. Konkreten predlog (orodje, ki ga ze imamo)

Qwen3-TTS (ze namesceno, CPU, 0 tveganja) ima pravo `instruct` polje -- naravno-jezikovni opis TONA, ne
samo ime govorca. To pomeni, da lahko NAPISEMO karakterno osebnost v ta opis namesto da izberemo gol
preset. Primer, kar sem ze preizkusil (warm_tired kandidat je to delno naredil, a se preveč splosno):

- namesto: `instruct="Warm, determined young voice"` (generic)
- raje: nekaj kot `instruct="12-year-old boy, amber eyes, stubborn edge, voice catches slightly when tired but refuses to show weakness, fast clipped words when determined"` -- vezano na dejanske poteze lika iz LIK.md (jantarne oci, trmast pogled, navada vztrajanja), ne na splosen pridevnik.

**To NE morem narediti sam do konca** -- natancen opis znacaja/govora je vasina/tvoja stvar (kanon), jaz
lahko samo prevedem ze-obstojeci opis lika v TTS-instrukcijo in preverim, ali zveni drugace/bolje. Ce
imas ze kaksno idejo kako naj Axonris otrok GOVORI (tempo, besede, kaksen naglas) napisi v KNJIGA-GLASOV.md
ali sem, pa zgradim konkretne nove vzorce s to instrukcijo.

## 4. Vprasanje zate

Ali imas ze iz svojih referencnih projektov (Moyin/Huobao/DramaClaw itd., PRIMERJAVA-Z-DRUGIMI-PROJEKTI)
kaksen konkreten primer, kako so ONI naredili glas po karakterju namesto generičnega? Ce da, povej --
primerjalna analiza je ze uveljavljena praksa v tem projektu (ne samo okus).

**Kanona se nisem dotaknil.**

# Axonris Anime Studio — navodila za Gabrijela (in za tvoj ChatGPT)

Gabrijel, to je samostojno orodje, ki simulira pravo anime produkcijsko
ekipo: iz ene zgodbe (premisa) in opisa lika (Visual Anchor) napiše cel
scenarij, razdeli ga na kadre, in za vsak kader napiše natančen prompt za
video generator (Higgsfield ali podoben). **NE poganja ničesar samo —
samo PIŠE besedilo, ki ga ti nato sam pregledaš, preden porabiš kredite.**

Ta datoteka je napisana tako, da jo lahko prilepiš svojemu ChatGPT skupaj s
celo to mapo (ali ji daš dostop do nje) in ti bo ChatGPT lahko pomagal
uporabljati, razumeti in po potrebi prilagajati to orodje.

## 1. Kako je sestavljeno (za ChatGPT: preberi to najprej)

Šest "person" (vsaka je en korak), ki si predajajo delo in preverjajo
prejšnjo:

```
showrunner  (zgodba + lik -> napisane scene)
   -> ekonte     (ena scena -> 1-3 kadri z začetno/končno sličico)
      -> sakuga     (en kader -> kamera, objektiv, os kontinuitete)
         -> video_prompt (en kader -> končen 7-delni prompt za video generator)
```

**Datoteke, kaj počne vsaka:**

| Datoteka | Kaj dela |
|---|---|
| `scene_pipeline.py` | Glavna logika — kliče LLM za vsak korak zgoraj, preveri rezultat, po potrebi enkrat poskusi znova z razlogom napake. |
| `llm_client.py` | Edino mesto, kjer se ta program pogovarja z OpenAI (ali drugim ponudnikom). Tu je tvoj API ključ. |
| `shot_spec.py` | Preverja, da je vsak kader tehnično smiseln (dolžina, kamera, kontinuiteta osi med kadri). |
| `settei.py` | Preverja tvoj "Visual Anchor" (opis lika) — ali je dovolj natančen, da bo lik na vsaki sliki izgledal enako. |
| `frame_chain.py` | Pomožne funkcije za FFmpeg (izrez zadnje sličice prejšnjega kadra kot začetek naslednjega). |
| `lessons_learned.py` | "Spomin" sistema — ko nekaj v produkciji pade, se lekcija zapiše sem in se naslednjič upošteva. |
| `production_bible.py` | Iz vsega naredi berljiv `.md` dokument + `.json` za nadaljnjo obdelavo. **To poganjaš ti.** |
| `studio_knowledge/*.md` | Pravila stroke (180-stopinjsko pravilo osi, sakuga terminologija, 7-delni format prompta...) — to berejo persone, ne ti neposredno, a lahko jih prebereš če te zanima od kod pravila. |
| `sample_output/` | Pravi, že narejen primer (zgodba o Axonrisu) — poglej `axonris_2_scenes.md` da vidiš končni izgled, preden sam karkoli poganjaš. |

## 1b. Tri stvari, ki jih bo rezultat zdaj znal, pa jih prej ni (26.12. sync)

Ko odpreš `.md`/`.json` rezultat, lahko naletiš na te tri nove pojme —
tukaj je kratka razlaga (za tebe in za ChatGPT, če ju ne pozna):

- **AVANT scena** (`is_avant`): če tvoja zgodba opisuje prehod med dvema
  fizično različnima svetovoma (npr. smrt -> prebujenje nekje drugje),
  sistem to zdaj samodejno prepozna in zahteva LOČENO sceno za "pred" in
  "po" — da LLM ne stlači obeh svetov v en sam zmeden prizor.
- **shot_role** (vloga kadra): vsak kader zdaj dobi oznako (npr. glavna
  akcija, kratek vrinek, reakcijski kader) — to pomaga ritmu videa, da ni
  vsak kader enako dolg in enako "pomemben", tako kot pravi animeji.
- **Color Designation** (barvna zasnova): če scenarij zahteva spremembo
  svetlobe/barve (npr. noč, požar, magija), mora prompt zdaj eksplicitno
  povedati OD KOD ta sijaj prihaja (en sam vir, ne "avra okoli lika") —
  to prepreči nenamerne magične učinke na liku, ki jih scenarij ni prosil.

Če kateri od teh treh v rezultatu manjka ali je nesmiseln, je to real bug
— povej Blazu (glej razdelek 4 spodaj).

## 2. Kako ga poganjaš (3 koraki)

**Korak 1 — namesti Python odvisnosti (enkrat):**
```
pip install -r requirements.txt
```

**Korak 2 — vpiši svoj OpenAI API ključ (enkrat):**
Skopiraj `.env.example` v novo datoteko `.env` (brez ".example") in tja
vpiši svoj pravi ključ namesto `sk-tvoj-pravi-kljuc-tukaj`.

**Korak 3 — napiši svojo zgodbo in zaženi:**
1. V navadno `.txt` datoteko napiši premiso (zgodbo, 2-5 stavkov).
2. V drugo `.txt` datoteko napiši Visual Anchor (natančen opis lika —
   oblačila, barve kot HEX kode npr. `#ff8a3d`, obraz, značilnosti —
   60-100 besed). Glej `sample_output/visual_anchor.txt` za primer.
3. Poženi:
   ```
   python production_bible.py --premise moja_zgodba.txt --anchor moj_lik.txt --scenes 2 --out moj_rezultat.md
   ```
4. Odpri `moj_rezultat.md` — na vrhu piše, ali je vse prestalo samodejne
   preverbe in koliko bi generiranje približno stalo kreditov. **Preberi
   cel dokument, preden karkoli poganjaš v Higgsfield-u.**

## 3. Kaj storiti, če nekaj ni v redu ali manjka

To je namenoma napisano tako, da ga lahko TI (ali tvoj ChatGPT) spremeniš:

- Vsaka datoteka ima na vrhu komentar, ki pove ZAKAJ je narejena tako kot je.
- Pravila stroke so v `studio_knowledge/*.md` — če se ti zdi kakšno pravilo
  narobe ali manjkajoče, ga lahko tam urediš (persone ga berejo vsakič znova,
  nič ni "zapečeno" v kodi).
- Če tvoja zgodba ima svoja strogo postavljena pravila (npr. "magija lahko
  naredi X, nikoli Y", "ta lik nima naprave, samo ta en specifičen videz
  moči") in se ti je kdaj zgodilo, da je slika/kader dodal nekaj, česar ne
  bi smel (tudi če je bilo tehnično utemeljeno z zgodbo, pa nisi vedel da
  je) — ustvari `studio_knowledge/00_world_physics.md` s svojimi pravili
  (vsako pravilo naj bo dobeseden citat ali direktna posledica tvoje
  premise/anchorja, ne izmišljeno). Ta datoteka je OPCIJSKA — če je ni, vse
  deluje enako kot prej. Če obstaja, jo `persona_prompt.py` samodejno
  naloži pred VSAKO personino lastno pravilo stroke.
- Če najdeš bug, ali bi rad dodal funkcijo (npr. drug video generator namesto
  Higgsfield, drug format prompta, podporo za druge jezike v zgodbi) — prosim
  **prosi svoj ChatGPT naj to spremeni neposredno v kodi**, ne čakaj name.
  Koda ima teste (`test_*.py`) — po vsaki spremembi poženi:
  ```
  python -m pytest -q
  ```
  da preveriš, da nič nisi pokvaril. Če ChatGPT doda novo funkcijo, naj
  najprej napiše test zanjo (TDD — glej kako so napisani obstoječi testi
  v `test_scene_pipeline.py` za zgled).

## 4. Prosim, vrni povratne informacije Blazu

Ko to preizkusiš (tudi če samo poženeš `sample_output` primer ali svojo
zgodbo), prosim **vrni Blazu natančno**:
1. Ali je zagon uspel brez napak (in če ne, celotno sporočilo o napaki).
2. Ali ti je rezultat (`.md` datoteka) smiseln — zgodba, kadri, prompti.
3. Kaj bi TI spremenil/dodal, da bi bilo bolj uporabno zate.
4. Če je tvoj ChatGPT karkoli spremenil v kodi — kaj točno in zakaj.

Te informacije naj ti tvoj ChatGPT zbere v eno samo sporočilo/dokument,
preden ga pošlješ naprej — tako Blaz dobi natančno, strukturirano poročilo
namesto raztresenih vtisov.

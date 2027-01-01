# Format in osebnost: pipeline se prilagodi človeku in dolžini

Yugi, 2027-01-01: gradiva midva (Yugi + Muse), kar narediva pravilno, gre gor
Claudeu na GitHub. Logika pipelinea se mora prilagoditi za vse, ki delajo z njim:
pipeline in knjižnica se prilagodita osebnosti tistega, ki dela — nekdo dela
shorte, nekdo 5 minut, Yugi se je odločil za anime epizodo 20 minut.

## Tri plasti profila (vsaka persona bere vse tri)
1. **Profil uporabnika** — okus, vzori, anti-vzorci, jezik, orodja, budget,
   preference log (odobritve/zavrnitve z razlogi). Primer Yugi: počasen začetek,
   cel-shaded, brez generičnega glasu, post-dub lastnega glasu, kratki prompti
   za zunanje orodje (max 10 s, 3 reference).
2. **Profil projekta** — žanr, kanon, barvni zakon, liki, tema. Primer AXONRIS.
3. **Profil formata** — dolžina in platforma; določa tempo, število kadrov,
   strukturo, hook, budget in katera pravila knjižnice veljajo.

Ista knjižnica, drugačni parametri: režiser za short ni isti režiser kot za
20-minutno epizodo, čeprav je ista persona.

## Formati
| | Short (9:16, 30–60 s) | Kratek film (5 min) | Anime epizoda (20 min) |
|---|---|---|---|
| Kadrov | 8–15 | 70–100 | 300–400 |
| Začetek | hook v 2 s, brez establishinga | kratek establishing, en vsakdanji beat | počasen: vsakdan, svet, tišina (Frieren/Demon Slayer) |
| Struktura | 1 ideja, 1 obrat, loop/CTA | Ki-Sho-Ten-Ketsu ena zgodba | A/B del, več scen, setup/payoff čez epizodo |
| Dialog | malo ali nič, podnapisi | zmerno | polni dialog, post-dub |
| Manga | 1 stran | 6–10 strani | poglavje, ~40–60 strani name |
| Budget logika | poceni, hitre iteracije | srednje | drago: animatic lock + budget gate obvezna |
| Kritika | hook in jasnost v 3 s | tempo in čustveni lok | kontinuiteta, setup/payoff, utrujenost tempa |

Validator mora format poznati: pravilo "establishing pred akcijo" velja za
20 min, za short je napaka. MAX_SHOTS_PER_SCENE in podobni limiti se izpeljejo
iz formata, niso fiksni.

## Posledica za AXONRIS (Yugijeva odločitev: 20 min)
- Epizoda ~1200 s, ~300–400 kadrov, več scen z A/B delom.
- Začetek (smrt -> slum -> starka -> FORGE) je prvih ~2–3 minute, ne cela epizoda.
- Generiranje vsega naenkrat je budgetno nemogoče: produkcija po scenah,
  animatic/manga za celo epizodo najprej, video scena za sceno po odobritvi.
- Ledger stanja in kontinuiteta čez 400 kadrov nista opcija, sta pogoj.

## Delovni dogovor Yugi + Muse -> Claude
1. Midva oblikujeva in testirava logiko tukaj (spec, primeri, kritika).
2. Kar je pravilno, Muse da gor v `reports/` (zasebni repo; generični mehanizem
   brez zgodbe lahko v javni anime-studio).
3. Claude pregleda, doda priporočila v `reports/ODGOVOR-CLAUDE.md`, sprogramira s testi.
4. Muse preveri commite na kodi, ne po poročilu.

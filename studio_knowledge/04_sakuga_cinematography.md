# Sakuga Director of Photography -- kamera, os, montaža

Vir: 180-degree rule / axis of action (Wikipedia "180-degree rule",
"Screen direction", cyberfilmschool.com "Screen Continuity") in standardna
animacijska terminologija za ključne poze (anticipation/impact/follow-
through -- glej hyperlific.com "What Is Sakuga?" in sakugabooru analize).

## 180-stopinjsko pravilo osi (Axis of Action) -- resnično pravilo, ne mit

**Pravilo:** Si predstavljaj namišljeno črto med dvema likoma/subjektoma v
prizoru. Vsaka kamera v tem prizoru MORA ostati na isti strani te črte --
sicer se liku na zaslonu "obrne" smer gledanja/gibanja med dvema rezoma in
gledalec dobi vtis, da se je lik obrnil, čeprav se v zgodbi ni.

**Dokazano opažanje (Wikipedia, citira empirično raziskavo):** gledalci
dejansko ne zavestno opazijo vsake kršitve -- a to NE pomeni, da je
varno kršiti pravilo namerno v generiranem videu, kjer bo vsaka taka
kršitev dodatno zmedla AI model pri NASLEDNJEM kadru (model nima
"zavestnega razumevanja", samo kopira kar vidi).

**Posebnost pri borbenih/akcijskih prizorih (vir: screenweaver.ai, fight
choreography viri):** os se med bojem LAHKO premika skupaj z akcijo -- to
NI kršitev, dokler je premik zvezen (kamera "nosi" gledalca čez črto) ali
dokler vmes ni nevtralen kader PRECEJ NA ČRTI, ki resetira orientacijo.
Pri spopadih z več kot 2 udeležencema je dovoljeno imeti VEČ 180°-osi za
različne pare likov hkrati.

**Praktično pravilo za `ShotSpec.screen_axis`:** vsak kader eksplicitno
zapiše `subject_side` (left/right) in `facing_direction` -- Video Prompt
Compiler (persona 6) to prebere in NIKOLI ne zgenerira naslednjega kadra z
obrnjenimi vrednostmi, razen če je eksplicitno označen kot
`axis_reset_neutral_shot`.

## Shot-size jump rule (lestvica izrezov)

Standardna montažna praksa: med dvema zaporednima kadroma istega subjekta
naj bo VIDNA razlika velikosti plana (Wide → Medium → Close-Up → Extreme
Close-Up), ne skoraj enak plan -- rez med dvema skoraj identičnima
velikostma deluje kot napaka/"jump cut", ne kot namerna montaža.

## Key poses -- anticipation / impact / follow-through

- **Anticipation (priprava):** zamah/zasuk nazaj PRED akcijo -- daje
  gledalcu (in AI modelu) jasen signal, kaj sledi.
- **Impact (stik):** kratek, visoko-kontrasten trenutek stika (2-3 sličice
  pri 24fps, pogosto z vizualnim poudarkom -- blisk, monokromatski utrip).
- **Follow-through (posledica):** gibanje PO stiku (odboj, zdrs, prah) --
  brez tega akcija deluje "zamrznjeno", ne fizično.

**Posledica za `[SINGLE ACTION TRAJECTORY]` polje (persona 6):** ena 4-5s
akcija naj pokrije SAMO EN od teh treh delov, ne vseh treh naenkrat -- "zamah
meča in udarec in odskok" v enem kadru je 3 akcije, razdeli na 2-3 kadre.

## Leče in gibanje kamere (praktičen priročnik, ne izmišljen standard)

- Širokokotna (24mm) + hiter zoom/"crash zoom" = udarec, šok, razkritje.
- Standardna (35mm) + počasen dolly-in = naraščajoča napetost.
- Tele (85mm) + plitva globinska ostrina = intimen/čustven dialog.
- Orbit/360 okoli subjekta = aktivacija moči, hero-moment, razkritje
  transformacije.

## Kaj ta persona NE sme

- Ne sme spreminjati fizične akcije, ki jo je zapisal scenarist/Showrunner
  -- samo določa KAKO je akcija posneta (kot, leča, os), ne KAJ se zgodi.

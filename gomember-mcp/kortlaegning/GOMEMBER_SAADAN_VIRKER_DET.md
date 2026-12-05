# Sådan virker goMember: hold, etiketter og medlemsstatus

Overblik skrevet 5. december 2026 ud fra goMembers offentlige hjælpeside
(support.gomember.com, artiklerne er fra august-december 2026 og gælder den
nye goMember). Det er goMembers egen beskrivelse - ikke afprøvet mod Strong
Gyms data, og intet er ændret i goMember. Hvor vores egne data siger noget
andet eller mere, står det under "Hos Strong Gym".

Læs denne fil, før du foreslår klubben at slette, rette eller rydde op i
goMember.

## Grundideen: alt er etiketter

- I goMember findes der kun én måde at gruppere medlemmer på: **etiketter**.
  Et medlemskab er en etiket med pris, et hold er en etiket man melder sig til,
  en rolle (fx Træner) er en etiket, der markerer en funktion.
  ([Hvad er en etiket?](https://support.gomember.com/hc/da/articles/27760327983132))
- Etiketter ligger i fem standard-kategorier: **Hold, Medlemskab, Gruppe,
  Produkt og Rolle**. Medlemskab = løbende kontingent; produkt = engangskøb
  (fx klippekort); gruppe = man bliver sat i den, man melder sig ikke til.
  ([Hvad er et medlemskab?](https://support.gomember.com/hc/da/articles/28062385371548),
  [Hvad er et hold?](https://support.gomember.com/hc/da/articles/28062411611420))
- En etiket giver **ikke** administratoradgang. Den gives separat under
  Indstillinger → System → Rettigheder.

## Hold (aktiviteter)

**Begreber.** En aktivitet er et arrangement medlemmer tilmelder sig. Den er
enkelt, gentagende eller kursus. En gentagende aktivitet består af
"underaktiviteter" - de enkelte gange - lavet ud fra en "rullende tidsplan"
med startdato, slutdato, ugedage, tid og varighed. Aktiviteter oprettes altid
ud fra en **aktivitetsskabelon**, som bestemmer standardværdier (farve,
kontaktperson, pladser, tilmelding) og tilladelser.
([Hvad er en aktivitet?](https://support.gomember.com/hc/da/articles/28212361363868),
[Opret en aktivitet](https://support.gomember.com/hc/da/articles/28240198794780),
[Aktivitetsskabeloner](https://support.gomember.com/hc/da/articles/28232066434588))

**Ret.** Hele serien rettes på selve aktiviteten (navn, beskrivelse, farve,
lokation). Tidspunkt rettes på en enkelt gang, og ved Gem vælger man "kun
denne", "denne og efterfølgende" eller "alle". Sluttid flytter ikke med af sig
selv. Samme felt på mange aktiviteter rettes på én gang via skabelonens
"Sæt specifikke data på aktiviteter" - rammer ALLE aktiviteter under skabelonen.
Ændrede tilladelser på en skabelon slår straks igennem på alle dens aktiviteter.
([Rediger en aktivitet](https://support.gomember.com/hc/da/articles/29055241708444),
[Ret en aktivitetsskabelon](https://support.gomember.com/hc/da/articles/30520954279196),
[Opdater data på flere aktiviteter](https://support.gomember.com/hc/da/articles/28242580346652))

**Aflys eller slet** ([artikel](https://support.gomember.com/hc/da/articles/28269975253788)):

| | Aflys | Slet |
|---|---|---|
| Aktiviteten bagefter | Bliver stående, markeret aflyst | Forsvinder helt |
| Tilmeldinger | Aflyses | **Slettes** |
| Besked til tilmeldte | Kan sendes | Nej |
| Betalinger | Kan krediteres | Nej |
| Fortrydes | Nej | Nej |
| Omfang i en serie | kun denne / denne og efterfølgende / alle fremtidige | kun denne / flere i serien |

goMember skriver selv: "Har aktiviteten tilmeldte eller betalinger, så aflys
den i stedet for at slette den."

**Inaktiv.** Aktivitetsoversigten har en kolonne "Aktiv" og et filter "Vis
aktive", og en aktivitet kan sættes til "Vis ikke på hovedkalender". Hjælpesiden
forklarer ikke, hvad der gør en aktivitet inaktiv (sandsynligvis at
slutdatoen er passeret - ikke bekræftet).
([Find rundt i aktivitetsoversigten](https://support.gomember.com/hc/da/articles/29051602309532))

**Fremmøde** registreres pr. gang: åbn aktiviteten → tandhjulet → Deltagere →
klik kalender-ikonet ud for hver deltager (grønt = mødt). Kan også gøres i
appen og fra hjemmesiden. Kræver "Registrér deltagelse" slået til på
aktiviteten.
([Registrér fremmøde](https://support.gomember.com/hc/da/articles/28360472861084))

### Hos Strong Gym
- De 39 "aktiviteter" fra `/api/activity` har felter, der svarer til
  skabelonens tilladelser (`allowSingle`, `allowRecurring`, `allowCourse`,
  `allowedToCreate` ...). Det er ikke afklaret, om de i goMembers skærmbilleder
  hedder aktiviteter eller aktivitetsskabeloner. API'et har intet aktiv-felt.
- Kun 7 af 39 har `registerAttendance` slået til. Fremmøde kan kun registreres
  på dem - det kan forklare, at fremmøderegistreringen stoppede i oktober.
- **Konsekvens for de gamle hold:** Sletning fjerner også alle tidligere
  tilmeldinger. Vores statistik bygger på dem. Anbefal derfor ikke sletning af
  hold med historik; brug aflysning af fremtidige gange, slutdato eller "Vis
  ikke på hovedkalender". Sletning kun for fejl/dubletter uden tilmeldinger
  (fx "Test booking").

## Etiketter

- **Oprettes** under Indstillinger → Medlemmer → Etiketter, med kategori.
- **Deaktivér eller slet**
  ([artikel](https://support.gomember.com/hc/da/articles/28065243649180)):
  - Deaktivér (fjern "Aktiv"): etiketten bliver, medlemmerne beholder den, kan
    stadig tildeles manuelt. Kan slås til igen.
  - Slet: fjernes fra alle medlemmer, kan ikke fortrydes, **ingen advarsel**
    selv om den er i brug eller har pris, og **automatiseringer, der bruger
    etiketten, slettes med** uden advarsel.
  - goMember anbefaler: er du i tvivl, så deaktivér.
- **Automatisk tildeling** findes på tre måder:
  - "Tildel automatisk" + alder/køn på etiketten: virker KUN ved indmeldelse.
    ([artikel](https://support.gomember.com/hc/da/articles/28865830482844))
  - Automatiseringer (Indstillinger → Automatisering), fx "når medlem fylder
    18: tildel senior, fratag junior". Kan deaktiveres.
    ([artikel](https://support.gomember.com/hc/da/articles/28702980900508))
  - Kørslen "Auto tildel hold/medlemskab" på etiketlisten: tildeler OG fjerner
    etiketter ud fra alder/køn på alle valgte medlemmer på én gang.
    ([artikel](https://support.gomember.com/hc/da/articles/28205435019804))
- Manuel tildeling ignorerer holdets maks. antal.
  ([artikel](https://support.gomember.com/hc/da/articles/28065969542556))
- Hjælpesiden siger ikke, at en etiket fjernes af sig selv, når et medlem
  udmeldes.

### Hos Strong Gym
- Siden "Strong Gym i tal" viser etiketter uden aktive medlemmer. Anbefal at
  **deaktivere** dem, ikke slette.

## Medlemsstatus (aktiv, udmeldt, slettet)

- **Udmelding = gøre inaktiv.** Medlemmets stamkort → afsnittet Status →
  fjern "Medlem aktiv" → evt. Udmeldelsesdato → Gem. Al historik bevares, og
  medlemmet kan genaktiveres.
  ([artikel](https://support.gomember.com/hc/da/articles/28114773718940))
- **En udmeldelsesdato gør ikke i sig selv medlemmet inaktivt.** Det kræver,
  at fluebenet fjernes, eller en automatisering, der gør det på datoen.
- **Online udmelding** (Indstillinger → Medlemmer → Indstillinger): når et
  medlem beder om udmelding, gør systemet én af fem ting: slet permanent, gør
  inaktiv, **tildel en etiket (fx "Ønsker udmeldelse")**, fratag en etiket,
  eller intet (en automatisering klarer det). Link til udmelding står som
  standard i kontingentopkrævninger.
  ([artikel](https://support.gomember.com/hc/da/articles/28205475355676))
- **Slet permanent** fjerner medlemmets data; kan ikke fortrydes. Via
  "Aktioner" på medlemslisten sker det **uden bekræftelse**.
  ([artikel](https://support.gomember.com/hc/da/articles/28203307356188))
- **Automatisk sletning** af udmeldte efter en valgt periode regnet fra
  udmeldelsesdatoen (GDPR). Fakturaer og betalinger bevares.
  ([artikel](https://support.gomember.com/hc/da/articles/27932186240156))
- Inaktiv er ikke det samme som blokeret: et inaktivt medlem kan stadig logge
  ind.

### Hos Strong Gym
- Strong Gym bruger etiketten "Ønsker udmelding" - det passer med
  online-udmelding sat til "tildel etiket". Medlemmet står derefter som aktivt,
  indtil nogen gør det inaktivt i hånden.
- 19. november: 20 aktive med etiketten (16 med passeret udmeldingsdato).
  5. december: 29 ikke aktive og 1 aktiv med etiketten - klubben har altså
  ryddet op i hånden. Bliver den manuelle opfølgning glemt, tælles udmeldte som
  aktive. En automatisering "gør inaktiv på udmeldelsesdatoen" ville fjerne
  den risiko.

## Rettigheder
([artikel](https://support.gomember.com/hc/da/articles/32244579681948))
- Gives pr. person under Indstillinger → System → Rettigheder, i områder:
  Site Administratorer (alt), Medlemsansvarlige, Hold- og etiketteansvarlige,
  Aktivitets- og Bookingansvarlige, Oprette nye aktiviteter, Regnskab,
  Opkrævning m.fl.
- En træner kan få ansvar for kun sit eget hold via "Ansvarlige personer" /
  "Ansvarlige etiketter" på holdet.

### Hos Strong Gym
- Læse-kontoen har roller svarende til aktivitets-, booking- og
  etiketansvarlig plus "Oprette nye aktiviteter". Det er mere end nødvendigt;
  se CLAUDE.md.

## Ubesvaret af hjælpesiden (spørg goMember support)
1. Hvad gør en aktivitet "aktiv"/"ikke aktiv" i oversigten, og kan man selv
   sætte den inaktiv?
2. Forsvinder fremmøde/tilmeldinger fra statistik og rapporter, når en
   aktivitet slettes - og når kun fremtidige gange i en serie slettes?
3. Fjernes et medlems etiketter (medlemskab) automatisk, når det gøres
   inaktivt? Stopper opkrævningen?
4. Hvorfor er "POP UP WOD" afholdt uden at stå i aktivitetslisten?
5. Kan læse-kontoen stadig læse hold og bookinger, hvis den fratages alle
   administratorroller?

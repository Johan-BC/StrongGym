# Bestyrelsens side - Strong Gym i tal, møder og økonomi

Lukket side for Strong Gyms bestyrelse på `/bestyrelse/`, bag login med e-mail-kode
(Cloudflare Access). Den samler:

- `/bestyrelse/` - **Strong Gym i tal** (`styring.html` fra repo-roden, kopieres ind af `byg.sh`):
  overblik, medlemstal, holdstatistik og fanen **Bestyrelse** med møder, dagsordener,
  referater og opgaver, der kan krydses af.
- `/bestyrelse/okonomi/` - økonomisiden: månedens tal, lønudgift, prognose og ønskeliste.

De natlige, samlede tal (`styring-*.json`) hentes fra det offentlige repo af worker'en og
vises kun for indloggede. Møder, referater, opgaver og økonomi ligger KUN i D1-databasen -
aldrig i repoet, som er offentligt.

## Opbygning

| Del | Hvad |
|---|---|
| `public/bestyrelse/index.html` | Genereres af `byg.sh` fra `../styring.html` (ikke i git) |
| `public/bestyrelse/okonomi/index.html` | Økonomisiden |
| `byg.sh` | Kopierer den nyeste `styring.html` ind - kør før hver deploy |
| `src/worker.js` | Cloudflare Worker: serverer siden og API'et under `/bestyrelse/api/` |
| `schema.sql` | Tabeller i Cloudflare D1 (måneder, ønskeliste, indstillinger, audit-log) |
| `seed-eksempel.sql` | Eksempeldata - ikke rigtige tal. Kan slettes med knappen på siden |
| `wrangler.toml` | Opsætning af worker, database og adgang |

Adgang sker i to lag:

1. **Cloudflare Access** ligger foran `/bestyrelse/*`. Man logger ind med en engangskode
   sendt til sin e-mail - ingen kodeord at administrere.
2. **Worker'en** verificerer selv Access-tokenet og slår e-mailen op i tabellen
   `board_members`. Står den ikke der, prøves de gamle lister `BOARD_EMAILS` /
   `VIEW_EMAILS` som reserve. Findes e-mailen ingen af stederne, afvises den.

Hver ændring skrives i tabellen `audit` med e-mail og tidspunkt.

## Opsætning (én gang)

Kræver en Cloudflare-konto (den samme som holdplan-worker'en) og Node.js.

```bash
cd bestyrelse
npm i -g wrangler          # eller brug npx wrangler ...
wrangler login

# 1. Database
wrangler d1 create stronggym-bestyrelse
#    -> kopiér database_id ind i wrangler.toml
wrangler d1 execute stronggym-bestyrelse --remote --file=schema.sql
wrangler d1 execute stronggym-bestyrelse --remote --file=seed-eksempel.sql   # valgfrit

# 2. Hvem har adgang (secrets, så e-mails ikke ligger i det offentlige repo)
wrangler secret put BOARD_EMAILS     # fx formand@...,kasserer@...
wrangler secret put VIEW_EMAILS      # kan være tom

# 3. Deploy
./byg.sh && wrangler deploy
```

### Cloudflare Access

1. Cloudflare-dashboard > **Zero Trust** (gratis op til 50 brugere). Vælg et team-navn,
   fx `stronggym` -> team-domæne `https://stronggym.cloudflareaccess.com`.
2. **Access > Applications > Add an application > Self-hosted**.
   - Domæne: der hvor siden ligger (se nedenfor), sti `bestyrelse`.
   - Policy: *Allow*, *Emails* = bestyrelsens e-mails. Login-metode: *One-time PIN*.
3. Kopiér **Application Audience (AUD) Tag** fra appens oversigt.
4. Sæt `ACCESS_TEAM_DOMAIN` og `ACCESS_AUD` i `wrangler.toml` og kør `wrangler deploy` igen.

Ændres bestyrelsen, opdateres tre steder: Access-policyen "Bestyrelsen" (dashboardet), secret'en
`BOARD_EMAILS` og tabellen `board_members` (navn, e-mail, rolle - kun i D1, aldrig i repoet).

### Roller

Adgang og roller står i tabellen `board_members` - ét sted at vedligeholde dem. Feltet
`rolle` er fritekst, og disse ord i det giver rettigheder (store og små bogstaver er lige
gyldige, rækkefølgen er ligegyldig):

| Ord i `rolle` | Betyder |
|---|---|
| `økonomi` | Må ændre økonomien. Alle i bestyrelsen kan se den. |
| `rettelser` | Ser fanen Rettelser (kladder i browseren, sendes aldrig til goMember). |
| `kun læsning` | Kan se siden, men ikke ændre noget. Også `læseadgang` eller `kun se`. |

Alt andet i feltet, fx `Formand`, betyder ingenting for adgangen. Står der ingen af ordene,
kan man se og skrive, men ikke røre økonomien.

Secrets'ene `BOARD_EMAILS`, `VIEW_EMAILS`, `ECONOMY_EMAILS` og `RETTELSER_EMAILS` bruges kun
som reserve, hvis e-mailen ikke står i tabellen, eller hvis databasen ikke svarer. De kan
slettes, når alle i bestyrelsen står i `board_members` - adgangen afhænger så kun af tabellen
og af Access-politikken. Så længe de findes, kan de give adgang til nogen, der ikke står i
tabellen; det er med vilje, så ingen bliver låst ude under overgangen.

### Hvor siden ligger

- **På stronggym.dk/bestyrelse** (anbefalet): kræver at domænet bruger Cloudflare DNS.
  Fjern kommentaren ved `routes` i `wrangler.toml`. Linket i hjemmesidens footer peger på
  `/bestyrelse/` og virker så uden ændringer.
- **Indtil da på workers.dev**: `https://stronggym-bestyrelse.<konto>.workers.dev/bestyrelse/`.
  Slå *Cloudflare Access* til for workers.dev under worker'ens *Settings > Domains & Routes*,
  og ret footer-linket i `index.html` til den fulde adresse.

## Lokal udvikling

```bash
cp .dev.vars.example .dev.vars
echo 'BOARD_EMAILS=din@mail.dk' >> .dev.vars
wrangler d1 execute stronggym-bestyrelse --local --file=schema.sql
wrangler d1 execute stronggym-bestyrelse --local --file=seed-eksempel.sql
wrangler dev
# åbn http://localhost:8787/bestyrelse/
```

`DEV_MODE` springer login over, men kun når siden kaldes på localhost.

## Danløn

Feltet *Samlet lønudgift* er foreningens samlede omkostning (bruttoløn plus ATP og
feriepenge). Importen læser en CSV- eller Excel-eksport, gætter kolonnen med beløb og timer,
springer "I alt"-rækker over og lægger sammen. Filen bliver ikke gemt - kun totalen.
Importen er ikke testet mod en rigtig Danløn-eksport endnu.

## Regler

- Læg aldrig rigtige økonomital, lønsedler eller bestyrelsens e-mails i repoet - det er offentligt.
- Siden må ikke få adgang uden om Cloudflare Access. Fjern ikke tjekket af `Cf-Access-Jwt-Assertion`.

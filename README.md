# Cene goriv v Sloveniji

Projektna naloga pri predmetu Osnove podatkovnih baz (OPB).

Avtorji: Aljaž Dežman, Ana Raspet, Pika Vidic

## Opis aplikacije

Aplikacija zbira in prikazuje podatke o bencinskih črpalkah v Sloveniji, s poudarkom na
cenah goriva. Uporabnik lahko pregleduje seznam črpalk, primerja zadnje cene posameznih
vrst goriva in ugotovi, kje v izbrani regiji je določeno gorivo najcenejše.

Podatki so shranjeni v podatkovni bazi PostgreSQL, spletni vmesnik pa je napisan v Pythonu
z ogrodjem Flask in predlogami Jinja2. Za običajno uporabo aplikacije zadošča uporabnik
baze s pravico branja; pisalne pravice so potrebne le pri uvozu in tedenskem posodabljanju
podatkov.

Aplikacija je razdeljena na tri nivoje:

- `Data` – dostop do baze (modeli in repozitoriji s SQL poizvedbami),
- `Services` – aplikacijska logika in uvoz podatkov,
- `Presentation` – HTML predloge in CSS.

## Osnovne funkcionalnosti

- Seznam vseh črpalk z iskanjem po nazivu, naslovu ali kraju
- Filtriranje črpalk po regiji in ponudniku ter straničenje rezultatov
- Stran s podrobnostmi posamezne črpalke (naslov, kraj, regija, ponudnik in njene zadnje cene)
- Pregled zadnjih cen goriv s filtroma po vrsti goriva in regiji
- Iskanje najcenejšega goriva: uporabnik izbere vrsto goriva (po želji tudi regijo),
  aplikacija pa izpiše črpalke, urejene od najnižje cene naprej
- Seznam vrst goriva, ki so v bazi

## Lokalni zagon aplikacije

1. Kloniraj repozitorij:

   ```bash
   git clone https://github.com/rainman137/OPB-Cene-goriv.git
   cd OPB-Cene-goriv
   ```

2. Ustvari in aktiviraj virtualno okolje:

   ```bash
   python -m venv .venv
   ```

   ```bash
   .venv\Scripts\activate
   ```

   Na sistemih Linux in macOS namesto tega uporabiš `source .venv/bin/activate`.

3. Namesti potrebne knjižnice:

   ```bash
   pip install -r requirements.txt
   ```

4. V korenu projekta ustvari datoteko `.env` s podatki za povezavo do baze
   (glej razdelek *Dostop do podatkovne baze*).

5. Ustvari prazno bazo (npr. v pgAdmin ali z `createdb`) in v njej poženi shemo:

   ```bash
   psql -h localhost -U uporabnisko_ime -d ime_baze -f Data/ustvari_prazno_bazo.sql
   ```

6. Napolni bazo s podatki iz CSV datotek:

   ```bash
   python Services/import.py
   ```

7. Zaženi aplikacijo:

   ```bash
   python app.py
   ```

   Aplikacija teče na naslovu `http://localhost:8080`.

## Kratka navodila za uporabo

1. Na začetni strani se izpiše seznam črpalk. V iskalno polje lahko vpišeš naziv črpalke,
   naslov ali kraj, s spustnima seznamoma pa omejiš prikaz na izbrano regijo ali ponudnika.
2. S klikom na ime črpalke se odpre stran s podrobnostmi in njenimi zadnjimi cenami.
3. Zavihek **Cene** prikaže zadnje cene vseh goriv; s filtroma izbereš vrsto goriva in regijo.
4. Zavihek **Najcenejše** je glavna funkcionalnost aplikacije: izbereš vrsto goriva
   (po želji še regijo) in dobiš seznam črpalk, kjer je to gorivo najcenejše.
5. Zavihek **Vrste goriva** vsebuje seznam goriv, ki jih aplikacija spremlja.

## Dostop do podatkovne baze

Podatki za povezavo se berejo iz datoteke `.env` v korenu projekta. Ta datoteka je v
`.gitignore` in ni del repozitorija, zato jo je treba ustvariti ročno:

```text
HOST=localhost
DB_NAME=ime_baze
DB_USER=uporabnisko_ime
DB_PASSWORD=geslo
```

Baza vsebuje šest tabel: `regija`, `kraj`, `ponudnik`, `vrsta_goriva`, `crpalka` in `cena`.
Za pregledovanje aplikacije zadošča uporabnik s pravico `SELECT`, za zagon uvoza
(`Services/import.py`) in tedenskega zajema pa uporabnik s pravicami `INSERT` in `UPDATE`.

Shema je zapisana v datoteki `Data/ustvari_prazno_bazo.sql`, ki poleg tabel ustvari še
tuje ključe in indekse na pogosto filtriranih stolpcih (`cena.datum_zajema`,
`cena.id_goriva`, `crpalka.id_kraja`, `crpalka.id_ponudnika`).

## ER-diagram

<img width="933" height="800" alt="opb-crpalke drawio" src="https://github.com/user-attachments/assets/652813cb-7a4b-41b5-9165-7469beb618c5" />

## Posodabljanje podatkov

- `Podatki_goriva/fetch_goriva.py` s spletnega vmesnika goriva.si pobere ponudnike,
  vrste goriva, črpalke in trenutne cene ter jih shrani v CSV datoteke v mapi
  `Podatki_goriva/data`.
- `Services/import.py` te CSV datoteke uvozi v bazo. Uvoz je zasnovan tako, da se ga
  lahko požene večkrat – obstoječi zapisi se posodobijo, novi pa dodajo.
- `zajem_tedenskih_podatkov.py` vsak teden pobere aktualne cene in jih zapiše v tabelo
  `cena`. Skripta je pri nas nastavljena v opravilniku (Task Scheduler), da se zažene
  ob torkih ob 00:10, ko se cene goriv posodobijo.

## Vir podatkov

Podatki o črpalkah in cenah goriva so pridobljeni prek javnega API-ja spletne strani
[goriva.si](https://goriva.si), šifrant poštnih številk pa je v datoteki
`Podatki_goriva/data/postne_stevilke.csv`.

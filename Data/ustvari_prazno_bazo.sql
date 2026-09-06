BEGIN;
SET LOCAL search_path TO public;

CREATE TABLE regija (
    id_regije SERIAL PRIMARY KEY,
    ime VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE ponudnik (
    id_ponudnika SERIAL PRIMARY KEY,
    zunanji_id INTEGER UNIQUE,
    naziv VARCHAR(200) NOT NULL UNIQUE
);

CREATE TABLE vrsta_goriva (
    id_goriva SERIAL PRIMARY KEY,
    koda VARCHAR(50) UNIQUE,
    naziv VARCHAR(100) NOT NULL,
    opis TEXT,
    enota VARCHAR(20) NOT NULL DEFAULT 'EUR/L'
);

CREATE TABLE kraj (
    id_kraja SERIAL PRIMARY KEY,
    ime VARCHAR(100) NOT NULL,
    postna_stevilka VARCHAR(20),
    id_regije INTEGER NOT NULL REFERENCES regija(id_regije),
    UNIQUE (ime, postna_stevilka)
);

CREATE TABLE crpalka (
    id_crpalke SERIAL PRIMARY KEY,
    zunanji_id INTEGER UNIQUE,
    naziv VARCHAR(200) NOT NULL,
    naslov VARCHAR(300),
    latitude NUMERIC(10,7),
    longitude NUMERIC(10,7),
    odpiralni_cas TEXT,
    id_kraja INTEGER NOT NULL REFERENCES kraj(id_kraja),
    id_ponudnika INTEGER NOT NULL REFERENCES ponudnik(id_ponudnika),
    aktivna BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE cena (
    id_cene SERIAL PRIMARY KEY,
    id_crpalke INTEGER NOT NULL REFERENCES crpalka(id_crpalke),
    id_goriva INTEGER NOT NULL REFERENCES vrsta_goriva(id_goriva),
    vrednost NUMERIC(6,3) NOT NULL,
    valuta VARCHAR(10) NOT NULL DEFAULT 'EUR',
    datum_zajema DATE NOT NULL DEFAULT CURRENT_DATE,
    UNIQUE (id_crpalke, id_goriva, datum_zajema)
);

CREATE INDEX idx_cena_datum ON cena(datum_zajema);
CREATE INDEX idx_cena_gorivo ON cena(id_goriva);
CREATE INDEX idx_crpalka_kraj ON crpalka(id_kraja);
CREATE INDEX idx_crpalka_ponudnik ON crpalka(id_ponudnika);

COMMIT;

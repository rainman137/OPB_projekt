import psycopg2
from dotenv import load_dotenv
from Data.models import Regija, Ponudnik, VrstaGoriva, Kraj, Crpalka, Cena
import os

load_dotenv()


def get_connection():
    return psycopg2.connect(
        host=os.getenv("HOST"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )


class RegijaRepo:
    def __init__(self):
        self.conn = get_connection()

    def dodaj(self, r: Regija):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO regija (ime) VALUES (%s) RETURNING id_regije",
                (r.ime,)
            )
            r.id_regije = cur.fetchone()[0]
        self.conn.commit()
        return r

    def vrni_vse(self) -> list[Regija]:
        with self.conn.cursor() as cur:
            cur.execute("SELECT id_regije, ime FROM regija")
            return [Regija(id_regije=row[0], ime=row[1]) for row in cur.fetchall()]


class PonudnikRepo:
    def __init__(self):
        self.conn = get_connection()

    def dodaj(self, p: Ponudnik):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO ponudnik (naziv) VALUES (%s) RETURNING id_ponudnika",
                (p.naziv,)
            )
            p.id_ponudnika = cur.fetchone()[0]
        self.conn.commit()
        return p

    def vrni_vse(self) -> list[Ponudnik]:
        with self.conn.cursor() as cur:
            cur.execute("SELECT id_ponudnika, naziv FROM ponudnik")
            return [Ponudnik(id_ponudnika=row[0], naziv=row[1]) for row in cur.fetchall()]


class VrstaGorivaRepo:
    def __init__(self):
        self.conn = get_connection()

    def dodaj(self, v: VrstaGoriva):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO vrsta_goriva (naziv, enota) VALUES (%s, %s) RETURNING id_goriva",
                (v.naziv, v.enota)
            )
            v.id_goriva = cur.fetchone()[0]
        self.conn.commit()
        return v

    def vrni_vse(self) -> list[VrstaGoriva]:
        with self.conn.cursor() as cur:
            cur.execute("SELECT id_goriva, naziv, enota FROM vrsta_goriva")
            return [VrstaGoriva(id_goriva=row[0], naziv=row[1], enota=row[2]) for row in cur.fetchall()]

    def vrni_vse_za_prikaz(self) -> list[dict]:
        with self.conn.cursor() as cur:
            cur.execute("SELECT koda, naziv, opis, enota FROM vrsta_goriva ORDER BY id_goriva")
            return [
                {"koda": row[0], "naziv": row[1], "opis": row[2], "enota": row[3]}
                for row in cur.fetchall()
            ]


class CrpalkaRepo:
    def __init__(self):
        self.conn = get_connection()

    def dodaj(self, c: Crpalka):
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO crpalka (naziv, naslov, latitude, longitude, id_kraja, id_ponudnika, aktivna)
                       VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id_crpalke""",
                    (c.naziv, c.naslov, c.latitude, c.longitude, c.id_kraja, c.id_ponudnika, c.aktivna)
                )
                c.id_crpalke = cur.fetchone()[0]
            self.conn.commit()
            return c
        except Exception as e:
            self.conn.rollback()  
            raise e

    def vrni_vse(self) -> list[Crpalka]:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT id_crpalke, naziv, naslov, latitude, longitude,
                           id_kraja, id_ponudnika, aktivna
                    FROM crpalka WHERE aktivna = TRUE
                """)
                return [Crpalka(
                    id_crpalke=row[0], naziv=row[1], naslov=row[2],
                    latitude=row[3], longitude=row[4],
                    id_kraja=row[5], id_ponudnika=row[6], aktivna=row[7]
                ) for row in cur.fetchall()]
        except Exception as e:
            self.conn.rollback()
            raise e

    def vrni_vse_za_prikaz(self) -> list[dict]:
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT c.naziv, c.naslov, k.ime AS kraj, k.postna_stevilka,
                       p.naziv AS ponudnik, c.aktivna
                FROM crpalka c
                LEFT JOIN kraj k ON c.id_kraja = k.id_kraja
                LEFT JOIN ponudnik p ON c.id_ponudnika = p.id_ponudnika
                ORDER BY c.naziv, c.naslov
            """)
            return [
                {"naziv": row[0], "naslov": row[1], "kraj": row[2],
                 "postna_stevilka": row[3], "ponudnik": row[4], "aktivna": row[5]}
                for row in cur.fetchall()
            ]

    def _sestavi_filtre(self, id_regije=None, id_ponudnika=None, iskanje=None):
        """Sestavi seznam SQL pogojev in pripadajocih parametrov.

        Vrednosti nikoli ne lepimo v SQL niz - vedno gredo kot %s parametri,
        sicer bi bila poizvedba ranljiva za SQL injection.
        """
        pogoji = []
        parametri = []

        if id_regije is not None:
            pogoji.append("r.id_regije = %s")
            parametri.append(id_regije)

        if id_ponudnika is not None:
            pogoji.append("p.id_ponudnika = %s")
            parametri.append(id_ponudnika)

        if iskanje:
            pogoji.append("(c.naziv ILIKE %s OR c.naslov ILIKE %s OR k.ime ILIKE %s)")
            vzorec = f"%{iskanje}%"
            parametri.extend([vzorec, vzorec, vzorec])

        return pogoji, parametri

    def vrni_filtrirane_za_prikaz(self, id_regije=None, id_ponudnika=None,
                                  iskanje=None, omejitev=None, odmik=0) -> list[dict]:
        """Vrne crpalke, ki ustrezajo filtrom. Brez filtrov vrne vse."""
        pogoji, parametri = self._sestavi_filtre(id_regije, id_ponudnika, iskanje)

        poizvedba = """
            SELECT c.id_crpalke, c.naziv, c.naslov, k.ime AS kraj, k.postna_stevilka,
            r.ime AS regija, p.naziv AS ponudnik, c.aktivna
            FROM crpalka c
            LEFT JOIN kraj k ON c.id_kraja = k.id_kraja
            LEFT JOIN regija r ON k.id_regije = r.id_regije
            LEFT JOIN ponudnik p ON c.id_ponudnika = p.id_ponudnika
        """

        if pogoji:
            poizvedba += " WHERE " + " AND ".join(pogoji)

        poizvedba += " ORDER BY c.naziv, c.naslov"

        if omejitev is not None:
            poizvedba += " LIMIT %s OFFSET %s"
            parametri.extend([omejitev, odmik])

        with self.conn.cursor() as cur:
            cur.execute(poizvedba, parametri)
            return [
                {"id_crpalke": row[0], "naziv": row[1], "naslov": row[2], "kraj": row[3],
                 "postna_stevilka": row[4], "regija": row[5],
                 "ponudnik": row[6], "aktivna": row[7]}
                 for row in cur.fetchall()
                 ]
    def vrni_po_id_za_prikaz(self, id_crpalke) -> dict | None:    #"Baza, daj mi podatke samo o črpalki številka 123 "(pac crpalka ma id 123).«
        """Vrne podatke o eni crpalki glede na njen ID."""
        with self.conn.cursor() as cur:
            cur.execute("""
            SELECT c.id_crpalke, c.naziv, c.naslov,
                   k.ime AS kraj, k.postna_stevilka,
                   r.ime AS regija, p.naziv AS ponudnik,
                   c.aktivna
            FROM crpalka c
            LEFT JOIN kraj k ON c.id_kraja = k.id_kraja
            LEFT JOIN regija r ON k.id_regije = r.id_regije
            LEFT JOIN ponudnik p ON c.id_ponudnika = p.id_ponudnika
            WHERE c.id_crpalke = %s
        """, (id_crpalke,))
            row = cur.fetchone()

        if row is None:
            return None

        return {
            "id_crpalke": row[0],
            "naziv": row[1],
            "naslov": row[2],
            "kraj": row[3],
            "postna_stevilka": row[4],
            "regija": row[5],
            "ponudnik": row[6],
            "aktivna": row[7],
        }

    def prestej_filtrirane(self, id_regije=None, id_ponudnika=None, iskanje=None) -> int:
        """Presteje crpalke, ki ustrezajo istim filtrom (potrebno za stranicenje)."""
        pogoji, parametri = self._sestavi_filtre(id_regije, id_ponudnika, iskanje)

        poizvedba = """
            SELECT COUNT(*)
            FROM crpalka c
            LEFT JOIN kraj k ON c.id_kraja = k.id_kraja
            LEFT JOIN regija r ON k.id_regije = r.id_regije
            LEFT JOIN ponudnik p ON c.id_ponudnika = p.id_ponudnika
        """

        if pogoji:
            poizvedba += " WHERE " + " AND ".join(pogoji)

        with self.conn.cursor() as cur:
            cur.execute(poizvedba, parametri)
            return cur.fetchone()[0]


class CenaRepo:
    def __init__(self):
        self.conn = get_connection()

    def dodaj(self, c: Cena):
        with self.conn.cursor() as cur:
            cur.execute(
                """INSERT INTO cena (id_crpalke, id_goriva, vrednost, valuta)
                   VALUES (%s, %s, %s, %s) RETURNING id_cene""",
                (c.id_crpalke, c.id_goriva, c.vrednost, c.valuta)
            )
            c.id_cene = cur.fetchone()[0]
        self.conn.commit()
        return c

    def vrni_zadnje_cene(self) -> list[Cena]:
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT DISTINCT ON (id_crpalke, id_goriva)
                    id_cene, id_crpalke, id_goriva, vrednost, valuta, datum_zajema
                FROM cena
                ORDER BY id_crpalke, id_goriva, datum_zajema DESC
            """)
            return [Cena(
                id_cene=row[0], id_crpalke=row[1], id_goriva=row[2],
                vrednost=row[3], valuta=row[4], datum_zajema=str(row[5])
            ) for row in cur.fetchall()]

    def vrni_zadnje_cene_za_prikaz(self) -> list[dict]:
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT DISTINCT ON (ce.id_crpalke, ce.id_goriva)
                    c.naziv AS crpalka, vg.naziv AS gorivo,
                    ce.vrednost, ce.valuta, ce.datum_zajema
                FROM cena ce
                LEFT JOIN crpalka c ON ce.id_crpalke = c.id_crpalke
                LEFT JOIN vrsta_goriva vg ON ce.id_goriva = vg.id_goriva
                ORDER BY ce.id_crpalke, ce.id_goriva, ce.datum_zajema DESC
            """)
            return [
                {"crpalka": row[0], "gorivo": row[1], "vrednost": float(row[2]),
                 "valuta": row[3], "datum_zajema": str(row[4])}
                for row in cur.fetchall()
            ]

    # Podpoizvedba, ki za vsako kombinacijo crpalke in goriva vrne zadnjo znano ceno.
    # Uporabljata jo obe spodnji metodi, zato je zapisana samo enkrat.
    ZADNJE_CENE = """
        SELECT DISTINCT ON (id_crpalke, id_goriva)
               id_crpalke, id_goriva, vrednost, valuta, datum_zajema
        FROM cena
        ORDER BY id_crpalke, id_goriva, datum_zajema DESC
    """

    def vrni_zadnje_cene_filtrirane(self, id_goriva=None, id_regije=None) -> list[dict]:
        """Zadnje cene z neobveznim filtrom po vrsti goriva in po regiji."""
        pogoji = []
        parametri = []

        if id_goriva is not None:
            pogoji.append("z.id_goriva = %s")
            parametri.append(id_goriva)

        if id_regije is not None:
            pogoji.append("r.id_regije = %s")
            parametri.append(id_regije)

        poizvedba = f"""
            SELECT c.naziv AS crpalka, k.ime AS kraj, r.ime AS regija,
                   vg.naziv AS gorivo, z.vrednost, z.valuta, z.datum_zajema
            FROM ({self.ZADNJE_CENE}) z
            JOIN crpalka c ON z.id_crpalke = c.id_crpalke
            LEFT JOIN kraj k ON c.id_kraja = k.id_kraja
            LEFT JOIN regija r ON k.id_regije = r.id_regije
            JOIN vrsta_goriva vg ON z.id_goriva = vg.id_goriva
        """

        if pogoji:
            poizvedba += " WHERE " + " AND ".join(pogoji)

        poizvedba += " ORDER BY c.naziv, vg.naziv"

        with self.conn.cursor() as cur:
            cur.execute(poizvedba, parametri)
            return [
                {"crpalka": row[0], "kraj": row[1], "regija": row[2],
                 "gorivo": row[3], "vrednost": float(row[4]),
                 "valuta": row[5], "datum_zajema": str(row[6])}
                for row in cur.fetchall()
            ]
#pridobitev zadnje cene goriva za izbrano crpalko 
    def vrni_zadnje_cene_za_crpalko(self, id_crpalke) -> list[dict]:
        """Vrne zadnjo znano ceno vsake vrste goriva za izbrano crpalko."""
        with self.conn.cursor() as cur:
            cur.execute("""
            SELECT DISTINCT ON (ce.id_goriva)    --za vsako vrsto goriva hocemo samo eno vrstico
                vg.naziv AS gorivo,
                ce.vrednost,
                ce.valuta,
                ce.datum_zajema
            FROM cena ce
            JOIN vrsta_goriva vg ON ce.id_goriva = vg.id_goriva
            WHERE ce.id_crpalke = %s
            ORDER BY ce.id_goriva, ce.datum_zajema DESC      --najnovejsi datum bo prvi
        """, (id_crpalke,))
            return [
                {
                    "gorivo": row[0],
                    "vrednost": float(row[1]),
                    "valuta": row[2],
                    "datum_zajema": str(row[3]),
                    }
                    for row in cur.fetchall()
                    ]

    def vrni_najcenejse(self, id_goriva, id_regije=None, omejitev=20) -> list[dict]:
        """Crpalke z najnizjo zadnjo ceno izbrane vrste goriva, urejene narascajoce.

        Ce je podana regija, isce samo znotraj nje. Upostevane so samo aktivne crpalke.
        """
        pogoji = ["z.id_goriva = %s", "c.aktivna = TRUE"]
        parametri = [id_goriva]

        if id_regije is not None:
            pogoji.append("r.id_regije = %s")
            parametri.append(id_regije)

        parametri.append(omejitev)

        poizvedba = f"""
            SELECT c.naziv AS crpalka, c.naslov, k.ime AS kraj, r.ime AS regija,
                   p.naziv AS ponudnik, vg.naziv AS gorivo,
                   z.vrednost, z.valuta, z.datum_zajema
            FROM ({self.ZADNJE_CENE}) z
            JOIN crpalka c ON z.id_crpalke = c.id_crpalke
            LEFT JOIN kraj k ON c.id_kraja = k.id_kraja
            LEFT JOIN regija r ON k.id_regije = r.id_regije
            LEFT JOIN ponudnik p ON c.id_ponudnika = p.id_ponudnika
            JOIN vrsta_goriva vg ON z.id_goriva = vg.id_goriva
            WHERE {" AND ".join(pogoji)}
            ORDER BY z.vrednost ASC
            LIMIT %s
        """

        with self.conn.cursor() as cur:
            cur.execute(poizvedba, parametri)
            return [
                {"crpalka": row[0], "naslov": row[1], "kraj": row[2], "regija": row[3],
                 "ponudnik": row[4], "gorivo": row[5], "vrednost": float(row[6]),
                 "valuta": row[7], "datum_zajema": str(row[8])}
                for row in cur.fetchall()
            ]

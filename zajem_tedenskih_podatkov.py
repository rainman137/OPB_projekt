#ta skripta je namenjena tedenskemu zajemu cen goriv s spletne strani goriva.si in pol vpisu teh cen v SQL bazo. Uporabila sem task scheduler, ki bo skripto zagnal vsak torek ob 00.10 ko se cene goriv posodobijo
import requests
from datetime import date
from Data.repository import get_connection


BASE = "https://goriva.si/api/v1"

# Ob vsakem zagonu se samodejno uporabi trenutni datum.
TODAY = date.today().isoformat()


def fetch_and_insert_weekly_prices():
    print(
        "Zagon tedenskega zajema: "
        "Pobiram trenutne cene iz goriva.si API..."
    )

    page = 1
    vsi_novi_zapisi = []

    # 1. DEL: Pobiranje trenutno veljavnih cen s spleta
    while True:
        r = requests.get(
            f"{BASE}/search/",
            params={
                "format": "json",
                "page": page,
                "franchise": "",
                "name": "",
                "o": "",
                "position": "",
                "radius": ""
            },
            timeout=30
        )

        # Ce API vrne napako, se izvajanje ustavi.
        r.raise_for_status()

        data = r.json()

        for s in data["results"]:
            station_id = int(s["pk"])

            for fuel_code, price in s["prices"].items():
                if price and price > 0.01:
                    vsi_novi_zapisi.append({
                        "zunanji_id_crpalke": station_id,
                        "koda_goriva": str(fuel_code).strip().lower(),
                        "vrednost": float(price)
                    })

        if data["next"] is None:
            break

        page += 1

    print(
        f"Zajetih {len(vsi_novi_zapisi)} trenutnih cen. "
        "Vpisujem v bazo ..."
    )

    # 2. DEL: Vpis v SQL tabelo 'cena'
    povezava = None
    kurzor = None

    try:
        povezava = get_connection()
        kurzor = povezava.cursor()

        # API uporablja zunanji ID crpalke.
        # V tabeli cena pa potrebujemo notranji id_crpalke.
        kurzor.execute("""
            SELECT zunanji_id, id_crpalke
            FROM crpalka;
        """)

        crpalke_po_zunanjem_id = {
            int(row[0]): row[1]
            for row in kurzor.fetchall()
            if row[0] is not None
        }

        # API uporablja kode goriv (npr. 95, dizel, avtoplin-lpg).
        # V tabeli cena pa potrebujemo notranji id_goriva.
        kurzor.execute("""
            SELECT koda, id_goriva
            FROM vrsta_goriva;
        """)

        goriva_po_kodi = {
            str(row[0]).strip().lower(): row[1]
            for row in kurzor.fetchall()
            if row[0] is not None
        }

        # Zapis vstavimo samo, ce za isto crpalko, gorivo
        # in datum se ne obstaja.
        sql_ukaz = """
            INSERT INTO cena (
                id_crpalke,
                id_goriva,
                vrednost,
                valuta,
                datum_zajema
            )
            SELECT %s, %s, %s, 'EUR', %s
            WHERE NOT EXISTS (
                SELECT 1
                FROM cena
                WHERE id_crpalke = %s
                  AND id_goriva = %s
                  AND datum_zajema = %s
            );
        """

        vpisani = 0
        preskoceni = 0
        ze_obstajali = 0

        for z in vsi_novi_zapisi:
            zunanji_id_crpalke = z["zunanji_id_crpalke"]
            koda_goriva = z["koda_goriva"]

            # Ce crpalke ali vrste goriva nasa baza ne pozna,
            # ta zapis preskocimo.
            if (
                zunanji_id_crpalke not in crpalke_po_zunanjem_id
                or koda_goriva not in goriva_po_kodi
            ):
                preskoceni += 1
                continue

            id_crpalke_v_bazi = crpalke_po_zunanjem_id[
                zunanji_id_crpalke
            ]

            id_goriva_v_bazi = goriva_po_kodi[
                koda_goriva
            ]

            kurzor.execute(
                sql_ukaz,
                (
                    id_crpalke_v_bazi,
                    id_goriva_v_bazi,
                    z["vrednost"],
                    TODAY,
                    id_crpalke_v_bazi,
                    id_goriva_v_bazi,
                    TODAY
                )
            )

            if kurzor.rowcount == 1:
                vpisani += 1
            else:
                ze_obstajali += 1

        povezava.commit()

        print("\n--- USPEH! ---")
        print(f"Novo vpisanih cen: {vpisani}")
        print(f"Ze obstajajocih cen: {ze_obstajali}")
        print(f"Preskocenih neznanih zapisov: {preskoceni}")

    except Exception as e:
        print("\n--- NAPAKA PRI VPISU ---")
        print(e)

        if povezava:
            povezava.rollback()

        # Napako posredujemo naprej, da tudi Task Scheduler
        # zazna, da izvajanje ni bilo uspesno.
        raise

    finally:
        if kurzor:
            kurzor.close()

        if povezava:
            povezava.close()


if __name__ == "__main__":
    fetch_and_insert_weekly_prices()
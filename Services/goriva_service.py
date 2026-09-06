from Data.repository import (
    CrpalkaRepo,
    CenaRepo,
    VrstaGorivaRepo,
    RegijaRepo,
    PonudnikRepo,
)


# Aplikacijski nivo za prikaz podatkov na spletni strani.
# Servis klice repozitorije iz podatkovnega nivoja in vrne podatke,
# ki jih predstavitveni nivo (Flask) prikaze uporabniku.
# Tu ni nobenih SQL poizvedb - za to skrbijo repozitoriji.

class GorivaService:
    def __init__(self):
        self.crpalke_repo = CrpalkaRepo()
        self.cene_repo = CenaRepo()
        self.vrste_repo = VrstaGorivaRepo()
        self.regije_repo = RegijaRepo()
        self.ponudniki_repo = PonudnikRepo()

    # --- crpalke ---
    def dobi_crpalko(self, id_crpalke):
        return self.crpalke_repo.vrni_po_id_za_prikaz(id_crpalke)

    def dobi_crpalke(self, id_regije=None, id_ponudnika=None, iskanje=None,
                     omejitev=None, odmik=0) -> list[dict]:
        """Crpalke z neobveznimi filtri. Brez argumentov vrne vse."""
        return self.crpalke_repo.vrni_filtrirane_za_prikaz(
            id_regije=id_regije,
            id_ponudnika=id_ponudnika,
            iskanje=iskanje,
            omejitev=omejitev,
            odmik=odmik,
        )

    def prestej_crpalke(self, id_regije=None, id_ponudnika=None, iskanje=None) -> int:
        """Stevilo crpalk, ki ustrezajo filtrom (za izracun stevila strani)."""
        return self.crpalke_repo.prestej_filtrirane(
            id_regije=id_regije,
            id_ponudnika=id_ponudnika,
            iskanje=iskanje,
        )

    # --- cene ---
    def dobi_cene_za_crpalko(self, id_crpalke):
        return self.cene_repo.vrni_zadnje_cene_za_crpalko(id_crpalke)

    def dobi_cene(self, id_goriva=None, id_regije=None) -> list[dict]:
        """Zadnje cene goriv z neobveznima filtroma."""
        return self.cene_repo.vrni_zadnje_cene_filtrirane(
            id_goriva=id_goriva,
            id_regije=id_regije,
        )

    def dobi_najcenejse(self, id_goriva, id_regije=None) -> list[dict]:
        """Najcenejse crpalke za izbrano vrsto goriva (po zelji omejeno na regijo)."""
        return self.cene_repo.vrni_najcenejse(
            id_goriva=id_goriva,
            id_regije=id_regije,
        )

    # --- sifranti ---

    def dobi_vrste_goriva(self) -> list[dict]:
        return self.vrste_repo.vrni_vse_za_prikaz()

    # Seznami za spustne menije v obrazcih, urejeni po abecedi.

    def dobi_regije(self) -> list:
        return sorted(self.regije_repo.vrni_vse(), key=lambda r: r.ime)

    def dobi_ponudnike(self) -> list:
        return sorted(self.ponudniki_repo.vrni_vse(), key=lambda p: p.naziv)

    def dobi_vrste_za_izbiro(self) -> list:
        return sorted(self.vrste_repo.vrni_vse(), key=lambda v: v.naziv)

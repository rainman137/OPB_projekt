from flask import Flask, render_template, request

from Services.goriva_service import GorivaService

# Predstavitveni nivo: Flask aplikacija, ki prikazuje podatke uporabniku.
# HTML predloge so v mapi Presentation/templates, staticne datoteke v Presentation/static.
app = Flask(
    __name__,
    template_folder="Presentation/templates",
    static_folder="Presentation/static",
)

# Servis za pridobivanje podatkov (aplikacijski nivo).
service = GorivaService()

# Koliko crpalk prikazemo na eni strani.
NA_STRAN = 30


def v_int(vrednost):
    """Pretvori vrednost iz naslovne vrstice v celo stevilo.

    Prazno polje ali neveljaven vnos pomeni 'brez filtra', torej None.
    """
    if vrednost is None or vrednost == "":
        return None

    try:
        return int(vrednost)
    except (TypeError, ValueError):
        return None


@app.route("/")
def crpalke():
    """Domaca stran s seznamom crpalk, filtri in stranicenjem."""
    iskanje = (request.args.get("q") or "").strip()
    id_regije = v_int(request.args.get("regija"))
    id_ponudnika = v_int(request.args.get("ponudnik"))

    trenutna_stran = v_int(request.args.get("stran_st")) or 1
    if trenutna_stran < 1:
        trenutna_stran = 1

    # Najprej presteje zadetke, da vemo, koliko strani bo skupaj.
    skupno = service.prestej_crpalke(
        id_regije=id_regije,
        id_ponudnika=id_ponudnika,
        iskanje=iskanje,
    )

    skupno_strani = max(1, (skupno + NA_STRAN - 1) // NA_STRAN)

    if trenutna_stran > skupno_strani:
        trenutna_stran = skupno_strani

    seznam = service.dobi_crpalke(
        id_regije=id_regije,
        id_ponudnika=id_ponudnika,
        iskanje=iskanje,
        omejitev=NA_STRAN,
        odmik=(trenutna_stran - 1) * NA_STRAN,
    )

    return render_template(
        "crpalke.html",
        crpalke=seznam,
        regije=service.dobi_regije(),
        ponudniki=service.dobi_ponudnike(),
        iskanje=iskanje,
        izbrana_regija=id_regije,
        izbrani_ponudnik=id_ponudnika,
        trenutna_stran=trenutna_stran,
        skupno_strani=skupno_strani,
        skupno=skupno,
        stran="crpalke",
    )

#Če nekdo obišče /crpalka/57, vzemi 57 in ga shrani v spremenljivko id_crpalke
@app.route("/crpalka/<int:id_crpalke>")
def podrobnosti_crpalke(id_crpalke):
    """Stran s podrobnostmi izbrane crpalke in njenimi cenami."""
    crpalka = service.dobi_crpalko(id_crpalke)                        #dobi podatke o tej crpalki nas pomocnik service 

    if crpalka is None:
        return "Crpalka ne obstaja.", 404

    cene = service.dobi_cene_za_crpalko(id_crpalke)                   #dobi njene zadnje cene

    return render_template(
        "crpalka_podrobnosti.html",
        crpalka=crpalka,
        cene=cene,
        stran="crpalke",
    )

@app.route("/cene")
def cene():
    """Stran z zadnjimi cenami goriv, z moznostjo filtriranja."""
    id_goriva = v_int(request.args.get("gorivo"))
    id_regije = v_int(request.args.get("regija"))

    return render_template(
        "cene.html",
        cene=service.dobi_cene(id_goriva=id_goriva, id_regije=id_regije),
        vrste_goriva=service.dobi_vrste_za_izbiro(),
        regije=service.dobi_regije(),
        izbrano_gorivo=id_goriva,
        izbrana_regija=id_regije,
        stran="cene",
    )


@app.route("/najcenejse")
def najcenejse():
    """Glavna funkcionalnost: kje je izbrano gorivo najcenejse.

    Dokler uporabnik ne izbere vrste goriva, tabele ne prikazemo.
    """
    id_goriva = v_int(request.args.get("gorivo"))
    id_regije = v_int(request.args.get("regija"))

    rezultati = []

    if id_goriva is not None:
        rezultati = service.dobi_najcenejse(
            id_goriva=id_goriva,
            id_regije=id_regije,
        )

    return render_template(
        "najcenejse.html",
        rezultati=rezultati,
        vrste_goriva=service.dobi_vrste_za_izbiro(),
        regije=service.dobi_regije(),
        izbrano_gorivo=id_goriva,
        izbrana_regija=id_regije,
        stran="najcenejse",
    )


@app.route("/vrste_goriva")
def vrste_goriva():
    """Stran s seznamom vrst goriva."""
    return render_template("vrste_goriva.html", vrste_goriva=service.dobi_vrste_goriva(), stran="vrste_goriva")


if __name__ == "__main__":
    # threaded=False, ker repozitoriji uporabljajo eno samo povezavo do baze.
    app.run(host="localhost", port=8080, debug=True, threaded=False)

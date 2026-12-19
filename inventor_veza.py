"""Jedan vijak: šesterokutna glava, prijelaz i stvarno izrezan 3D navoj.

Spremiti uz odabir_vijka.py; CSV datoteke su u podaci. Izlaz: modeli/*.ipt.
Najprije pokrenuti proračun, zatim ovu skriptu na Windowsu s Inventorom.

Dimenzije d, L, P, k, s i b dolaze iz parametri_inventor.csv. Dodatne mjere
glave dolaze iz vijci.csv. c je sredina dopuštenog intervala; dw i r uzimaju
se na kataloškom minimumu. Modelira se osnovni metrički profil s kutom 60°
i zaobljenim dnom, bez proizvodnih odstupanja tolerancijskog razreda 6g.
Gornje skošenje glave je 30°, a vrh ima skošenje 45° veličine P/2: odabrane
modelarske postavke, ne dodatne vrijednosti očitane iz CSV-a.

Izlaz navoja modelira se prijelazom duljine 2P. Spiralni rez počinje ranije,
a rotacijom prijelazne jezgre popunjava se njegov početak. Dubina žlijeba
tako postupno raste od nule do punog profila. To je pojednostavljeni konusni
izlaz, ne simulacija postupka izrade navoja.

API: help.autodesk.com/cloudhelp/2026/ENU/Inventor-API/files/
CoilFeatures_AddByPitchAndHeight.htm, RevolveFeatures_AddFull.htm,
FilletFeatures_AddSimple.htm, ChamferFeatures_AddUsingDistance.htm.
Profil: ISO 68-1; h3=17H/24, r=H/6, H=sqrt(3)*P/2.
Geometrijska referenca: LMT Tools, Profile dimensions for popular threads,
str. 392 (cdn.vargus.com/media/wbtmei4h/lmt-rollsysteme-s376.pdf).
"""

import csv
import math
import os
from pathlib import Path
import sys

mapa = Path(__file__).resolve().parent
ID_SLUCAJA = "S09"
SAMO_PROVJERA_VEZE = False

# Stalne brojčane oznake iz Inventor API-ja: vrsta dokumenta, operacije i mjere.
K_DIO = 12290
K_MM = 11269
K_SPAJANJE = 20481
K_REZANJE = 20482
K_POZITIVNI_SMJER = 20993
K_NEGATIVNI_SMJER = 20994
K_IZOMETRIJA = 10759
K_POTPUNO_OGRANICENO = 51713
K_KRUZNICA = 5124
K_VODORAVNA_MJERA = 19201
K_OKOMITA_MJERA = 19202


def broj(vrijednost):
    vrijednost = float(str(vrijednost).strip().replace(",", "."))
    if not math.isfinite(vrijednost) or vrijednost <= 0:
        raise ValueError("Dimenzije moraju biti pozitivni konačni brojevi.")
    return vrijednost


def ucitaj_csv(putanja):
    with Path(putanja).open(encoding="utf-8-sig", newline="") as datoteka:
        citac = csv.DictReader(datoteka, delimiter=";")
        if not citac.fieldnames:
            raise ValueError(f"{Path(putanja).name}: nedostaje zaglavlje.")
        citac.fieldnames = [n.strip() for n in citac.fieldnames]
        if any(not n for n in citac.fieldnames) or len(set(citac.fieldnames)) != len(citac.fieldnames):
            raise ValueError(f"{Path(putanja).name}: neispravno zaglavlje.")
        retci = []
        for i, redak in enumerate(citac, 2):
            if None in redak:
                raise ValueError(f"{Path(putanja).name}, redak {i}: previše polja.")
            redak = {k: (v or "").strip() for k, v in redak.items()}
            if any(redak.values()):
                retci.append(redak)
    return retci


def ucitaj_parametre(putanja=mapa / "podaci" / "parametri_inventor.csv", id_slucaja=ID_SLUCAJA):
    putanja = Path(putanja)
    retci = ucitaj_csv(putanja)
    odabrani = retci[:1] if id_slucaja is None else [r for r in retci if r.get("id") == id_slucaja]
    if len(odabrani) != 1:
        raise ValueError(f"Za slučaj {id_slucaja} mora postojati točno jedan uspješan odabir.")
    redak = odabrani[0]
    potrebni = {"id", "vijak", "klasa_vijka", "d_mm", "L_mm", "P_mm", "k_mm", "s_mm", "b_mm"}
    if not potrebni.issubset(redak):
        raise ValueError("Neispravno zaglavlje parametri_inventor.csv. Pokreni odabir_vijka.py.")
    p = {n: redak[n] for n in ("id", "vijak", "klasa_vijka")}
    p["klasa_vijka"] = p["klasa_vijka"].replace(",", ".")
    for naziv in ("d_mm", "L_mm", "P_mm", "k_mm", "s_mm", "b_mm"):
        p[naziv] = broj(redak[naziv])
    katalog = [r for r in ucitaj_csv(putanja.parent / "vijci.csv") if broj(r["d_mm"]) == p["d_mm"]]
    if len(katalog) != 1:
        raise ValueError("U vijci.csv nema jedinstvenog retka za odabrani promjer.")
    v = katalog[0]
    for naziv in ("P_mm", "k_mm", "s_mm"):
        if abs(broj(v[naziv]) - p[naziv]) > 1e-8:
            raise ValueError("CAD parametri i katalog nisu usklađeni. Ponovno pokreni proračun.")
    p["c_mm"] = (broj(v["c_min_mm"]) + broj(v["c_max_mm"])) / 2
    p["dw_mm"] = broj(v["dw_min_mm"])
    p["r_mm"] = broj(v["r_min_mm"])
    stupac_b = "b_do125_mm" if p["L_mm"] <= 125 else "b_125do200_mm" if p["L_mm"] <= 200 else "b_preko200_mm"
    if abs(p["b_mm"] - broj(v[stupac_b])) > 1e-8:
        raise ValueError("Duljina navoja ne odgovara katalogu za odabranu duljinu vijka.")
    duljine = ucitaj_csv(putanja.parent / "duljine_vijaka.csv")
    if not any(broj(r["d_mm"]) == p["d_mm"] and broj(r["L_mm"]) == p["L_mm"] for r in duljine):
        raise ValueError("Odabrana kombinacija promjera i duljine nije u katalogu.")
    if not p["P_mm"] < p["b_mm"] < p["L_mm"] or p["L_mm"] - p["b_mm"] - 4 * p["P_mm"] <= p["r_mm"]:
        raise ValueError("Nema dovoljno mjesta za navoj, njegov izlaz i prijelaz ispod glave.")
    if not p["d_mm"] + 2 * p["r_mm"] <= broj(v["da_max_mm"]) + 1e-8:
        raise ValueError("Zaobljenje ispod glave prelazi dopušteni prijelazni promjer.")
    if not p["d_mm"] + 2 * p["r_mm"] < p["dw_mm"] <= p["s_mm"]:
        raise ValueError("Neispravne dimenzije dosjedne plohe glave.")
    visina_skos = (p["s_mm"] / math.sqrt(3) - p["s_mm"] / 2) / math.sqrt(3)
    if p["k_mm"] - p["c_mm"] - visina_skos < broj(v["kw_min_mm"]) - 1e-8:
        raise ValueError("Skošenje bi previše smanjilo visinu šesterokuta.")
    if p["d_mm"] / 2 <= 17 * math.sqrt(3) * p["P_mm"] / 48:
        raise ValueError("Korak je prevelik za zadani promjer: nestala bi jezgra vijka.")
    return p


def vrhovi_sesterokuta(sirina_mm):
    R = sirina_mm / math.sqrt(3)
    return [(R * math.cos(i * math.pi / 3), R * math.sin(i * math.pi / 3)) for i in range(6)]


def geometrija_navoja(p):
    """Točke reznog profila u ravnini (radijus, z), u milimetrima."""
    P = p["P_mm"]
    H = math.sqrt(3) * P / 2
    r = H / 6
    R = p["d_mm"] / 2
    dubina_V = 7 * H / 8
    izlaz = P / 20
    pola_sirine = 7 * P / 16 + izlaz / math.sqrt(3)
    # Početni presjek reza je prije izlaza; njegov se nagli završetak popuni.
    z = p["L_mm"] - p["b_mm"] - 4 * P + pola_sirine
    centar_r = R - dubina_V + 2 * r
    return {
        "H": H, "r": r, "dubina": dubina_V - r, "centar": (centar_r, z),
        "donja": (centar_r - r / 2, z - math.sqrt(3) * r / 2),
        "dno": (centar_r - r, z),
        "gornja": (centar_r - r / 2, z + math.sqrt(3) * r / 2),
        "vanjska_donja": (R + izlaz, z - pola_sirine),
        "vanjska_gornja": (R + izlaz, z + pola_sirine),
    }


def geometrija_izlaza(p):
    """Prijelazna jezgra u ravnini (radijus, z), u milimetrima.

    Nakon spiralnog reza vraća materijal u početni dio žlijeba. Na izlazu
    njezin polumjer pada s d/2 na polumjer jezgre navoja kroz duljinu 2P.
    Unutarnji rub profila leži unutar postojeće jezgre, radi sigurnog spoja.
    Mali višak izvana uklanja se u sljedećem koraku. Time izbjegavamo spajanje
    po potpuno podudarnim plohama; završni vanjski promjer ostaje točno d.
    """
    R = p["d_mm"] / 2
    R_jezgre = R - geometrija_navoja(p)["dubina"]
    kraj = p["L_mm"] - p["b_mm"]
    pocetak = kraj - 2 * p["P_mm"]
    dopuna = pocetak - 2 * p["P_mm"]
    visak = p["P_mm"] / 10
    vrh_konusa = pocetak - visak * 2 * p["P_mm"] / (R - R_jezgre)
    return [(R_jezgre / 2, dopuna), (R + visak, dopuna), (R + visak, vrh_konusa),
            (R_jezgre, kraj), (R_jezgre / 2, kraj)]


def geometrija_obrezivanja(p):
    """Prstenasti profil koji uklanja samo privremeni višak izvan promjera d."""
    R = p["d_mm"] / 2
    visak = p["P_mm"] / 10
    gore = p["L_mm"] - p["b_mm"] + visak
    dolje = p["L_mm"] - p["b_mm"] - 4 * p["P_mm"] - visak
    return [(R, dolje), (R + 2 * visak, dolje),
            (R + 2 * visak, gore), (R, gore)]


def povezi_inventor():
    if os.name != "nt":
        raise RuntimeError("Pokreni na Windows računalu s instaliranim Inventorom.")
    try:
        import win32com.client
    except ImportError as greska:
        raise RuntimeError(f'Nedostaje pywin32. U terminalu pokreni: "{sys.executable}" -m pip install pywin32') from greska
    app = win32com.client.gencache.EnsureDispatch("Inventor.Application")
    app.Visible = True
    return app, win32com.client.CastTo


def jedinstvena_putanja(p, direktorij):
    direktorij = Path(direktorij)
    direktorij.mkdir(parents=True, exist_ok=True)
    oznaka = "".join(c if c.isalnum() or c in "-_" else "_" for c in p["id"])
    ime = f"{oznaka}_M{p['d_mm']:g}x{p['L_mm']:g}_3D"
    putanja = direktorij / (ime + ".ipt")
    broj_kopije = 2
    while putanja.exists():
        putanja = direktorij / f"{ime}_{broj_kopije}.ipt"
        broj_kopije += 1
    return putanja.resolve()


def fiksiraj_tocku(skica, tocka):
    if tocka.ConstraintStatus != K_POTPUNO_OGRANICENO:
        skica.GeometricConstraints.AddGround(tocka)


def kruznica(skica, tg, promjer_mm, izraz):
    krug = skica.SketchCircles.AddByCenterRadius(tg.CreatePoint2d(0, 0), promjer_mm / 20)
    fiksiraj_tocku(skica, krug.CenterSketchPoint)
    dim = skica.DimensionConstraints.AddRadius(krug, tg.CreatePoint2d(promjer_mm / 10, promjer_mm / 20), False)
    dim.Parameter.Expression = izraz
    return krug


def izvuci(definicija, skica, udaljenost, smjer, ime):
    postavke = definicija.Features.ExtrudeFeatures.CreateExtrudeDefinition(skica.Profiles.AddForSolid(), K_SPAJANJE)
    postavke.SetDistanceExtent(udaljenost, smjer)
    znacajka = definicija.Features.ExtrudeFeatures.Add(postavke)
    znacajka.Name = ime
    skica.Visible = False
    return znacajka


def dodaj_sesterokut(skica, tg, sirina_mm):
    krug = kruznica(skica, tg, 2 * sirina_mm / math.sqrt(3), "s_glave / konst_sqrt3")
    krug.Construction = True
    tocke = [skica.SketchPoints.Add(tg.CreatePoint2d(x / 10, y / 10), False)
             for x, y in vrhovi_sesterokuta(sirina_mm)]
    stranice = [skica.SketchLines.AddByTwoPoints(tocke[i], tocke[(i + 1) % 6]) for i in range(6)]
    for tocka in tocke:
        skica.GeometricConstraints.AddCoincident(tocka, krug)
    for stranica in stranice[1:]:
        skica.GeometricConstraints.AddEqualLength(stranice[0], stranica)
    skica.GeometricConstraints.AddHorizontalAlign(krug.CenterSketchPoint, tocke[0])


def rz(skica, tg, radijus_mm, z_mm):
    return skica.ModelToSketchSpace(tg.CreatePoint(radijus_mm / 10, 0, z_mm / 10))


def podloga_rz(definicija, tg, ime):
    skica = definicija.Sketches.Add(definicija.WorkPlanes.Item(2))
    skica.Name = ime
    ish = skica.SketchPoints.Add(rz(skica, tg, 0, 0), False)
    fiksiraj_tocku(skica, ish)
    return skica, ish


def dimenzioniraj_rz(skica, tg, ish, tocka, r_mm, z_mm, r_izraz, z_izraz):
    # ModelToSketchSpace rješava i okrenutu orijentaciju izvorne XZ ravnine.
    r_os = rz(skica, tg, 1, 0)
    z_os = rz(skica, tg, 0, 1)
    vodoravna_je_r = abs(r_os.X) > abs(z_os.X)
    parovi = [(K_VODORAVNA_MJERA, vodoravna_je_r), (K_OKOMITA_MJERA, not vodoravna_je_r)]
    for smjer, koristi_r in parovi:
        vrijednost, izraz = (r_mm, r_izraz) if koristi_r else (z_mm, z_izraz)
        if abs(vrijednost) < 1e-10:
            raise ValueError("Profil s nultom koordinatom traži drukčiju vezu skice.")
        dim = skica.DimensionConstraints.AddTwoPointDistance(
            ish, tocka, smjer, tg.CreatePoint2d(tocka.Geometry.X + .3, tocka.Geometry.Y + .3), False)
        dim.Parameter.Expression = izraz if vrijednost > 0 else f"-({izraz})"


def os_skice(skica, tg, ish):
    kraj = skica.SketchPoints.Add(rz(skica, tg, 0, 10), False)
    linija = skica.SketchLines.AddByTwoPoints(ish, kraj)
    linija.Construction = True
    if abs(kraj.Geometry.X) > abs(kraj.Geometry.Y):
        skica.GeometricConstraints.AddHorizontal(linija)
        smjer = K_VODORAVNA_MJERA
    else:
        skica.GeometricConstraints.AddVertical(linija)
        smjer = K_OKOMITA_MJERA
    dim = skica.DimensionConstraints.AddTwoPointDistance(ish, kraj, smjer, tg.CreatePoint2d(.3, .3), False)
    dim.Parameter.Expression = "10 mm"
    return linija


def rotiraj_profil(definicija, tg, ime, vrhovi, izrazi, operacija):
    """Zatvoren profil rotira za 360° oko osi vijka i spoji ga ili izreže."""
    skica, ish = podloga_rz(definicija, tg, "Profil_" + ime)
    tocke = [skica.SketchPoints.Add(rz(skica, tg, x, z), False) for x, z in vrhovi]
    for i in range(len(tocke)):
        skica.SketchLines.AddByTwoPoints(tocke[i], tocke[(i + 1) % len(tocke)])
    for tocka, (x, z), (ix, iz) in zip(tocke, vrhovi, izrazi):
        dimenzioniraj_rz(skica, tg, ish, tocka, x, z, ix, iz)
    os = os_skice(skica, tg, ish)
    profil = skica.Profiles.AddForSolid()
    znacajka = definicija.Features.RevolveFeatures.AddFull(profil, os, operacija)
    znacajka.Name = ime
    skica.Visible = False
    return znacajka


def skosenje_glave(definicija, tg, p):
    R = p["s_mm"] / math.sqrt(3) + p["P_mm"]
    r = p["s_mm"] / 2
    k = p["k_mm"]
    vrhovi = [(r, -k), (R, -k), (R, -k + (R - r) / math.sqrt(3))]
    izrazi = [("s_glave / 2", "-k_glave"), ("R_reza_glave", "-k_glave"),
              ("R_reza_glave", "-k_glave + (R_reza_glave - s_glave / 2) / konst_sqrt3")]
    return rotiraj_profil(definicija, tg, "Stozasto_skosenje_glave_30deg", vrhovi, izrazi, K_REZANJE)


def dodaj_izlaz_navoja(definicija, tg, p):
    """Popuni početak spiralnog reza i postupno ga otvori prema punom navoju."""
    izrazi = [("R_jezgre / 2", "z_dopune"), ("d_vijka / 2 + visak_dopune", "z_dopune"),
              ("d_vijka / 2 + visak_dopune", "z_vrha_konusa"), ("R_jezgre", "z_punog_navoja"),
              ("R_jezgre / 2", "z_punog_navoja")]
    rotiraj_profil(definicija, tg, "Postupni_izlaz_navoja", geometrija_izlaza(p), izrazi, K_SPAJANJE)
    # Vraćanje točnog vanjskog promjera nakon dodavanja prijelazne jezgre.
    izrazi_oboda = [("d_vijka / 2", "z_obrezivanja_dolje"),
                    ("d_vijka / 2 + 2 * visak_dopune", "z_obrezivanja_dolje"),
                    ("d_vijka / 2 + 2 * visak_dopune", "z_obrezivanja_gore"),
                    ("d_vijka / 2", "z_obrezivanja_gore")]
    return rotiraj_profil(definicija, tg, "Obod_izlaza_navoja",
                          geometrija_obrezivanja(p), izrazi_oboda, K_REZANJE)


def kruzni_rub(definicija, z_mm, radijus_mm):
    for rub in definicija.SurfaceBodies.Item(1).Edges:
        if rub.GeometryType == K_KRUZNICA:
            krug = rub.Geometry
            if abs(krug.Center.Z * 10 - z_mm) < 1e-5 and abs(krug.Radius * 10 - radijus_mm) < 1e-5:
                return rub
    raise RuntimeError(f"Nije pronađen kružni rub na z={z_mm:g} mm.")


def dodaj_3d_navoj(definicija, tg, p):
    g = geometrija_navoja(p)
    skica, ish = podloga_rz(definicija, tg, "Profil_3D_navoja")
    luk = skica.SketchArcs.AddByThreePoints(rz(skica, tg, *g["donja"]),
                                         rz(skica, tg, *g["dno"]), rz(skica, tg, *g["gornja"]))
    vanjska_d = skica.SketchPoints.Add(rz(skica, tg, *g["vanjska_donja"]), False)
    vanjska_g = skica.SketchPoints.Add(rz(skica, tg, *g["vanjska_gornja"]), False)
    donja_linija = skica.SketchLines.AddByTwoPoints(luk.StartSketchPoint, vanjska_d)
    skica.SketchLines.AddByTwoPoints(vanjska_d, vanjska_g)
    gornja_linija = skica.SketchLines.AddByTwoPoints(vanjska_g, luk.EndSketchPoint)
    skica.GeometricConstraints.AddTangent(donja_linija, luk)
    skica.GeometricConstraints.AddTangent(gornja_linija, luk)
    dimenzioniraj_rz(skica, tg, ish, luk.CenterSketchPoint, *g["centar"],
                     "d_vijka / 2 - dubina_V + 2 * r_dna", "z_profila")
    dimenzioniraj_rz(skica, tg, ish, vanjska_d, *g["vanjska_donja"],
                     "d_vijka / 2 + izlaz_rezaca", "z_profila - pola_profila")
    dimenzioniraj_rz(skica, tg, ish, vanjska_g, *g["vanjska_gornja"],
                     "d_vijka / 2 + izlaz_rezaca", "z_profila + pola_profila")
    dim = skica.DimensionConstraints.AddRadius(luk, tg.CreatePoint2d(.3, .3), False)
    dim.Parameter.Expression = "r_dna"
    os = os_skice(skica, tg, ish)
    profil = skica.Profiles.AddForSolid()
    znacajka = definicija.Features.CoilFeatures.AddByPitchAndHeight(
        profil, os, "P_navoja", "visina_reza", K_REZANJE, False, False)
    znacajka.Name = "Stvarni_3D_navoj"
    skica.Visible = False
    return znacajka


def izradi_vijak(app, p, direktorij=mapa / "modeli", pretvori_tip=None):
    faza = "novi dokument"
    try:
        dokument = app.Documents.Add(K_DIO, app.FileManager.GetTemplateFile(K_DIO), True)
        if pretvori_tip is not None:
            dokument = pretvori_tip(dokument, "PartDocument")
        dokument.UnitsOfMeasure.LengthUnits = K_MM
        definicija = dokument.ComponentDefinition
        parametri = definicija.Parameters.UserParameters
        nazivi = {"d_vijka": "d_mm", "L_vijka": "L_mm", "P_navoja": "P_mm",
                  "k_glave": "k_mm", "s_glave": "s_mm", "b_navoja": "b_mm",
                  "c_dosjeda": "c_mm", "d_dosjeda": "dw_mm", "r_prijelaza": "r_mm"}
        for naziv, stupac in nazivi.items():
            parametri.AddByValue(naziv, p[stupac] / 10, "mm")
        parametri.AddByValue("konst_sqrt3", math.sqrt(3), "ul")
        izrazi = {"H_profila": "konst_sqrt3 * P_navoja / 2", "r_dna": "H_profila / 6",
                  "dubina_V": "7 * H_profila / 8", "izlaz_rezaca": "P_navoja / 20",
                  "pola_profila": "7 * P_navoja / 16 + izlaz_rezaca / konst_sqrt3",
                  "R_jezgre": "d_vijka / 2 - dubina_V + r_dna",
                  "u_izlaza": "2 * P_navoja",
                  "z_punog_navoja": "L_vijka - b_navoja",
                  "z_izlaza": "z_punog_navoja - u_izlaza",
                  "z_dopune": "z_izlaza - 2 * P_navoja",
                  "visak_dopune": "P_navoja / 10",
                  "z_vrha_konusa": "z_izlaza - visak_dopune * u_izlaza / (dubina_V - r_dna)",
                  "z_obrezivanja_dolje": "z_dopune - visak_dopune",
                  "z_obrezivanja_gore": "z_punog_navoja + visak_dopune",
                  "z_profila": "z_dopune + pola_profila",
                  "visina_reza": "b_navoja + u_izlaza + 2 * P_navoja",
                  "R_reza_glave": "s_glave / konst_sqrt3 + P_navoja", "a_vrha": "P_navoja / 2"}
        for naziv, izraz in izrazi.items():
            parametri.AddByExpression(naziv, izraz, "mm")
        tg = app.TransientGeometry
        faza = "tijelo vijka"
        print("Izrađujem tijelo vijka...")
        skica = definicija.Sketches.Add(definicija.WorkPlanes.Item(3))
        kruznica(skica, tg, p["d_mm"], "d_vijka / 2")
        izvuci(definicija, skica, "L_vijka", K_POZITIVNI_SMJER, "Tijelo_vijka")
        faza = "dosjedna ploha i šesterokutna glava"
        print("Izrađujem glavu i dosjednu plohu...")
        dosjed = definicija.Sketches.Add(definicija.WorkPlanes.Item(3))
        kruznica(dosjed, tg, p["dw_mm"], "d_dosjeda / 2")
        izvuci(definicija, dosjed, "c_dosjeda", K_NEGATIVNI_SMJER, "Dosjedna_ploha")
        ravnina = definicija.WorkPlanes.AddByPlaneAndOffset(definicija.WorkPlanes.Item(3), "-c_dosjeda")
        ravnina.Visible = False
        glava = definicija.Sketches.Add(ravnina)
        dodaj_sesterokut(glava, tg, p["s_mm"])
        izvuci(definicija, glava, "k_glave - c_dosjeda", K_NEGATIVNI_SMJER, "Sesterokutna_glava")
        faza = "skošenje glave"
        skosenje_glave(definicija, tg, p)
        faza = "zaobljenje ispod glave"
        rubovi = app.TransientObjects.CreateEdgeCollection()
        rubovi.Add(kruzni_rub(definicija, 0, p["d_mm"] / 2))
        zaobljenje = definicija.Features.FilletFeatures.AddSimple(rubovi, "r_prijelaza", False, False, False)
        zaobljenje.Name = "Prijelaz_ispod_glave"
        faza = "skošenje vrha"
        rubovi = app.TransientObjects.CreateEdgeCollection()
        rubovi.Add(kruzni_rub(definicija, p["L_mm"], p["d_mm"] / 2))
        skosenje = definicija.Features.ChamferFeatures.AddUsingDistance(rubovi, "a_vrha", False)
        skosenje.Name = "Skosenje_vrha_45deg"
        if not dokument.Update2(False):
            raise RuntimeError("Inventor nije uspješno ažurirao tijelo i glavu.")
        faza = "spiralno izrezivanje 3D navoja"
        print("Izrađujem stvarni 3D navoj...")
        volumen_prije = definicija.MassProperties.Volume
        dodaj_3d_navoj(definicija, tg, p)
        if not dokument.Update2(False):
            raise RuntimeError("Inventor nije uspješno izradio 3D navoj.")
        volumen_reza = definicija.MassProperties.Volume
        if volumen_reza >= volumen_prije - 1e-10:
            raise RuntimeError("Navoj nije uklonio materijal; model nije dovršen.")
        faza = "postupni izlaz navoja"
        print("Izrađujem postupni prijelaz iz tijela u navoj...")
        dodaj_izlaz_navoja(definicija, tg, p)
        if not dokument.Update2(False):
            raise RuntimeError("Inventor nije uspješno izradio izlaz navoja.")
        if definicija.SurfaceBodies.Count != 1 or not definicija.SurfaceBodies.Item(1).IsSolid:
            raise RuntimeError("Rezultat mora biti jedno povezano čvrsto tijelo.")
        volumen_gotovog = definicija.MassProperties.Volume
        if not volumen_reza + 1e-10 < volumen_gotovog < volumen_prije - 1e-10:
            raise RuntimeError("Izlaz navoja nije pravilno dopunio početak reza.")
        faza = "spremanje IPT datoteke"
        kamera = app.ActiveView.Camera
        kamera.ViewOrientationType = K_IZOMETRIJA
        kamera.Apply()
        app.ActiveView.Fit()
        putanja = jedinstvena_putanja(p, direktorij)
        dokument.SaveAs(str(putanja), False)
        if not putanja.is_file():
            raise RuntimeError("Inventor nije spremio očekivanu IPT datoteku.")
        return putanja
    except Exception as greska:
        raise RuntimeError(f"Izrada je zaustavljena na koraku '{faza}': {greska}") from greska


def main():
    p = None if SAMO_PROVJERA_VEZE else ucitaj_parametre()
    app, pretvori_tip = povezi_inventor()
    print("Veza s Inventorom je uspostavljena.")
    if SAMO_PROVJERA_VEZE:
        return
    putanja = izradi_vijak(app, p, pretvori_tip=pretvori_tip)
    print(f"Izrađen vijak {p['vijak']}, P={p['P_mm']:g} mm, b={p['b_mm']:g} mm.")
    print("Navoj je izrezana geometrija, s osnovnim metričkim profilom.")
    print("Spremljeno:", putanja)


if __name__ == "__main__":
    try:
        main()
    except Exception as greska:
        raise SystemExit(f"GREŠKA ({type(greska).__name__}): {greska}")

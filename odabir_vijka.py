"""Odabir najmanjeg odgovarajućeg vijka za sve retke u slucajevi.csv.

Spremiti u korijen repozitorija, uz postojeću mapu podaci.
Pokretanje: python odabir_vijka.py
"""

import csv
from decimal import Decimal, InvalidOperation
import math
from pathlib import Path

mapa = Path(__file__).resolve().parent
mapa_podataka = mapa / "podaci"
udio_prednaprezanja = 0.50
K = 0.20
S_min = 1.5


def broj(vrijednost):
    vrijednost = float(str(vrijednost).strip().replace(",", "."))
    if not math.isfinite(vrijednost):
        raise ValueError("Broj mora biti konačan; NaN i beskonačnost nisu dopušteni.")
    return vrijednost


def normaliziraj_klasu(vrijednost):
    """Zapisi 8,8 i 8,80 prepoznaju se kao ista klasa 8.8."""
    vrijednost = str(vrijednost).strip().replace(",", ".")
    try:
        return f"{broj(vrijednost):g}"
    except ValueError:
        return vrijednost


def ucitaj_csv(naziv, direktorij=mapa_podataka):
    with (Path(direktorij) / naziv).open(encoding="utf-8-sig", newline="") as datoteka:
        citac = csv.DictReader(datoteka, delimiter=";")
        if citac.fieldnames is None:
            raise ValueError(f"Datoteka {naziv} nema zaglavlje.")
        citac.fieldnames = [naziv.strip() for naziv in citac.fieldnames]
        if any(not naziv for naziv in citac.fieldnames) or len(set(citac.fieldnames)) != len(citac.fieldnames):
            raise ValueError(f"{naziv}: nazivi stupaca moraju biti popunjeni i različiti.")
        retci = []
        for i, redak in enumerate(citac, 2):
            if None in redak:
                raise ValueError(f"{naziv}, redak {i}: previše polja; koristi razdjelnik ;.")
            redak = {kljuc: (vrijednost or "").strip() for kljuc, vrijednost in redak.items()}
            for stupac in ("klasa_vijka", "klasa_matice", "klasa"):
                if redak.get(stupac):
                    redak[stupac] = normaliziraj_klasu(redak[stupac])
            if any(redak.values()):
                retci.append(redak)
    return retci


def ucitaj_tablice(direktorij=mapa_podataka):
    potrebni = {
        "vijci.csv": ["d_mm", "P_mm", "As_mm2", "s_mm", "k_mm",
                      "b_do125_mm", "b_125do200_mm", "b_preko200_mm"],
        "duljine_vijaka.csv": ["d_mm", "L_mm", "L_min_mm", "lg_max_mm"],
        "klase_vijaka.csv": ["klasa_vijka", "d_min_mm", "d_max_mm",
                             "R_proracun_MPa", "tip_R_proracun"],
        "matice.csv": ["d_mm", "P_mm", "m_max_mm"],
        "podloske.csv": ["tip", "d_mm", "h_mm"],
        "kombinacije.csv": ["klasa_vijka", "klasa_matice", "tip_podloske"],
    }
    tablice = {}
    for naziv, stupci in potrebni.items():
        retci = ucitaj_csv(naziv, direktorij)
        if not retci:
            raise ValueError(f"Tablica {naziv} je prazna.")
        nedostaju = set(stupci) - set(retci[0])
        if nedostaju:
            raise ValueError(f"{naziv}: nedostaju stupci {', '.join(sorted(nedostaju))}.")
        for i, redak in enumerate(retci, 2):
            for stupac in stupci:
                if not redak[stupac]:
                    raise ValueError(f"{naziv}, redak {i}: prazan podatak {stupac}.")
                if stupac.endswith(("_mm", "_MPa")) or stupac == "As_mm2":
                    vrijednost = broj(redak[stupac])
                    if vrijednost < 0 or (vrijednost == 0 and stupac != "lg_max_mm"):
                        raise ValueError(f"{naziv}, redak {i}: neispravan podatak {stupac}.")
        tablice[naziv] = retci
    return tablice


def pronadi_redak(tablica, **uvjeti):
    for redak in tablica:
        odgovara = True
        for stupac, trazeno in uvjeti.items():
            if stupac.endswith("_mm"):
                jednako = broj(redak[stupac]) == broj(trazeno)
            else:
                jednako = redak[stupac].strip() == str(trazeno).strip()
            if not jednako:
                odgovara = False
                break
        if odgovara:
            return redak
    return None


def ulaz(redak, *nazivi, zadano=None):
    for naziv in nazivi:
        if redak.get(naziv, "").strip():
            return redak[naziv]
    if zadano is not None:
        return zadano
    raise ValueError("Nedostaje ulazni podatak: " + " / ".join(nazivi))


def odaberi_vijak(F_A, t1, t2, klasa_vijka, sigurnost=S_min, tablice=None):
    F_A, t1, t2, sigurnost = [broj(v) for v in (F_A, t1, t2, sigurnost)]
    if F_A < 0 or t1 <= 0 or t2 <= 0 or sigurnost < 1:
        raise ValueError("Sila mora biti nenegativna, debljine pozitivne, a sigurnost barem 1.")
    if not 0 < broj(udio_prednaprezanja) < 1 or broj(K) <= 0:
        raise ValueError("Udio prednaprezanja mora biti između 0 i 1, a K pozitivan.")
    klasa_vijka = normaliziraj_klasu(klasa_vijka)
    if tablice is None:
        tablice = ucitaj_tablice()

    kombinacija = pronadi_redak(tablice["kombinacije.csv"], klasa_vijka=klasa_vijka)
    if kombinacija is None:
        raise ValueError("Nepoznata klasa vijka: " + klasa_vijka)

    postoje_podaci = False
    prolazi_naprezanje = False
    for vijak in sorted(tablice["vijci.csv"], key=lambda redak: broj(redak["d_mm"])):
        d = broj(vijak["d_mm"])
        svojstva = next((redak for redak in tablice["klase_vijaka.csv"]
                         if redak["klasa_vijka"] == klasa_vijka
                         and broj(redak["d_min_mm"]) <= d <= broj(redak["d_max_mm"])), None)
        matica = pronadi_redak(tablice["matice.csv"], d_mm=d)
        podloska = pronadi_redak(tablice["podloske.csv"], d_mm=d,
                                 tip=kombinacija["tip_podloske"])
        if svojstva is None or matica is None or podloska is None:
            continue
        if broj(matica["P_mm"]) != broj(vijak["P_mm"]):
            continue
        postoje_podaci = True

        A_s = broj(vijak["As_mm2"])
        P = broj(vijak["P_mm"])
        R = broj(svojstva["R_proracun_MPa"])
        h = broj(podloska["h_mm"])
        m = broj(matica["m_max_mm"])

        # Pojednostavljen model iz referentnog primjera II. kontrolne točke.
        F_V = udio_prednaprezanja * R * A_s
        sigma = (F_V + F_A) / A_s
        sigma_dop = R / sigurnost
        M_A = K * F_V * d / 1000
        S = R / sigma
        if sigma > sigma_dop + 1e-9:
            continue
        prolazi_naprezanje = True

        l_k = t1 + t2 + h
        potrebna_duljina = l_k + m + 2 * P
        for duljina in sorted(tablice["duljine_vijaka.csv"], key=lambda redak: broj(redak["L_mm"])):
            if broj(duljina["d_mm"]) != d:
                continue
            # Mala tolerancija uklanja samo pogrešku zapisa decimalnih brojeva.
            if broj(duljina["L_min_mm"]) + 1e-9 < potrebna_duljina:
                continue
            if broj(duljina["lg_max_mm"]) > l_k + 1e-9:
                continue

            L = broj(duljina["L_mm"])
            stupac_b = "b_do125_mm" if L <= 125 else "b_125do200_mm" if L <= 200 else "b_preko200_mm"
            b = broj(vijak[stupac_b])
            if b >= L:
                continue
            return {
                "status": "ZADOVOLJAVA", "razlog": "", "vijak": f"M{d:g} x {L:g}",
                "d_odabran_mm": d, "L_odabran_mm": L, "P_mm": P,
                "k_mm": broj(vijak["k_mm"]), "s_mm": broj(vijak["s_mm"]), "b_mm": b,
                "F_A_N": F_A, "t1_mm": t1, "t2_mm": t2, "S_min": sigurnost,
                "F_V_N": round(F_V, 2), "sigma_MPa": round(sigma, 2),
                "sigma_dop_MPa": round(sigma_dop, 2), "M_A_Nm": round(M_A, 2),
                "S": round(S, 3), "R_proracun_MPa": R,
                "tip_R_proracun": svojstva["tip_R_proracun"],
                "klasa_matice": kombinacija["klasa_matice"],
                "tip_podloske": kombinacija["tip_podloske"],
                "l_k_mm": round(l_k, 6), "L_potrebna_mm": round(potrebna_duljina, 6),
            }

    if not postoje_podaci:
        razlog = "Za tu klasu i dostupne promjere nema svih potrebnih kataloških podataka."
    elif not prolazi_naprezanje:
        razlog = "Nijedan dostupni promjer ne zadovoljava provjeru naprezanja."
    else:
        razlog = "Nije dostupna duljina koja zadovoljava duljinu spoja i položaj navoja."
    return {"status": "NEMA ODGOVARAJUCEG VIJKA", "razlog": razlog}


def zapisi_csv(putanja, stupci, retci):
    tekstualni = {"id", "vijak", "tip", "norma", "tip_podloske", "tip_granice_nom",
                  "tip_R_proracun", "materijal_1", "materijal_2", "status", "razlog"}
    zapisi = []
    for redak in retci:
        zapis = {}
        for stupac in stupci:
            vrijednost = redak.get(stupac, "")
            if vrijednost is None:
                vrijednost = ""
            elif stupac in ("klasa_vijka", "klasa_matice", "klasa") and vrijednost != "":
                vrijednost = normaliziraj_klasu(vrijednost).replace(".", ",")
            elif stupac not in tekstualni and vrijednost != "":
                try:
                    decimalni = Decimal(str(vrijednost).replace(",", "."))
                    if decimalni.is_finite():
                        mjesta = max(2, -decimalni.as_tuple().exponent)
                        vrijednost = format(decimalni, f".{mjesta}f").replace(".", ",")
                except InvalidOperation:
                    pass
            zapis[stupac] = vrijednost
        zapisi.append(zapis)
    Path(putanja).parent.mkdir(parents=True, exist_ok=True)
    with Path(putanja).open("w", encoding="utf-8-sig", newline="") as datoteka:
        pisac = csv.DictWriter(datoteka, fieldnames=stupci, delimiter=";", lineterminator="\r\n")
        pisac.writeheader()
        pisac.writerows(zapisi)


def obradi_slucajeve(direktorij_podataka=mapa_podataka, direktorij_izlaza=mapa_podataka):
    tablice = ucitaj_tablice(direktorij_podataka)
    slucajevi = ucitaj_csv("slucajevi.csv", direktorij_podataka)
    if not slucajevi:
        raise ValueError("slucajevi.csv ne sadrži podatke.")
    direktorij_izlaza = Path(direktorij_izlaza)
    direktorij_izlaza.mkdir(parents=True, exist_ok=True)
    rezultati = []
    parametri = []
    vidjeni_id = set()

    for i, redak in enumerate(slucajevi, 1):
        oznaka = redak.get("id", "").strip() or f"S{i:02d}"
        try:
            if oznaka in vidjeni_id:
                raise ValueError("Ponovljeni id slučaja: " + oznaka)
            vidjeni_id.add(oznaka)
            nazivi_kN = ("sila_kN", "F_A_kN", "FA_kN", "F_kN")
            nazivi_N = ("F_A_N", "FA_N", "F_N", "sila_N", "F_A")
            ima_kN = any(redak.get(n, "").strip() for n in nazivi_kN)
            ima_N = any(redak.get(n, "").strip() for n in nazivi_N)
            if ima_kN and ima_N:
                raise ValueError("Silu navedi ili u N ili u kN, ne u oba stupca.")
            F_A = 1000 * broj(ulaz(redak, *nazivi_kN)) if ima_kN else broj(ulaz(redak, *nazivi_N))
            t1 = broj(ulaz(redak, "debljina_1_mm", "t1_mm", "t1"))
            t2 = broj(ulaz(redak, "debljina_2_mm", "t2_mm", "t2"))
            klasa = normaliziraj_klasu(ulaz(redak, "klasa_vijka", "klasa"))
            sigurnost = broj(ulaz(redak, "faktor_sigurnosti", "S_min", "Smin", zadano=S_min))
            rezultat = odaberi_vijak(F_A, t1, t2, klasa, sigurnost, tablice)
        except (ValueError, KeyError) as greska:
            rezultat = {"status": "GRESKA", "razlog": str(greska)}

        zapis = {**redak, "id": oznaka, **rezultat}
        rezultati.append(zapis)
        if rezultat["status"] == "ZADOVOLJAVA":
            parametri.append({
                "id": oznaka, "vijak": rezultat["vijak"], "klasa_vijka": klasa,
                "d_mm": rezultat["d_odabran_mm"], "L_mm": rezultat["L_odabran_mm"],
                "P_mm": rezultat["P_mm"], "k_mm": rezultat["k_mm"],
                "s_mm": rezultat["s_mm"], "b_mm": rezultat["b_mm"],
            })
        print(f"{oznaka}: {rezultat.get('vijak', '-')} | {rezultat['status']}")

    stupci = list(dict.fromkeys(kljuc for redak in rezultati for kljuc in redak))
    zapisi_csv(direktorij_izlaza / "rezultati.csv", stupci, rezultati)
    zapisi_csv(direktorij_izlaza / "parametri_inventor.csv",
               ["id", "vijak", "klasa_vijka", "d_mm", "L_mm", "P_mm", "k_mm", "s_mm", "b_mm"], parametri)
    broj_gresaka = sum(r["status"] == "GRESKA" for r in rezultati)
    broj_bez_vijka = len(rezultati) - len(parametri) - broj_gresaka
    print(f"\nObrađeno: {len(rezultati)} | zadovoljava: {len(parametri)} | "
          f"bez vijka: {broj_bez_vijka} | greške: {broj_gresaka}")
    print(f"Spremljeno u {direktorij_izlaza.resolve()}: rezultati.csv i parametri_inventor.csv")
    return rezultati


if __name__ == "__main__":
    try:
        obradi_slucajeve()
    except (OSError, ValueError) as greska:
        raise SystemExit(f"GREŠKA: {greska}")

"""Osnovni proračun jednog vijka prema dokumentaciji primjer_M10.md.
"""

import csv
from pathlib import Path


# Ulazni podatci za referentni primjer M10, klasa 8.8.
d = 10                       # mm
klasa_vijka = "8.8"
F_A = 5000                   # N, statička radna sila u osi vijka
t1 = 15                      # mm, debljina prve ploče
t2 = 15                      # mm, debljina druge ploče
S_min = 1.5                  # traženi faktor sigurnosti
udio_prednaprezanja = 0.50    # odabrana postavka primjera
K = 0.20                     # pretpostavljeni faktor momenta

mapa_podataka = Path(__file__).resolve().parent / "podaci"


def ucitaj_csv(naziv):
    """Učitaj retke tablice koja koristi točku sa zarezom kao razdjelnik."""
    with (mapa_podataka / naziv).open(encoding="utf-8-sig", newline="") as datoteka:
        return list(csv.DictReader(datoteka, delimiter=";"))


def pronadi_redak(naziv, uvjeti):
    """Pronađi redak s traženim promjerom, klasom ili tipom podloške."""
    for redak in ucitaj_csv(naziv):
        odgovara = True
        for stupac, vrijednost in uvjeti.items():
            if redak[stupac] != str(vrijednost):
                odgovara = False
                break
        if odgovara:
            return redak
    raise ValueError(f"U tablici {naziv} nema retka za {uvjeti}.")


if F_A < 0 or t1 <= 0 or t2 <= 0 or S_min < 1:
    raise ValueError("Sila mora biti nenegativna, debljine pozitivne, a sigurnost barem 1.")
if not 0 < udio_prednaprezanja < 1 or K <= 0:
    raise ValueError("Udio prednaprezanja mora biti između 0 i 1, a K pozitivan.")

# Dimenzije i svojstva čitaju se iz zasebnih tablica.
vijak = pronadi_redak("vijci.csv", {"d_mm": d})
svojstva = pronadi_redak("klase_vijaka.csv", {"klasa_vijka": klasa_vijka})
matica = pronadi_redak("matice.csv", {"d_mm": d})
kombinacija = pronadi_redak("kombinacije.csv", {"klasa_vijka": klasa_vijka})
podloska = pronadi_redak(
    "podloske.csv", {"d_mm": d, "tip": kombinacija["tip_podloske"]}
)

if not float(svojstva["d_min_mm"]) <= d <= float(svojstva["d_max_mm"]):
    raise ValueError("Odabrana svojstva klase ne vrijede za taj promjer.")

A_s = float(vijak["As_mm2"])              # mm2, vlačna površina presjeka navoja
P = float(vijak["P_mm"])                 # mm, korak navoja
R = float(svojstva["R_proracun_MPa"])     # MPa; za primjer 8.8 to je Rp0,2
h = float(podloska["h_mm"])              # mm, nazivna debljina podloške
m = float(matica["m_max_mm"])            # mm, najveća visina matice

# Četiri osnovna koraka iz referentnog proračuna.
F_V = udio_prednaprezanja * R * A_s
sigma = (F_V + F_A) / A_s                # konzervativna procjena vlačnog naprezanja
M_A = K * F_V * (d / 1000)               # N m; promjer se pretvara u metre
sigma_dop = R / S_min
S = R / sigma

# Odabir najkraće dostupne duljine za zadani promjer.
l_k = t1 + t2 + h
potrebna_duljina = l_k + m + 2 * P       # odabrani izlazak iz matice: barem 2P
L = None
for redak in ucitaj_csv("duljine_vijaka.csv"):
    if float(redak["d_mm"]) != d:
        continue
    if float(redak["L_min_mm"]) < potrebna_duljina:
        continue
    if float(redak["lg_max_mm"]) > l_k:  # matica mora doći iza prijelaza u navoj
        continue
    duljina = float(redak["L_mm"])
    if L is None or duljina < L:
        L = duljina

# Ispis rezultata. Materijal ploča u ovom jednostavnom modelu ne ulazi u račun.
print(f"Referentni proračun: ISO 4014, M{d}, klasa {klasa_vijka}")
print(f"Radna sila: {F_A / 1000:.2f} kN")
print(f"Sila prednaprezanja: {F_V / 1000:.2f} kN")
print(f"Procijenjeno naprezanje: {sigma:.2f} MPa")
print(f"Dopušteno naprezanje: {sigma_dop:.2f} MPa")
print(f"Procijenjeni moment pritezanja: {M_A:.2f} N m")
print(f"Dobiveni faktor sigurnosti: {S:.3f} (traženi: {S_min:g})")
if sigma <= sigma_dop:
    print("Provjera naprezanja: ZADOVOLJAVA")
else:
    print("Provjera naprezanja: NE ZADOVOLJAVA")
if L is None:
    print("Duljina: u katalogu nema odgovarajuće duljine za ovaj slučaj.")
else:
    print(f"Odabrana duljina: {L:g} mm -> M{d} x {L:g}")

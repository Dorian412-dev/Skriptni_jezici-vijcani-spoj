# Tablice za vijčani spoj

Tablice se spremaju odvojeno od budućeg Python programa. Dimenzije se biraju prema promjeru, a mehanička svojstva prema klasi čvrstoće i području promjera. Tako isti M10 može imati klasu 5.6, 5.8, 8.8, 10.9 ili 12.9 bez ponavljanja njegove geometrije u pet redaka.

## Sadržaj

| Datoteka | Sadržaj |
| --- | --- |
| `vijci.csv` | Geometrija ISO 4014 za M8, M10, M12 i M16, s dodatnim mjerama glave i struka. |
| `duljine_vijaka.csv` | 20 odabranih kombinacija promjera i duljine te pripadajuće granične duljine. |
| `matice.csv` | Dimenzije ISO 4032 za ista četiri promjera. Klasa matice odabire se zasebno. |
| `podloske.csv` | ISO 7091, 100 HV; ISO 7089, 200 i 300 HV; WN 7090, 380 HV. |
| `klase_vijaka.csv` | Svojstva klasa 5.6, 5.8, 8.8, 10.9 i 12.9 za projektni raspon M8–M16. |
| `kombinacije.csv` | Odabrana klasa matice i tip podloške za svaku klasu vijka. |
| `slucajevi.csv` | 20 ilustrativnih ulaznih slučajeva za kasniju obradu. Svaki redak je jedan zadatak. |


## Geometrija vijka

Primjenjuju se ISO mjere. DIN 931 je srodna prethodna norma, ali se neke mjere razlikuju: M10 ima širinu glave 17 mm u staroj DIN izvedbi, a 16 mm prema ISO-u. Zato nisu pomiješani DIN i ISO retci s odabrane stranice.

| Stupac | Značenje |
| --- | --- |
| `d_mm` | Nazivni promjer navoja. |
| `P_mm` | Korak navoja. |
| `As_mm2` | Nazivna vlačna površina presjeka navoja za proračun naprezanja. |
| `s_mm`, `s_min_mm` | Nazivna i najmanja širina glave preko ravnih strana. |
| `k_mm`, `k_min_mm`, `k_max_mm` | Nazivna, najmanja i najveća visina glave. |
| `b_do125_mm` | Referentna duljina navoja za L do uključivo 125 mm. |
| `b_125do200_mm`, `b_preko200_mm` | Vrijednosti iz dopunske kataloške tablice za dulje vijke. Trenutačni skup duljina ih ne koristi. |
| `c_min_mm`, `c_max_mm` | Granice visine dosjednog dijela glave. |
| `r_min_mm` | Najmanji polumjer prijelaza između glave i struka. |
| `e_min_mm` | Najmanja mjera glave preko vrhova šesterokuta. |
| `ds_min_mm`, `ds_nom_mm` | Najmanji i nazivni promjer nenavojnog dijela. |
| `dw_min_mm` | Najmanji promjer dosjedne površine glave. |
| `da_max_mm` | Najveći promjer prijelaznog područja ispod glave. |
| `kw_min_mm`, `lf_max_mm` | Dodatne granice geometrije glave, prema slici 2 u ISO 4014:2022. |

Granične dimenzije geometrije vijka preuzete su iz stupaca kvalitete izrade A u ISO 4014:2022. Kvaliteta A/B označava tolerancije izrade i ne znači klasu čvrstoće 8.8 ili 10.9. Za CAD se polazi od nazivnih mjera, a granične služe za provjeru. `e_min` se ne zadaje kao druga neovisna dimenzija uz nazivni `s`, jer je kod idealnog šesterokuta mjera preko vrhova izvedena iz širine preko ravnih strana.

U tablici duljina `L` se mjeri od ispod glave do kraja vijka. `L_min` i `L_max` su granične duljine. Vrijednosti `lg_max = L - b` i `ls_min = lg_max - 5P` opisuju granice nenavojnog dijela i prijelaza prema navoju. Zadržan je ograničen skup standardnih duljina, a ne sve moguće duljine iz norme.

## Matice i podloške

U `matice.csv` oznake `d`, `P`, `s`, `e`, `c`, `da` i `dw` imaju odgovarajuće geometrijsko značenje za maticu. `m_min` i `m_max` su granice visine matice. `mw_min` je najmanja visina dijela za prihvat ključa prema crtežu izvora. Za nominalni odabir duljine vijka koristi se najveća visina matice `m_max`.

U `podloske.csv` `d_mm` označava promjer pripadajućeg vijka. `d1`, `d2` i `h` su unutarnji promjer, vanjski promjer i nazivna debljina podloške. Za ISO podloške postoje i granice dimenzija. Kod WN 7090 preuzete su samo objavljene nazivne mjere. Prazne granice znače da podatak nije preuzet, a ne da je tolerancija nula.

Odabrane kombinacije za početni katalog:

| Klasa vijka | Klasa matice | Podloška |
| --- | --- | --- |
| 5.6 | 6 | ISO 7091, 100 HV |
| 5.8 | 6 | ISO 7091, 100 HV |
| 8.8 | 8 | ISO 7089, 200 HV |
| 10.9 | 10 | ISO 7089, 300 HV |
| 12.9 | 12 | Würth WN 7090, 380 HV |

ISO 7091 obuhvaća 100 HV podloške za niže klase čvrstoće. Ne koristi se kao opća podloška za sve klase. Za 12.9 odabrana je konkretna izvedba WN 7090 koju proizvođač navodi za spoj 12.9/12. Tablica kombinacija služi izboru dijelova. Pojednostavljen proračun još ne provjerava površinski tlak, progib podloške ni nosivost navoja matice.

## Klase čvrstoće i njihova uporaba

Svojstva su preuzeta iz Bossardova pregleda prema ISO 898-1, stranica označena 12. Sve vrijednosti naprezanja su u MPa, odnosno N/mm².

- `Rm_nom` i `Rm_min`: nazivna i minimalna vlačna čvrstoća.
- `granica_nom` i `tip_granice_nom`: nazivna vrijednost povezana s oznakom klase, uz vrstu te granice.
- `ReL_min`: minimalna donja granica tečenja, kada je navedena.
- `Rp02_min`: minimalna konvencionalna granica tečenja pri 0,2 % trajnog istezanja, kada je navedena.
- `Rpf_min_informativno`: informativni podatak za 5.8. Izvor izričito navodi da 420 MPa nije ispitna vrijednost; zato nije prepisan u `Rp02_min` niti je odabran za proračun.
- `Sp`: naprezanje pri dokaznom opterećenju (proof stress).

Za jednostavan budući proračun uveden je projektni stupac `R_proracun`. Kod 5.6 je to `ReL_min`, a kod 8.8, 10.9 i 12.9 `Rp02_min`. Kod 5.8 odabran je `Sp = 380 MPa`, pa se rezultat za tu klasu mora prikazati kao provjera prema dokaznom naprezanju, a ne prema `Rp02`. Taj izbor je konzervativna projektna pretpostavka, a ne dodatno svojstvo koje propisuje norma.

| Klasa | Rm nominalno | Rm minimalno | R za proračun | Osnova R |
| --- | ---: | ---: | ---: | --- |
| 5.6 | 500 | 500 | 300 | ReL minimalno |
| 5.8 | 500 | 520 | 380 | Sp |
| 8.8 | 800 | 800 | 640 | Rp0,2 minimalno |
| 10.9 | 1000 | 1040 | 940 | Rp0,2 minimalno |
| 12.9 | 1200 | 1220 | 1100 | Rp0,2 minimalno |

Za svaki zadatak program će iz klase i promjera dohvatiti pripadajući `R_proracun`. Uz odabrani udio prednaprezanja taj se podatak koristi za `F_V = udio × R_proracun × As`. Za provjeru se uspoređuje naprezanje s `R_proracun / faktor_sigurnosti`, a iz prednaprezanja procjenjuje moment `M_A = K × F_V × d`. Za N·m promjer mora biti u metrima. `Rm` se čuva kao dodatno mehaničko svojstvo i ne zamjenjuje granicu za ovu provjeru.

Za početni primjer ostaju projektne pretpostavke: udio prednaprezanja 0,50, faktor momenta K = 0,20, jedna podloška ispod matice i izlazak kraja vijka iz matice za najmanje 2P. Cijela radna sila uzima se kao konzervativna gornja procjena prirasta sile u vijku. To su postavke jednostavnog modela, ne univerzalne tablične konstante.

## Učitavanje i dodavanje podataka

CSV koristi UTF-8, točku sa zarezom kao razdjelnik i decimalnu točku. Klase poput `5.8` i `10.9` su tekstualne oznake. U Excelu ih treba uvesti kao tekst da se ne pretvore u datume. U `Pregled_tablica.xlsx` već su spremljene kao tekst.

Geometrija vijka i matice povezuje se preko `d_mm`. Podloška se odabire preko para `tip` + `d_mm`, a klasa matice i tip podloške dohvaćaju se iz `kombinacije.csv`. Nova duljina može se dodati novim retkom. Za novi promjer treba dodati geometriju svih dijelova i provjeriti vrijede li svojstva klase u tom području. Posebno se ne smije automatski prenijeti vrijednost 640 MPa za 8.8 na promjere veće od 16 mm.

Materijali ploča u 20 slučajeva samo su oznake S235 i S355. U trenutačnom modelu ploče utječu na duljinu preko svoje debljine. Njihova svojstva ne ulaze u račun naprezanja vijka jer nisu uključeni krutost spoja ni površinski tlak.

Izvori su povezani i opisani u [Reference.md](../dokumentacija/Reference.md). Podatci su provjereni 23.11.2026.

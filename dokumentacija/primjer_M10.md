# Referentni proračun za II. kontrolnu točku

Provjerava se jedan unaprijed zadani vijak **ISO 4014, M10 klase 8.8**. Dvije ploče od čelika S235, svaka debljine 15 mm, spojene su jednom maticom i jednom ravnom podloškom ispod matice. Statička sila $F_A = 5\,000\ \mathrm{N}$ djeluje u osi vijka i nastoji razdvojiti ploče. Traženi faktor sigurnosti je $S_{\min} = 1{,}5$.

Iz [tablica](../podaci/README.md) za M10 očitavamo $d=10\ \mathrm{mm}$, $P=1{,}5\ \mathrm{mm}$, $A_s=58\ \mathrm{mm^2}$, $b=26\ \mathrm{mm}$, $R_{p0,2}=640\ \mathrm{MPa}$, $m_{\max}=8{,}4\ \mathrm{mm}$ i $h=2\ \mathrm{mm}$.

1. **Sila prednaprezanja.** Za ovaj primjer početno vlačno naprezanje zadano je kao 50 % granice tečenja. To je odabrana pretpostavka za primjer, pa se računa jedna ciljna montažna sila:

   $$F_V = 0{,}50\,R_{p0,2}\,A_s = 0{,}50\cdot640\cdot58 = 18\,560\ \mathrm{N}.$$

2. **Naprezanje pri radu.** U jednostavnom modelu opruga dio vanjske sile povećava silu u vijku, a ostatak rasterećuje ploče ([Sandia, pogl. 6][sandia-pdf]). Za gornju procjenu vlačnog naprezanja uzimamo cijelu radnu silu kao prirast sile u vijku. Tako možemo provjeriti vijak bez računanja krutosti spoja:

   $$\sigma = \frac{F_V + F_A}{A_s} = \frac{18\,560+5\,000}{58} = 406{,}21\ \mathrm{MPa}.$$

3. **Provjera sigurnosti.** Dopušteno naprezanje iznosi $\sigma_{\mathrm{dop}}=R_{p0,2}/S_{\min}=426{,}67\ \mathrm{MPa}$. Vijak zadovoljava uvjet naprezanja jer je $406{,}21 < 426{,}67\ \mathrm{MPa}$. Dobiveni faktor je $S=R_{p0,2}/\sigma=1{,}576$.

4. **Procjena momenta pritezanja.** Koristimo bezdimenzijski faktor momenta $K=0{,}20$ kao približnu vrijednost za primjer ([Sandia, pogl. 4, izraz 1 i tablica 4][sandia-pdf]). Promjer uvrštavamo u metrima:

   $$M_A \approx K\,F_V\,d = 0{,}20\cdot18\,560\cdot0{,}010 = 37{,}12\ \mathrm{N\,m}.$$

5. **Duljina vijka.** Debljina ploča i podloške zajedno je $l_k=15+15+2=32\ \mathrm{mm}$. U ovom primjeru predviđen je izlazak kraja vijka iz matice za najmanje $2P=3\ \mathrm{mm}$. Uz najveću visinu matice traži se nazivna duljina barem $32+8{,}4+3=43{,}4\ \mathrm{mm}$. Iz tablice uzimamo **M10 × 45**. Izlazak iz matice iznosi $45-32-8{,}4=4{,}6\ \mathrm{mm}$. Prema [ISO 4014, sl. 1][iso4014], $l_{g,\max}=L-b=45-26=19\ \mathrm{mm}$; dosjed matice na 32 mm nalazi se iza prijelaza u navoj.

**Kontrolne vrijednosti za Python:** M10 × 45, prednaprezanje 18,56 kN, procijenjeni moment 37,12 N·m, naprezanje 406,21 MPa i faktor sigurnosti 1,576. Ako uz isti vijak i iste pretpostavke povećamo silu na 8 kN, naprezanje je 457,93 MPa i uvjet naprezanja više nije zadovoljen.

Ovo je pojednostavljena provjera mirno opterećenog spoja. Debljina ploča utječe na odabir duljine. Njihov materijal bilježi se uz slučaj jer se u ovoj fazi ne računa krutost ploča ni površinski tlak. Procjena momenta ovisi o pretpostavljenom faktoru $K$; proračun ne uključuje uvijanje pri pritezanju ni zamor.

Izvor proračunskoga modela: Brown i sur., [Guideline for Bolted Joint Design and Analysis](https://www.sandia.gov/research/publications/details/guideline-for-bolted-joint-design-and-analysis-version-1-0-2008-01-01/), Sandia National Laboratories, SAND2008-0371. U primjeru je model pojednostavljen za potrebe projekta.

[sandia-pdf]: https://www.athomeprep.com/wp-content/uploads/pdfs/Guideline%20for%20Bolted%20Joint%20Design.pdf
[iso4014]: https://cdn.standards.iteh.ai/samples/72579/81f2b1e966b440d7a25f6734e508ea48/ISO-4014-2022.pdf

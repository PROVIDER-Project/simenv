# Observation manifest and source ranking

Accessed **17 December 2026**. Each retained series was sampled against its
source. Year means calendar year except for Conab. EU means EU27 after
Brexit, subject to the exclusions below. Rates, aggregates and comparisons
are our calculations. Source terms remain separate from the software licence.
The repository contains small factual extracts, no vendor documents.

## Ranked European evidence

Ranking prioritises proximity to a farm purchase and alignment with the
simulated population. Only the purchase indices cover a comparable EU market
at subannual frequency. No observation pairs a model-wide invoice price with
tonnes received. Ireland offers overlapping price and physical benchmarks,
though not for the same farms or exact products.

| Rank and source | Coverage and measurement | Checked sample and appropriate use | Terms |
|---|---|---|---|
| 1. [Eurostat apri_pi_inq](https://ec.europa.eu/eurostat/databrowser/view/apri_pi_inq/default/table?lang=en) · [method](https://ec.europa.eu/eurostat/cache/metadata/en/apri_pi_esms.htm) | EU27_2020 quarterly 2020–23. Nominal input purchase index NI, I20 (2020 = 100). AM206200 compound, 220 cattle excluding calves, 230 pigs, 240 poultry (same AM206 prefix). Weighted prices for farm inputs, no quantity or invoice level. | 2022 Q2 pigs 161.19. Primary trend, cattle broader than dairy. | [Eurostat reuse](https://ec.europa.eu/eurostat/help/copyright-notice), acknowledge source and changes, observe exceptions. |
| 2. [Ireland CSO AJA08](https://data.gov.ie/dataset/aja08-feed-stuff-price-euro-per-tonne) · [input pricing](https://www.cso.ie/en/methods/agriculture/agriculturalpriceindices/methodology-agriculturalpriceindices/) | Annual farmer input prices, EUR/t excluding VAT. 2020–23 codes 017 dairy nuts/cubes 16–18% protein, 022 layers' mash 14–16%, 004 soybean meal. | 2022 EUR 424, 504 and 572. Levels after scaling. Layer price absent in 2023, pig prices missing in 2022. Meal checks ingredient stage. | CSO, CC BY 4.0. |
| 3. AHDB/InterPIG [2020](https://projectblue.blob.core.windows.net/media/Default/Pork/CostOfPigProduction_2020_4568_161121_WEB.pdf#page=11) · [2021](https://projectblue.blob.core.windows.net/media/Default/Pork/Pork%20MI%20files/CostPigProduction2021_221117_WEB.pdf#page=11) · [2022](https://projectblue.blob.core.windows.net/media/Default/Market%20Intelligence/COP/Pork%20cost%20of%20production%20in%20selected%20countries%202022%20data%20tables.pdf#page=2) | Annual compound pig feed cost benchmark, sterling/t. Table 4 average farm feed price, EU participants and Ireland, not sow or finisher only. | 2022 GBP 332.98 and 357.84. Level proxy, cross-country averages and sterling translation can change with sample or FX. No matching 2023 table used. | © AHDB. No blanket open licence assumed. |
| 4. Teagasc National Farm Survey [2021](https://teagasc.ie/wp-content/uploads/2025/05/Dairy-Enterprise-Factsheet-2021.pdf#page=5) · [2022](https://teagasc.ie/wp-content/uploads/media/website/publications/2023/DairyFactsheet2022.pdf#page=5) · [2023](https://teagasc.ie/wp-content/uploads/media/website/publications/2024/National-Farm-Survey-2023.pdf) | Annual Irish dairy farm survey, concentrate use per cow 2020–23. Physical use may include stock changes and different rations. | 1,246 kg/cow in 2022. Closest farm quantity trend, cannot establish total purchases. | © Teagasc, no open grant assumed for reports. |
| 5. [INSEE IPAMPA 010777437](https://www.insee.fr/fr/statistiques/serie/010777437) | France, monthly all compound feed purchase-price index, 2020–23, 2020 = 100. Input price survey index, no individual transactions. | Dec 2022 147.7. Timing proxy for EU quote. | INSEE Open Licence, credit source and vintage. |
| 6. FEFAC Feed & Food [2022](https://fefac.eu/wp-content/uploads/2023/03/FF_2022_final.pdf) · [2023](https://fefac.eu/wp-content/uploads/2024/03/FF_2023.pdf) · [2024](https://fefac.eu/wp-content/uploads/2025/04/FF_2024_FINAL.pdf#page=20) | Annual industrial compound feed production, pigs, poultry and cattle, 2020–23. EU excluding Greece, Luxembourg and Malta, and Ireland separately. | 2022 EU pig 49.9 Mt, Irish pig 724 kt. Mill output proxy. Revisions matter, the earlier [2022 charts](https://fefac.eu/wp-content/uploads/2023/08/statistics_year_2022.pdf) show 49.2 Mt. | [FEFAC terms](https://fefac.eu/pages/terms-of-use/) require attribution, unmodified public documents and informational non-commercial or personal use. |
| 7. [Eurostat Comext DS-045409](https://ec.europa.eu/eurostat/web/international-trade-in-goods/database) | Annual NL/DE imports from Brazil, 2020–23, flow 1, CN 12019000 beans excluding seed and 23040000 oilcake/residues. Divide 100 kg units by 10 for tonnes. | 2022 NL beans 18,007,107.39 × 100 kg. Origin check only. No origin-specific meal import leg in model. | Eurostat reuse as above. |

### Candidates screened out of scoring

* Supplier dispatches lack a consistent EU farm denominator.
  [ForFarmers 2022](https://www.forfarmersgroup.eu/en/results/forfarmers-2022-results)
  reports 6.3 Mt compound feed (−7.8% year on year, group including UK)
  and qualitative cluster/species changes. [Agrifirm key figures](https://www.agrifirm.com/globalassets/agrifirm-group/agrifirm-nl/documenten/jaarverslagen/kerncijfers-2022-en-hr-zs.pdf)
  give 3,401 kt group compound sales versus 3,628 kt in 2021. Neither
  summary establishes country × species × farm receipts. Both corporate
  reports are copyrighted, no open licence assumed.
* Spain's [MAPA weekly history](https://www.mapa.gob.es/dam/mapa/contenido/ganaderia/temas/alimentacion-animal/precios/historico-precios.pdf)
  estimates layer feed at EUR 352.20/t in week 1 of 2022 and 471.05 in week
  10. [Least-cost formulas](https://www.mapa.gob.es/dam/mapa/contenido/ganaderia/temas/produccion-y-mercados-ganaderos/sectores-ganaderos-2/porcino/informacion-del-sector/indicadores-economicos/notametodologicadashboardporcinoabril_2021.pdf#page=6)
  reflect ingredients, not prices paid. The [annual production report](https://www.mapa.gob.es/dam/mapa/contenido/ganaderia/temas/alimentacion-animal/informacion-de-interes/datos-de-produccion-de-piensos/2022-informeapublicardatosdeproducciondepiensosenespana2022.pdf)
  lists 18,211,767 t of pig feed. Germany's [table 165](https://www.bmel-statistik.de/fileadmin/daten/0002010-2025.pdf#page=199)
  reports 9,046.3 kt pig feed manufactured in 2021/22, a different year
  basis. No open licence assumed for the national reports.
* [Agreste Q_0009](https://agreste.agriculture.gouv.fr/agreste-web/disaron/Q_0009/detail/)
  offers a French manufacturing CSV ending in 2020. [Prodcom](https://ec.europa.eu/eurostat/web/prodcom/information-data)
  sold production is invoiced manufacturer output. [FADN/FSDN](https://agridata.ec.europa.eu/extensions/FarmEconomyFocus/FADNDatabase.html)
  reports annual farm averages by country and farm type. Feed expenditure
  mixes quantity and price and can include own feed ([method discussion](https://publications.jrc.ec.europa.eu/repository/bitstream/JRC77119/jrc77119.pdf#page=49)).
  These are scope checks only. No 2022 physical farm series verified from
  them. No values redistributed.

## Brazil and weather

* Climate Hazards Center, [CHIRPS v3](https://doi.org/10.15780/G2JQ0P),
  [monthly Latin America GeoTIFFs](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/latam/tifs/),
  [CC BY 4.0](https://www.chc.ucsb.edu/data/chirps3). Use September–March
  seasons starting 2011–21. Average 20 × 20 cells (0.05°, grid west −120,
  north 35) centred on (latitude, longitude) PR (−25, −53), RS (−28, −53),
  SC (−27, −51), southern MS (−22, −55). Round each box mean to 0.01 mm
  before averaging the first ten seasons by month. December 2021 PR 29.28
  vs 219.003 mm. These interior samples test timing, with considerable
  uncertainty about which farms were exposed.
* [USDA FAS January](https://apps.fas.usda.gov/PSDOnline/Circulars/2022/01/production.pdf)
  flags November–December dryness. [Conab's assessment](https://www.gov.br/agricultura/pt-br/assuntos/noticias/2022/nova-estimativa-da-conab-aponta-para-producao-de-268-2-milhoes-de-graos-na-safra-2021-22)
  identifies the South and centre-south MS. [USDA March](https://apps.fas.usda.gov/PSDOnline/Circulars/2022/03/production.pdf)
  describes persistent stress. Linked for interpretation only.
* [Conab soybean series](https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/safras/series-historicas/graos/soja/)
  December 2026 vintage. Workbook row 6 headings, Área (planted thousand ha),
  Produtividade (kg/ha), Produção (thousand t). BRASIL and four state rows,
  2018/19–2022/23. Brazil 2021/22 production 130,828.7 kt.
* [MDIC Comex Stat](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta)
  export NCM annual CSVs 2020–23. Filter 12019000, sum KG_LIQUIDO by month
  for CO_PAIS 573 (NL), 023 (DE), also restricting CO_URF to 0817800 (Santos)
  or 0917600/0917800 (Paranaguá) respectively. Empty combinations in complete
  files count as zero declared exports. May 2022 NL 600,171,627 kg. Compute
  all-destination FOB USD/t as 1,000 × total VL_FOB / total kg. [CEPEA](https://cepea.org.br/en/indicator/soybean.aspx)
  Paranaguá history returned HTTP 403. No cash values used.
  Conab and MDIC portal content carries [CC BY-ND 3.0](https://creativecommons.org/licenses/by-nd/3.0/).
  We cite the underlying facts and identify our own calculations separately.

## Rebuild and audit

[prepare.py](prepare.py) contains exact query URLs and MDIC SHA-256 digests.
It caches originals outside the checkout. Compare any revisions before replacing
the snapshot. Use a fresh cache to request a new vintage. Run these commands
from the repository root in the [backtest environment](README.md#interpretation-and-replication)
with Python 3.12 and the project dependencies installed.

```bash
pip install openpyxl==3.1.5 tifffile==2026.12.12 imagecodecs==2026.11.11
scratch=$(mktemp -d)
python -m backtests.soy2022.prepare "$scratch/raw" "$scratch/data"
diff -r --exclude=annual.csv backtests/soy2022/data "$scratch/data"
```

If MDIC omits its intermediate certificate, on Linux add the issuer to
a temporary CA bundle after verifying it against the system roots. For
interrupted transfers resume into the cache, then rerun the preparation command.
The script checks full-file digests before counting missing pairs as zero.

```bash
curl -fsSL https://secure.globalsign.com/cacert/acserproar46ovtlsca2025.crt |
  openssl x509 -inform der -out "$scratch/issuer.pem"
openssl verify "$scratch/issuer.pem" &&
  cat /etc/ssl/certs/ca-certificates.crt "$scratch/issuer.pem" > "$scratch/ca.pem"
export SSL_CERT_FILE="$scratch/ca.pem"
mkdir -p "$scratch/raw"
for y in 2020 2021 2022 2023; do
  curl --cacert "$SSL_CERT_FILE" -fSL -C - -o "$scratch/raw/EXP_$y.csv" \
    "https://balanca.mdic.gov.br/balanca/bd/comexstat-bd/ncm/EXP_$y.csv"
done
```

Recreate [annual.csv](data/annual.csv) manually from the linked editions,
one row per calendar year. Use the two AHDB table 4 columns above, leaving
2023 blank. For dairy use the 2021 factsheet's 2020 and 2021 values, the
2022 factsheet's 2022 value (its revised 2021 comparator is 1,170 rather than
1,173 kg), then the 2023 survey's dairy chapter, dividing kg by 1,000.
For FEFAC EU categories use 2024 table 2 as printed. Its heading says
thousand tonnes, but the decimals are in millions as confirmed by table 1
and the coverage note. Keep the rounded historical series together.
For Irish kt use table 1 row IE from 2022 for 2020, 2023 for 2021 and 2024
for 2022–23. Read dots in that row as thousands separators. Exclude other feed.

# Analysis plan v1: The verticalisation of outpatient care in Japanese cities, 2010–2020

Status: written 2026-12-06 before any record of the 2010 or 2014 editions of the medical-institution register, the 2010
census grid, the 2010 DID polygons or any PLATEAU building data was downloaded or read. The plan is published in a public
GitHub repository before those data are downloaded; the commit time is the third-party timestamp.

## What has already been seen (disclosed)
The 2020 edition of the register (MLIT National Land Numerical Information P04, 2020), the 2020 census 1-km grid and the
2020 DID polygons were analysed in an earlier, exploratory study by the same author (cross-sectional: co-location rises
with cell population, with the floor stated in the address, is rarer for clinics with beds; deduplication of shared
coordinates understates catchment access mainly inside DIDs). Those results motivate the hypotheses below and are not
confirmatory evidence for them. Everything about 2010, 2014 and PLATEAU is unseen.

## Data (to be obtained after publication of this plan)
- Register: MLIT P04 editions 2010, 2014 and 2020 (all 47 prefectures; shapefile attributes P04_001 type, P04_002 name,
  P04_003 address, P04_004–006 departments). After download, only the schema (field names and types) may be read before
  the code below is completed; any field-mapping change is logged as a deviation before outcomes are computed.
- Population: 2010 and 2020 census 1-km grid (third-level mesh) totals from e-Stat. The 2010 grid is used for the 2010
  and 2014 editions, the 2020 grid for 2020.
- Urban form: MLIT DID polygons (A16) 2010 and 2020; the 2014 edition uses 2010.
- Buildings: PLATEAU 3D city models (MLIT), LOD1 building footprints with the attribute storeysAboveGround, for every
  PLATEAU city whose 2020-edition clinics number at least 300 and in which at least 80% of buildings intersecting the
  clinic points' 50-m buffers carry storeysAboveGround. City selection is made by these rules only.

## Definitions (fixed)
- Clinic: P04_001 = general clinic (code for 一般診療所). Dental clinics and hospitals as in the register.
- Co-located: the facility's coordinate equals that of at least one other facility of any type in the same prefecture
  file of the same edition (exact equality after reading the stored coordinates as float64).
- Name normalisation: NFKC; delete white space; delete the corporate prefixes 医療法人社団, 医療法人財団, 社会医療法人,
  医療法人, 一般社団法人, 一般財団法人, 社会福祉法人 and the brackets 「」『』; lower-case Latin letters.
- Street address: address.py street_address() as published with the earlier study (truncation after the street number).
- Matching across editions (within prefecture): a clinic in edition A matches a clinic in edition B if the normalised
  names are equal and either the street addresses are equal or the points lie within 100 m (chord distance). Remaining
  one-to-many matches are resolved by the smallest distance. Entrants (2010→2020) = 2020 clinics without a 2010 match;
  exits = 2010 clinics without a 2020 match; persisting = matched pairs.
- Population of a facility: residents of its 1-km cell (zero if the cell is absent); DID status: point in DID polygon.

## Confirmatory hypotheses (each tested at alpha = 0.01, one-sided, by a 99% two-sided percentile interval from a
## cluster bootstrap over the 47 prefectures, 2,000 resamples, seed 20261207; no multiplicity correction; all seven
## results reported whatever their outcome)
- C1 (trend): the share of clinics co-located is higher in 2020 than in 2010 (risk ratio > 1).
- C2 (monotone): it is higher in 2014 than in 2010 and higher in 2020 than in 2014 (both risk ratios > 1).
- C3 (composition): entrants 2010→2020 are co-located (in 2020) more often than exits are (in 2010) (risk ratio > 1).
- C4 (not digitisation drift): the 2010→2020 rise in the co-located share among all clinics exceeds the rise among
  persisting clinics (difference of differences > 0, in percentage points).
- C5 (urban concentration of new vertical care): the entrant-versus-exit risk ratio of C3 is higher for clinics inside
  DIDs than outside (ratio of risk ratios > 1; DID status of entrants from 2020 polygons, of exits from 2010 polygons).
- C6 (out-of-sample replication of the density gradient): in each of 2010 and 2014, the logistic slope of clinic
  co-location on log10(cell population + 1) is positive.
- C7 (vertical validity): in the PLATEAU cities, 2020 co-located clinics lie in buildings with four or more storeys
  more often than non-co-located clinics (risk ratio > 1). A clinic's building is the footprint containing its point,
  else the nearest footprint within 10 m, else none (clinics without a building are reported and excluded from C7).
  Bootstrap clusters for C7 are cities.

## Exploratory (labelled as such)
E1 Hospitals and dental clinics: C1, C3 analogues (hospitals serve as a negative control: little change expected).
E2 Floor stated in address (address.py floor_number) by edition; agreement of stated floor with PLATEAU storeys.
E3 Departments of entrants vs exits (mental health, cosmetic/dermatology, internal medicine, paediatrics).
E4 Catchment access (1-km 2SFCA, unit supply) in 2010 and 2020 with and without one-clinic-per-coordinate
   deduplication; DID vs non-DID understatement, and its change over time.
E5 Sensitivity of C1–C5 to a 1-m coordinate tolerance and to the alternative matching rule "name equal within 300 m".
E6 Prefecture-level variation in C1 and C3; leave-Tokyo-out estimates.

## Deviations
Any change to data, definitions, code or tests after publication is logged in DEVIATIONS_vv.md with a UTC time before
the affected analysis is run, and pushed to the same repository.

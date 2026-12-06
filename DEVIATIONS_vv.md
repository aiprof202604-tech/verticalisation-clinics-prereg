# Deviations log (SAP_vv_v1)
Plan and code published: https://github.com/aiprof202604-tech/verticalisation-clinics-prereg, commit 9d1e460a06052def43a9c865c5c00559d4190718, 2026-12-06T11:19:51Z (GitHub API). SHA-256 of SAP_vv_v1.md 62fb4769...087f8b, vv_core.py 9840378d...6c5ead, address.py 1accf938...d7bb8 (raw files re-hashed after push: identical).

## D-01 (implementation completed after reading only the schema and code lists; logged 2026-12-06T11:23:21Z, before any outcome)
- Schema read: 2010 and 2014 shapefiles carry P04_001-P04_007 as specified; P04_001 codes 1/2/3 (hospital/clinic/dental),
  counts per code read to confirm the code list (2010: 88,007 clinics; 2014: 101,389; 2020: 104,183). No co-location,
  population, DID or matching quantity has been computed for 2010 or 2014.
- Loader code/vv_load.py reads all three editions with one function (2020 from the same raw zips used earlier); census
  2010 = e-Stat table T000608 (2010 census, 1-km grid, total population); DID 2010 = A16-10.
- Coordinates are used as stored: 2010/2014 in JGD2000, 2020 in JGD2011. Co-location is within-edition, so the datum
  does not affect it; the 100-m matching tolerance absorbs the datum shift (at most a few metres outside the areas
  displaced by the 2011 earthquake, where it can reach about 5 m).
- Confirmatory code: code/vv_confirm.py (C1-C6) as specified in the plan; C7 code will follow before PLATEAU data are read.

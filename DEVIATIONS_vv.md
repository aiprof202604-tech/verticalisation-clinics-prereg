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

## D-02 (C7 implementation; logged 2026-12-06T11:27:28Z, after C1-C6 were run, before any PLATEAU building file was read)
- PLATEAU source: the 2020 (FY2020) city datasets of the PLATEAU CKAN catalogue, using their 'CityGML（v2）' archive
  on assets.cms.plateau.reearth.io (the alternative S3 host is not reachable from the analysis environment). Tokyo's 23
  wards use dataset 'plateau-tokyo23ku'. Building files udx/bldg/<mesh3>_bldg_*.gml are read by HTTP range requests,
  only for the 1-km cells that contain 2020 clinics of the city and their eight neighbours.
- City membership of a clinic: its address begins with the prefecture name plus the city name in the catalogue title
  (for Tokyo, plus one of the 23 ward names).
- Storeys: bldg:storeysAboveGround, valid when 1-200 (PLATEAU's unknown code 9999 and others are treated as missing).
  Footprint: lod0RoofEdge, else lod0FootPrint, else the lowest horizontal polygon of lod1Solid; coordinates EPSG:6697
  (lat, lon); distances in the JGD2011 UTM zone of the point.
- City inclusion per plan: >= 300 2020 clinics and coverage >= 80% (share of buildings intersecting 50-m buffers of
  the city's clinic points with valid storeys). C7: risk ratio of 'building has >= 4 storeys' between co-located and
  other clinics among clinics assigned a building with valid storeys; city-cluster bootstrap, 2,000 resamples.
- C1-C6 results are recorded in cache/confirm_results.json and will be pushed with this entry.

## D-03 (city membership fix; logged 2026-12-06T11:28:59Z, before any PLATEAU building file was read)
The 2020 register's addresses omit the prefecture name, so the D-02 prefix rule matched almost no clinics (only the
counts of clinics per city had been computed). City membership now requires the prefecture file to match and the
NFKC-normalised address to begin with the city name (Tokyo: a ward name), with or without the prefecture name.

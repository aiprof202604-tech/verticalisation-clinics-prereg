"""Core definitions for SAP_vv_v1 (verticalisation of outpatient care, 2010-2020).
Written before the 2010/2014 registers, the 2010 census grid, the 2010 DID polygons and PLATEAU data were obtained."""
import re, unicodedata
import numpy as np
from scipy.spatial import cKDTree

R = 6371.0088
PREFIXES = ['医療法人社団', '医療法人財団', '社会医療法人', '医療法人', '一般社団法人', '一般財団法人', '社会福祉法人']


def xyz(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.column_stack([R*np.cos(la)*np.cos(lo), R*np.cos(la)*np.sin(lo), R*np.sin(la)])


def norm_name(x):
    s = unicodedata.normalize('NFKC', x if isinstance(x, str) else '')
    s = re.sub(r'\s', '', s)
    for p in PREFIXES:
        s = s.replace(p, '')
    s = re.sub(r'[「」『』]', '', s)
    return s.lower()


def colocated(df):
    """df: one edition, columns pref, lon, lat (all facility types). Returns boolean array: coordinate shared with
    another facility of any type in the same prefecture file (exact float64 equality)."""
    key = df['pref'].astype(str) + '|' + df['lon'].astype('float64').map(repr) + '|' + df['lat'].astype('float64').map(repr)
    return (key.map(key.value_counts()) > 1).values


def match_editions(a, b, street, max_km=0.1):
    """a, b: clinics of two editions with columns pref, name, addr, lon, lat. street: function addr -> street address.
    Match within prefecture: equal normalised name and (equal street address or distance <= max_km); one-to-one by
    smallest distance. Returns array ib of length len(a) with matched index into b or -1."""
    a = a.reset_index(drop=True); b = b.reset_index(drop=True)
    na, nb = a['name'].map(norm_name).values, b['name'].map(norm_name).values
    sa, sb = a['addr'].map(street).values, b['addr'].map(street).values
    Xa, Xb = xyz(a.lat.values, a.lon.values), xyz(b.lat.values, b.lon.values)
    cand = []
    for pf in np.unique(a['pref'].values):
        ia = np.where(a['pref'].values == pf)[0]; jb = np.where(b['pref'].values == pf)[0]
        idx = {}
        for j in jb:
            idx.setdefault(nb[j], []).append(j)
        for i in ia:
            for j in idx.get(na[i], []):
                d = float(np.linalg.norm(Xa[i]-Xb[j]))
                if sa[i] == sb[j] or d <= max_km:
                    cand.append((d, i, j))
    cand.sort()
    ib = -np.ones(len(a), dtype=np.int64); used = set()
    for d, i, j in cand:
        if ib[i] < 0 and j not in used:
            ib[i] = j; used.add(j)
    return ib


def cluster_bootstrap(groups, stat, B=2000, seed=20261207):
    """groups: array of cluster labels per unit; stat: function(index array) -> float. Percentile 99% interval."""
    rng = np.random.default_rng(seed)
    u = np.unique(groups); by = {g: np.where(groups == g)[0] for g in u}
    bs = [stat(np.concatenate([by[g] for g in rng.choice(u, len(u))])) for _ in range(B)]
    return float(stat(np.arange(len(groups)))), float(np.percentile(bs, 0.5)), float(np.percentile(bs, 99.5))

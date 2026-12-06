"""Confirmatory tests C1-C6 of SAP_vv_v1 (C7 in vv_plateau.py)."""
import numpy as np, pandas as pd
import vv_core as V
import address

SEED = 20261207


def prepare(P, census, did):
    """P: {year: df}; census: {year: df mesh3,pop}; did: {year: bool array}. Adds coloc, pop, did; returns clinics."""
    C = {}
    for y, d in P.items():
        d = d.copy()
        d['coloc'] = V.colocated(d)
        cy = 2010 if y in (2010, 2014) else 2020
        d['pop'] = d.mesh3.map(census[cy].set_index('mesh3')['pop']).fillna(0.0).values
        d['did'] = did[y]
        C[y] = d[d.type == 'clinic'].reset_index(drop=True)
    return C


def rr_stat(groups_a, ya, groups_b, yb):
    """Risk ratio mean(yb)/mean(ya) with prefecture-cluster bootstrap over the union of prefectures."""
    prefs = np.union1d(np.unique(groups_a), np.unique(groups_b))
    ia = {p: np.where(groups_a == p)[0] for p in prefs}; ib = {p: np.where(groups_b == p)[0] for p in prefs}
    def s(sel):
        a = np.concatenate([ia[p] for p in sel]); b = np.concatenate([ib[p] for p in sel])
        return yb[b].mean() / ya[a].mean()
    rng = np.random.default_rng(SEED)
    bs = [s(rng.choice(prefs, len(prefs))) for _ in range(2000)]
    return float(s(prefs)), float(np.percentile(bs, 0.5)), float(np.percentile(bs, 99.5))


def boot_generic(prefs, fn):
    rng = np.random.default_rng(SEED)
    bs = [fn(rng.choice(prefs, len(prefs))) for _ in range(2000)]
    return float(fn(prefs)), float(np.percentile(bs, 0.5)), float(np.percentile(bs, 99.5))


def logit_slope(x, y, it=60):
    X = np.column_stack([np.ones(len(x)), x]); b = np.zeros(2)
    for _ in range(it):
        p = 1/(1+np.exp(-(X@b))); W = p*(1-p)+1e-12
        step = np.linalg.solve(X.T@(X*W[:, None]), X.T@(y-p)); b += step
        if np.abs(step).max() < 1e-10: break
    return b[1]


def run(C):
    out = {}
    c10, c14, c20 = C[2010], C[2014], C[2020]
    out['share'] = {y: float(C[y].coloc.mean()*100) for y in C}
    out['n'] = {y: int(len(C[y])) for y in C}
    # C1, C2
    out['C1'] = rr_stat(c10.pref.values, c10.coloc.values.astype(float), c20.pref.values, c20.coloc.values.astype(float))
    out['C2a'] = rr_stat(c10.pref.values, c10.coloc.values.astype(float), c14.pref.values, c14.coloc.values.astype(float))
    out['C2b'] = rr_stat(c14.pref.values, c14.coloc.values.astype(float), c20.pref.values, c20.coloc.values.astype(float))
    # matching 2020 -> 2010
    ib = V.match_editions(c20, c10, address.street_address)
    ent = ib < 0; matched10 = np.zeros(len(c10), bool); matched10[ib[ib >= 0]] = True; ex = ~matched10
    out['entrants'] = int(ent.sum()); out['exits'] = int(ex.sum()); out['persisting'] = int((~ent).sum())
    # C3 entrants (2020 coloc) vs exits (2010 coloc)
    out['C3'] = rr_stat(c10.pref.values[ex], c10.coloc.values[ex].astype(float), c20.pref.values[ent], c20.coloc.values[ent].astype(float))
    out['entrant_share'] = float(c20.coloc.values[ent].mean()*100); out['exit_share'] = float(c10.coloc.values[ex].mean()*100)
    # C4: rise overall minus rise among persisting (percentage points)
    pi20 = np.where(~ent)[0]; pi10 = ib[~ent]
    prefs = np.unique(np.concatenate([c10.pref.values, c20.pref.values]))
    i10 = {p: np.where(c10.pref.values == p)[0] for p in prefs}; i20 = {p: np.where(c20.pref.values == p)[0] for p in prefs}
    pp = {p: np.where(c20.pref.values[pi20] == p)[0] for p in prefs}
    y10 = c10.coloc.values.astype(float); y20 = c20.coloc.values.astype(float)
    def c4(sel):
        a10 = np.concatenate([i10[p] for p in sel]); a20 = np.concatenate([i20[p] for p in sel]); k = np.concatenate([pp[p] for p in sel])
        overall = y20[a20].mean() - y10[a10].mean(); pers = y20[pi20[k]].mean() - y10[pi10[k]].mean()
        return (overall - pers) * 100
    out['C4'] = boot_generic(prefs, c4)
    out['rise_overall'] = float((y20.mean()-y10.mean())*100); out['rise_persisting'] = float((y20[pi20].mean()-y10[pi10].mean())*100)
    # C5: ratio of entrant/exit RR inside vs outside DIDs
    d20 = c20.did.values; d10 = c10.did.values
    def c5(sel):
        a10 = np.concatenate([i10[p] for p in sel]); a20 = np.concatenate([i20[p] for p in sel])
        e20 = a20[ent[a20]]; x10 = a10[ex[a10]]
        rin = y20[e20[d20[e20]]].mean()/y10[x10[d10[x10]]].mean(); rout = y20[e20[~d20[e20]]].mean()/y10[x10[~d10[x10]]].mean()
        return rin/rout
    out['C5'] = boot_generic(prefs, c5)
    # C6: slopes 2010 and 2014
    for y in (2010, 2014):
        c = C[y]; x = np.log10(c['pop'].values+1); yy = c.coloc.values.astype(float); pr = c.pref.values
        byp = {p: np.where(pr == p)[0] for p in np.unique(pr)}
        out[f'C6_{y}'] = boot_generic(np.unique(pr), lambda sel: logit_slope(x[np.concatenate([byp[p] for p in sel])], yy[np.concatenate([byp[p] for p in sel])]))
    return out, ib

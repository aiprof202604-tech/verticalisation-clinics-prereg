"""Loaders for SAP_vv_v1: P04 2010/2014/2020, census grid 2010/2020, DID 2010/2020. Raw files read-only."""
import os, glob, zipfile, tempfile, json
import numpy as np, pandas as pd, geopandas as gpd
from shapely import contains_xy

VV = os.environ.get('VV_DIR', '/home/claude/vv'); VC = os.environ.get('VC_DIR', '/home/claude/vc')
TYPES = {1: 'hospital', 2: 'clinic', 3: 'dental'}


def mesh3(lat, lon):
    lat = np.asarray(lat, float); lon = np.asarray(lon, float)
    p = np.floor(lat*1.5).astype(np.int64); a = lat*1.5-p
    u = np.floor(lon-100).astype(np.int64); f = lon-100-u
    q = np.floor(a*8).astype(np.int64); v = np.floor(f*8).astype(np.int64)
    r = np.floor((a*8-q)*10).astype(np.int64); w = np.floor((f*8-v)*10).astype(np.int64)
    return p*1000000+u*10000+q*1000+v*100+r*10+w


def _shp(z):
    t = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp')); zipfile.ZipFile(z).extractall(t)
    return [f for f in glob.glob(t+'/**/*', recursive=True) if f.lower().endswith(('.shp', '.geojson'))]


def load_p04(year):
    """year in (2010, 2014, 2020). Returns DataFrame pref,type,name,addr,depts,lon,lat."""
    yy = str(year)[2:]
    folder = os.environ.get('P04_2020_DIR', '/home/claude/sw/results/realdata_raw') if year == 2020 else os.path.join(VV, 'raw', 'p04')
    rows = []
    for z in sorted(glob.glob(f'{folder}/P04-{yy}_*_GML.zip')):
        pref = int(os.path.basename(z)[7:9])
        fs = _shp(z); gj = [f for f in fs if f.endswith('.geojson')]; sh = [f for f in fs if f.endswith('.shp')]
        if gj:
            g = gpd.read_file(gj[0])
        else:
            try:
                g = gpd.read_file(sh[0], encoding='cp932')
            except Exception:
                g = gpd.read_file(sh[0])
        g = g[g.geometry.notna() & (g.geometry.geom_type == 'Point')]
        d = pd.DataFrame({'pref': pref, 'type_code': pd.to_numeric(g['P04_001'], errors='coerce').astype('Int64'),
                          'name': g['P04_002'], 'addr': g['P04_003'],
                          'depts': g['P04_004'].fillna('').astype(str), 'lon': g.geometry.x.astype('float64').values,
                          'lat': g.geometry.y.astype('float64').values})
        rows.append(d)
    df = pd.concat(rows, ignore_index=True)
    df['type'] = df.type_code.map(TYPES)
    df['year'] = year
    df['mesh3'] = mesh3(df.lat.values, df.lon.values)
    return df


def load_census(year):
    if year == 2020:
        import pickle
        m = pd.read_pickle(os.path.join(VC, 'cache', 'mesh.pkl'))
        return m[['mesh3', 'pop']].copy()
    out = []
    for z in sorted(glob.glob(os.path.join(VV, 'raw', 'estat10', '*.zip'))):
        with zipfile.ZipFile(z) as zz:
            for n in zz.namelist():
                if n.endswith('.txt'):
                    t = pd.read_csv(zz.open(n), encoding='cp932', skiprows=[1], dtype=str)
                    out.append(pd.DataFrame({'mesh3': pd.to_numeric(t['KEY_CODE'], errors='coerce'),
                                             'pop': pd.to_numeric(t['T000608001'], errors='coerce')}))
    m = pd.concat(out).dropna(); m['mesh3'] = m.mesh3.astype(np.int64); m['pop'] = m['pop'].astype(float)
    return m.groupby('mesh3', as_index=False)['pop'].sum()


def did_flags(df, year):
    """Point-in-DID for facility points, by prefecture file of the DID edition (2010 or 2020)."""
    yy = '10' if year in (2010, 2014) else '20'
    folder = os.path.join(VV, 'raw', 'a16') if yy == '10' else os.path.join(VC, 'raw', 'a16')
    flag = np.zeros(len(df), bool)
    polys = []
    for z in sorted(glob.glob(f'{folder}/A16-{yy}_*_GML.zip')):
        fs = _shp(z); f = [x for x in fs if x.endswith('.geojson')] or [x for x in fs if x.endswith('.shp')]
        try:
            g = gpd.read_file(f[0])
        except Exception:
            g = gpd.read_file(f[0], encoding='cp932')
        polys.append(g.geometry.union_all())
    from shapely.ops import unary_union
    U = unary_union(polys)
    return contains_xy(U, df.lon.values, df.lat.values)

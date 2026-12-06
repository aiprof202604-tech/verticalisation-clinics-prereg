"""C7 of SAP_vv_v1: storeys of the buildings that contain 2020 clinics, from PLATEAU 2020 CityGML (v2) building files.
Written before any PLATEAU building file was read (only the CKAN catalogue metadata had been listed)."""
import io, re, json, zipfile, urllib.request
import numpy as np
from lxml import etree
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
from pyproj import Transformer

NS = {'gml': 'http://www.opengis.net/gml', 'bldg': 'http://www.opengis.net/citygml/building/2.0'}
WARDS = ['千代田区', '中央区', '港区', '新宿区', '文京区', '台東区', '墨田区', '江東区', '品川区', '目黒区', '大田区', '世田谷区',
         '渋谷区', '中野区', '杉並区', '豊島区', '北区', '荒川区', '板橋区', '練馬区', '足立区', '葛飾区', '江戸川区']
PREFS = ['北海道', '青森県', '岩手県', '宮城県', '秋田県', '山形県', '福島県', '茨城県', '栃木県', '群馬県', '埼玉県', '千葉県', '東京都',
         '神奈川県', '新潟県', '富山県', '石川県', '福井県', '山梨県', '長野県', '岐阜県', '静岡県', '愛知県', '三重県', '滋賀県', '京都府',
         '大阪府', '兵庫県', '奈良県', '和歌山県', '鳥取県', '島根県', '岡山県', '広島県', '山口県', '徳島県', '香川県', '愛媛県', '高知県',
         '福岡県', '佐賀県', '長崎県', '熊本県', '大分県', '宮崎県', '鹿児島県', '沖縄県']


class HttpFile(io.RawIOBase):
    """Seekable read-only file over HTTP range requests (block cache)."""
    def __init__(self, url, block=1 << 20):
        self.url, self.block, self.pos, self.cache = url, block, 0, {}
        req = urllib.request.Request(url, method='HEAD'); self.size = int(urllib.request.urlopen(req, timeout=120).headers['Content-Length'])
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off); return self.pos
    def _blk(self, i):
        if i not in self.cache:
            a = i*self.block; b = min(self.size, a+self.block)-1
            for k in range(5):
                try:
                    r = urllib.request.Request(self.url, headers={'Range': f'bytes={a}-{b}'})
                    self.cache[i] = urllib.request.urlopen(r, timeout=300).read(); break
                except Exception:
                    if k == 4: raise
        return self.cache[i]
    def read(self, n=-1):
        if n < 0: n = self.size - self.pos
        out = bytearray()
        while n > 0 and self.pos < self.size:
            i = self.pos // self.block; off = self.pos - i*self.block; d = self._blk(i)[off:off+n]
            out += d; self.pos += len(d); n -= len(d)
        if len(self.cache) > 64: self.cache.clear()
        return bytes(out)
    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)


def city_prefix(code, title):
    """(prefecture number, address prefixes) for a PLATEAU city. Addresses in the 2020 register omit the prefecture
    name, so a clinic belongs to the city when its prefecture file matches and its NFKC-normalised address begins with
    the city name (or with the prefecture name plus the city name). D-03."""
    if code == 'tokyo23ku':
        return 13, WARDS + ['東京都' + w for w in WARDS]
    pref = PREFS[int(code[:2]) - 1]
    m = re.search(r'）(.+?)（', title)
    return (int(code[:2]), [m.group(1), pref + m.group(1)]) if m else (int(code[:2]), [])


def parse_buildings(xml_bytes):
    """Returns list of (footprint Polygon in lon/lat, storeys or None)."""
    out = []
    root = etree.fromstring(xml_bytes)
    for b in root.iter('{%s}Building' % NS['bldg']):
        s = b.find('bldg:storeysAboveGround', NS)
        st = int(s.text) if s is not None and s.text and s.text.strip().lstrip('-').isdigit() else None
        if st is not None and not (1 <= st <= 200):
            st = None
        polys = []
        for pl in b.iterfind('.//bldg:lod0RoofEdge//gml:posList', NS):
            polys.append(pl.text)
        if not polys:
            for pl in b.iterfind('.//bldg:lod0FootPrint//gml:posList', NS):
                polys.append(pl.text)
        best = None
        if polys:
            v = np.array(polys[0].split(), float).reshape(-1, 3); best = v
        else:
            zmin = None
            for pl in b.iterfind('.//bldg:lod1Solid//gml:posList', NS):
                v = np.array(pl.text.split(), float).reshape(-1, 3)
                if np.ptp(v[:, 2]) < 1e-6 and (zmin is None or v[0, 2] < zmin):
                    zmin, best = v[0, 2], v
        if best is not None and len(best) >= 4:
            poly = Polygon(best[:, [1, 0]])          # EPSG:6697 posList is lat lon z
            if poly.is_valid and poly.area > 0:
                out.append((poly, st))
    return out


def assign(points_lonlat, buildings, epsg_utm):
    """For each point: storeys of the containing footprint, else of the nearest footprint within 10 m, else NaN; and
    whether any building was found. Coverage: share of buildings intersecting 50-m point buffers with valid storeys."""
    tr = Transformer.from_crs(4326, epsg_utm, always_xy=True)
    from shapely.ops import transform
    geoms = [transform(lambda x, y, z=None: tr.transform(x, y), p) for p, _ in buildings]
    st = np.array([np.nan if s is None else s for _, s in buildings], float)
    tree = STRtree(geoms)
    px, py = tr.transform(points_lonlat[:, 0], points_lonlat[:, 1])
    res = np.full(len(px), np.nan); found = np.zeros(len(px), bool); near = set()
    for i, (x, y) in enumerate(zip(px, py)):
        pt = Point(x, y)
        for j in tree.query(pt.buffer(50)):
            near.add(int(j))
        hit = [j for j in tree.query(pt, predicate='within') if True] if False else [j for j in tree.query(pt) if geoms[j].contains(pt)]
        if hit:
            j = hit[0]; found[i] = True; res[i] = st[j]; continue
        cand = tree.query(pt.buffer(10))
        if len(cand):
            j = min(cand, key=lambda k: geoms[k].distance(pt))
            if geoms[j].distance(pt) <= 10:
                found[i] = True; res[i] = st[j]
    near = np.array(sorted(near), int)
    cov = float(np.mean(~np.isnan(st[near]))) if len(near) else np.nan
    return res, found, cov


def utm_epsg(lon):
    return {51: 6688, 52: 6689, 53: 6690, 54: 6691, 55: 6692}[int((lon + 180) // 6) + 1]


def rr_city(city, coloc, ge4, B=2000, seed=20261207):
    """Risk ratio P(>=4 storeys | co-located) / P(>=4 | not), bootstrap over cities."""
    u = np.unique(city); by = {c: np.where(city == c)[0] for c in u}
    def s(sel):
        i = np.concatenate([by[c] for c in sel]); a = ge4[i][coloc[i]].mean(); b = ge4[i][~coloc[i]].mean(); return a/b
    rng = np.random.default_rng(seed); bs = [s(rng.choice(u, len(u))) for _ in range(B)]
    return float(s(u)), float(np.percentile(bs, 0.5)), float(np.percentile(bs, 99.5))

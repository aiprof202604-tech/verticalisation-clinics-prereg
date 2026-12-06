"""Address and floor comparison for co-located facilities (exploratory, post hoc; D-04, D-09, D-12, D-15).

Rule (summarised in Section 3.1; exact rule here and in D-09, D-12 and D-15):
  1. Normalise each address with Unicode NFKC and remove white space ("full address").
  2. Convert a kanji number to digits only where it directly precedes 丁目, 条, 線, 番 or 号 (so that
     numerals in place names such as 九十九里 or 三蔵町 are kept as text); replace 丁目, 線, 番地 and 番 by '-',
     号 ends the street number, unify dashes. 条 is kept, optionally followed by a direction (東西南北), as in Sapporo's
     北1条東1丁目.
     White space and 号 end the street number (white space before it, or around 条, is ignored), so floor or room numbers written after them are not joined to it;
     丁 alone is treated like 丁目 and の between numbers like '-'.
  3. The street address is the address up to the end of the first street-number sequence n(条[dir]n|-n)*,
     i.e. before any building name, floor or room. A lone number followed by 条 that does not start such a
     sequence (Kyoto street names such as 三条, 四条) is skipped.
  A shared coordinate has the same street address (or full address) when all its facilities share it.
  A clinic 'gives a floor' when floor_number() finds a floor (1-64; a number followed by 階 or F that is not glued
  to a street number) or a basement (地下, or B followed by a number).
"""
import re
import unicodedata
import pandas as pd

KAN = str.maketrans('〇一二三四五六七八九', '0123456789')
KNUM = re.compile(r'([〇一二三四五六七八九十百]+)(?=丁目|条|線|番|号)')


def kanji_to_int(k):
    v = {'〇': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
    total, cur = 0, 0
    for ch in k:
        if ch == '百':
            total += (cur or 1) * 100; cur = 0
        elif ch == '十':
            total += (cur or 1) * 10; cur = 0
        else:
            cur = cur * 10 + v[ch]
    return total + cur


def full_address(x):
    return re.sub(r'\s', '', unicodedata.normalize('NFKC', x if isinstance(x, str) else ''))


def _with_breaks(x):
    """NFKC-normalised address in which white space is kept as a break ('|')."""
    y = unicodedata.normalize('NFKC', x if isinstance(x, str) else '')
    return re.sub(r'\s+', '|', y.strip())


SEQ = re.compile(r'\d+(?:(?:条\|?[東西南北]{0,2}\|?|-)\d+)*')  # '|' = white space, allowed only around 条


def street_address(x):
    y = KNUM.sub(lambda m: str(kanji_to_int(m.group(1))), _with_breaks(x))
    y = y.replace('号', '|')  # 号 ends the street number; a floor or room written after it is not joined to it
    for a, b in (('丁目', '-'), ('丁', '-'), ('線', '-'), ('番地', '-'), ('番', '-'), ('ー', '-'), ('−', '-'), ('‐', '-')):
        y = y.replace(a, b)
    y = re.sub(r'(?<=[\d-])の(?=\d)', '-', y)  # 169番地の1 -> 169-1
    y = re.sub(r'-+', '-', y)
    for m in SEQ.finditer(y):
        if '条' not in m.group(0) and '-' not in m.group(0) and y[m.end():m.end() + 1] == '条':
            continue  # street name such as 四条 (Kyoto)
        return y[:m.end()].replace('|', '')  # white space before the street number is dropped
    return y.replace('|', '')


FLOORNUM = re.compile(r'(?<![\d\-])(\d{1,2})(階|F)')  # floor digits not glued to a street number
BASEMENT = re.compile(r'地下|(?<![A-Za-z])B\d')


def floor_number(x):
    """Floor stated in the address: 1-64, 0 for a basement, None if no floor is stated.
    Digits glued to a street number (e.g. 5-4-31階) are not read as a floor."""
    y = re.sub(r'(?<=\d)[−‐－ー―](?=\d)', '-', _with_breaks(x).translate(KAN))
    if BASEMENT.search(y):
        return 0
    m = FLOORNUM.search(y)
    if m and 1 <= int(m.group(1)) <= 64:
        return int(m.group(1))
    return None


def floor_flag(x):
    return floor_number(x) is not None


def run(d):
    g = d[d.gsize > 1].copy()
    g['full'] = g.addr.map(full_address)
    g['street'] = g.addr.map(street_address)
    r = g.groupby(['pref', 'key']).agg(street=('street', 'nunique'), full=('full', 'nunique'))
    c = d[d.type == 'clinic'].copy()
    c['floor'] = c.addr.map(floor_flag)
    return {
        'GroupsSameLotPct': float((r.street == 1).mean() * 100),
        'GroupsSameFullAddrPct': float((r.full == 1).mean() * 100),
        'DiffLotPct': float((r.street > 1).mean() * 100),
        'FloorColoc': float(c.floor[c.coloc].mean() * 100),
        'FloorOther': float(c.floor[~c.coloc].mean() * 100),
        'FloorN': int(c.floor.sum()),
        'GroupSizeDist': {int(k): int(v) for k, v in g.groupby(['pref', 'key']).size().value_counts().sort_index().items()},
    }


if __name__ == '__main__':
    import json
    d = pd.read_pickle(__import__('os').path.join(__import__('os').environ.get('VC_DIR', '.'), 'cache', 'p04_enriched.pkl'))
    print(json.dumps(run(d), ensure_ascii=False, indent=1))

#!/usr/bin/env python3
"""把 map.json 里世界地图（wz）从 Natural Earth 投影换成墨卡托：经线竖直，任何国家放大后都是正北朝上，形状不变形。

用法（在仓库根目录）：python3 tools/to_mercator.py　　换过一次后会打上 wz.proj='merc'，重复运行没有影响。
依赖：pyproj
"""
import json, math, re
from pyproj import Proj
from compact_map import walk

NE = Proj(proj='natearth', R=1)
K = 480 / NE(180, 0)[0]  # 原来的世界图：宽 960，赤道在 y=249.6
MK, EQ = 960 / math.tau, 450  # 新图：宽 960，赤道在 y=450

def merc(lon, lat):
    lat = max(-60, min(84, lat))
    return 480 + MK * math.radians(lon), EQ - MK * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))

def lonlat(x, y):
    # 自己反算，不用 pyproj 的 inverse：它会把 180° 线上的点翻到另一侧，画出横穿地图的长条
    t, lo, hi = (249.6 - y) / K, -90.0, 90.0
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if NE(0, m)[1] < t else (lo, m)
    return max(-180.0, min(180.0, (x - 480) / K / NE(1, lo)[0])), lo

def subpaths(d):
    """读绝对坐标或 compact_map 压缩过的相对坐标路径"""
    num = r'-?(?:\d+\.\d+|\.\d+|\d+)'
    for s in re.findall(r'M[^M]+', d):
        z, s = s.endswith('Z'), s.rstrip('Z')
        head, _, tail = s[1:].partition('l')
        pts = [tuple(map(float, p.split(','))) for p in head.split('L')]
        n = [float(v) for v in re.findall(num, tail)]
        for i in range(0, len(n), 2):
            pts.append((pts[-1][0] + n[i], pts[-1][1] + n[i + 1]))
        yield pts, z

def path(d, dec=2, north=90):
    out, box = '', [1e9, 1e9, -1e9, -1e9]
    for pts, z in subpaths(d):
        ll = [lonlat(*p) for p in pts]
        if max(la for _, la in ll) < -60:  # 南极洲
            continue
        q = [tuple(round(v, dec) for v in merc(*p)) for p in ll]
        ll = [p for i, p in enumerate(ll) if not i or q[i] != q[i - 1]]
        q = [p for i, p in enumerate(q) if not i or p != q[i - 1]]
        if len(q) > 1:
            out += 'M' + 'L'.join(f'{x:g},{y:g}' for x, y in q) + ('Z' if z else '')
            for (x, y), (_, la) in zip(q, ll):
                if la > north:
                    continue
                box = [min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y)]
    return out, box

def pos(p):
    return [round(v, 3) for v in merc(*lonlat(*p))]

def bbox(b):
    """原范围框四边取点换算后再取外框"""
    x0, y0, x1, y1 = b
    q = [merc(*lonlat(x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * j / 8)) for i in range(9) for j in range(9) if i in (0, 8) or j in (0, 8)]
    return [round(v, 2) for v in (min(x for x, _ in q), min(y for _, y in q), max(x for x, _ in q), max(y for _, y in q))]

def main():
    M = json.load(open('map.json', encoding='utf-8'))
    W = M['wz']
    if W.get('proj') == 'merc':
        return print('already mercator')
    W['land'] = path(W['land'])[0]
    for g in ('c', 'o'):
        for o in W[g].values():
            if o.get('d'):
                # 主体：原来落在范围框里的子路径
                b = o['bb']
                keep = ''.join('M' + 'L'.join(f'{x:.6g},{y:.6g}' for x, y in s) for s, _ in subpaths(o['d'])
                               if all(b[0] - .3 <= x <= b[2] + .3 and b[1] - .3 <= y <= b[3] + .3 for x, y in s))
                o['d'] = path(o['d'])[0]
                o['bb'] = [round(v, 2) for v in path(keep, north=72)[1]] if keep else bbox(b)  # 取景不含北极海岛，不然加拿大、挪威会缩得很小
            elif o.get('bb'):
                o['bb'] = bbox(o['bb'])
            if o.get('p'):
                o['p'] = pos(o['p'])
    for g in ('r', 's'):
        W[g] = {k: pos(p) for k, p in W[g].items()}
    W['proj'] = 'merc'
    # 旧的整张小世界图早就不用了，只留回归线和赤道
    M['world'] = {'w': 960, 'tN': round(merc(0, 23.4366)[1], 1), 'eq': EQ, 'tS': round(merc(0, -23.4366)[1], 1)}
    json.dump(walk(M), open('map.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('ok')

if __name__ == '__main__':
    main()

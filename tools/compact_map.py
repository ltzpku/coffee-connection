#!/usr/bin/env python3
"""把 map.json 里的路径从绝对坐标改成相对坐标，形状不变，文件小很多。重复运行没有影响。

用法（在仓库根目录）：python3 tools/compact_map.py
"""
import json, re
from decimal import Decimal

def num(v):
    s = format(v, 'f')
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return {'-0': '0', '': '0'}.get(s, s).replace('0.', '.', 1) if s.startswith(('0.', '-0.')) else ('0' if s in ('-0', '') else s)

def rel(d):
    """'M1,2L3,4L5,6Z' -> 'M1,2l2,2,2,2Z'"""
    if not re.fullmatch(r'(M[-\d.,]+(L[-\d.,]+)*Z?)+', d):
        return d
    out = []
    for sub, z in re.findall(r'M([^MZ]+)(Z?)', d):
        pts = [tuple(map(Decimal, p.split(','))) for p in sub.split('L')]
        s = f'M{num(pts[0][0])},{num(pts[0][1])}'
        r = ''
        for a, b in zip(pts, pts[1:]):
            for v in (b[0] - a[0], b[1] - a[1]):
                n = num(v)
                r += n if n[0] == '-' or not r else ',' + n
        out.append(s + ('l' + r if r else '') + z)
    return ''.join(out)

def walk(o):
    if isinstance(o, dict):
        return {k: walk(v) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(v) for v in o]
    return rel(o) if isinstance(o, str) and re.match(r'M[-\d.]+,[-\d.]+L', o) else o

if __name__ == '__main__':
    M = json.load(open('map.json', encoding='utf-8'))
    json.dump(walk(M), open('map.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

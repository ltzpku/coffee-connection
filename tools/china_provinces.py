#!/usr/bin/env python3
"""给 map.json 加上中国 34 个省级行政区的闭合轮廓、省名和城市位置（wz.cn）。

用法（在仓库根目录）：
  python3 tools/china_provinces.py <cn-atlas 的 provinces.json> <echarts 的 map/json/province 目录> <@province-city-china/data 的 data.json>

数据：
  - 省界：npm 包 cn-atlas@0.1.2（ISC），转自 github.com/ruiduobao/shengshixian.com 2023 版行政区划。
    国界和海岛按中国国内地图的画法，与其他国家的画法在争议地区不一致。
  - 城市位置：echarts@4.9.0 的 map/json/province（Apache-2.0），取每个地级单位的 cp
  - 县和县级市归哪个市、哪个省：@province-city-china/data@9.0.0（MIT，GB/T 2260 行政区划代码）；重名的不收
依赖：shapely>=2.1 pyproj
"""
import glob, json, os, re, sys
from shapely import coverage_simplify, make_valid
from shapely.geometry import shape
from shapely.ops import polylabel, transform
from compact_map import walk
from to_mercator import NE, merc, pos

# 世界底图是墨卡托投影（见 to_mercator.py）
pt = merc

def city_pt(lon, lat):
    # 0.5.0 及以前直接把城市位置存进了用户记录（旧投影、两位小数），这里走同一条换算，新旧记录才会落在同一点
    x, y = NE(lon, lat)
    return pos((round(175.473 * x + 480.015, 2), round(-175.534 * y + 249.624, 2)))

TOL = .025  # 简化容差，地图单位（约 1 公里）
SPECK = .0015  # 比这小的岛只留南海诸岛和台湾附属岛屿，其余沿岸小岛省略
# 省名放在哪里：默认取省内最宽敞处；形状特别的手动给经纬度
LABEL = {'内蒙古': (111.5, 41.6), '甘肃': (103.2, 36.6), '河北': (115.4, 38.4), '海南': (109.8, 19.2), '陕西': (109.0, 35.3)}

def short(n):
    return re.sub(r'(维吾尔|壮族|回族)?自治区$|特别行政区$|[省市]$', '', n.strip())

ETHNIC = r'((土家|朝鲜|布依|哈尼|傣|白|景颇|傈僳|柯尔克孜|哈萨克|蒙古|苗|侗|壮|彝|藏|羌|回|黎)族|蒙古|柯尔克孜|哈萨克)+'

def place(n):
    return re.sub(ETHNIC + r'自治[州县旗]$', '', re.sub(r'(市|地区|林区|盟)$', '', n))

def cities(folder, codes, provs):
    """ci：地级单位 -> [x, y, 第几个省]；cx：县、县级市 -> 所属地级单位的名字，或 [第几个省]"""
    rows = [r for r in json.load(open(codes, encoding='utf-8')) if not r['town']]
    prov = {r['province']: provs.index(short(r['name'])) for r in rows if not r['city'] and not r['area']}
    ci, cp = {}, {}
    for fn in sorted(glob.glob(os.path.join(folder, '*.json'))):
        for x in json.load(open(fn, encoding='utf-8'))['features']:
            if x['properties'].get('cp'):
                cp[place(x['properties']['name'])] = x['properties']['cp']
    cp.update({'北京': (116.40, 39.90), '天津': (117.20, 39.13), '上海': (121.47, 31.23), '重庆': (106.55, 29.56)})
    for r in rows:
        n = place(r['name'])
        if n in cp and not r['area'] and (r['city'] or n in ('北京', '天津', '上海', '重庆')):
            ci[n] = [*city_pt(*cp[n]), prov[r['province']]]
    parent = {(r['province'], r['city']): place(r['name']) for r in rows if r['city'] and not r['area']}
    cx, dup = {}, set()
    for r in rows:
        if not r['area'] or r['name'].endswith('区') or r['name'] in ('市辖区', '县') or r['province'] in ('71', '81', '82'):
            continue
        n, i = place(r['name']), prov[r['province']]
        n = n if len(n) < 3 or not re.search('[县旗]$', n) else n[:-1]  # 安吉县 -> 安吉；沙县这类两个字的保留
        if n in ci or n in cx:
            dup.add(n)
        up = parent.get((r['province'], r['city']))
        cx[n] = up if up in ci else [*city_pt(*cp[n]), i] if n in cp else [i]
    return ci, {n: v for n, v in cx.items() if n not in dup}

def ring(r):
    c = [(round(x, 2), round(y, 2)) for x, y in r.coords[:-1]]
    c = [p for i, p in enumerate(c) if p != c[i - 1]]
    return 'M' + 'L'.join(f'{x:g},{y:g}' for x, y in c) + 'Z' if len(c) > 2 else ''

def main(src, folder, codes):
    F = json.load(open(src, encoding='utf-8'))['features']
    names = [short(f['properties']['地名']) for f in F]
    assert len(set(names)) == 34, names
    raw = [transform(lambda x, y: pt(x, y), make_valid(shape(f['geometry']))) for f in F]
    P = {}
    for n, g in zip(names, coverage_simplify(raw, TOL)):
        parts = [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon']
        big = max(parts, key=lambda q: q.area)
        d = ''.join(ring(r) for q in parts if q is big or q.area > SPECK or n in ('海南', '台湾', '香港', '澳门') for r in (q.exterior, *q.interiors))
        assert d, n
        c = pt(*LABEL[n]) if n in LABEL else polylabel(big, .05).coords[0]
        b = big.bounds
        P[n] = {'d': d, 'p': [round(v, 2) for v in c], 'bb': [round(v, 2) for v in b]}
    # 取景范围：上边多留一点给按钮，下边到南海诸岛
    x0, x1 = min(g.bounds[0] for g in raw), max(g.bounds[2] for g in raw)
    bb = [round(x0, 2), round(min(g.bounds[1] for g in raw) - 14, 2), round(x1, 2), round(max(g.bounds[3] for g in raw), 2)]
    M = json.load(open('map.json', encoding='utf-8'))
    ci, cx = cities(folder, codes, list(P))
    M['wz']['cn'] = {'bb': bb, 'p': P, 'ci': ci, 'cx': cx}
    json.dump(walk(M), open('map.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(P), 'provinces;', sum(len(v['d']) for v in P.values()), 'bytes of paths;', len(ci), 'cities;', len(cx), 'counties; bb', bb)

if __name__ == '__main__':
    main(*sys.argv[1:4])

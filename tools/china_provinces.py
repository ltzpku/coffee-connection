#!/usr/bin/env python3
"""给 map.json 加上中国的省界线、省名和城市位置（wz.cn）。

只画省与省之间的分界线，不画国界，也不做整个国家的高亮（见 README 的地图说明）。

用法（在仓库根目录）：
  python3 tools/china_provinces.py <admin1.shp> <echarts 的 map/json/province 目录>

数据：
  - 省界：Natural Earth 1:10m admin-1（公有领域）
    https://github.com/nvkelso/natural-earth-vector  10m_cultural/ne_10m_admin_1_states_provinces
  - 城市位置：echarts@4.9.0 的 map/json/province（Apache-2.0），取每个地级单位的 cp
依赖：pyshp shapely pyproj
"""
import glob, json, os, re, sys
import shapefile
from pyproj import Proj
from shapely.geometry import LineString, shape
from shapely.ops import linemerge, polylabel, unary_union

# 世界底图用的投影：Natural Earth；系数由 map.json 里已有城市的位置反推，误差小于 0.2
NE = Proj(proj='natearth', R=1)
def pt(lon, lat):
    x, y = NE(lon, lat)
    return 175.473 * x + 480.015, -175.534 * y + 249.624

# 省名放在哪里：默认取省内最宽敞处；形状特别的手动给经纬度
LABEL = {'内蒙古': (111.5, 41.6), '甘肃': (103.2, 36.6), '河北': (115.4, 38.4), '海南': (109.8, 19.2), '陕西': (109.0, 35.3)}
# 不在中国 admin-1 数据里的，只放名字
EXTRA = {'香港': (114.17, 22.32), '澳门': (113.55, 22.16), '台湾': (120.95, 23.75)}
TOL = .02  # 简化容差，地图单位（约 0.7 公里）

ETHNIC = r'((土家|朝鲜|布依|哈尼|傣|白|景颇|傈僳|柯尔克孜|哈萨克|蒙古|苗|侗|壮|彝|藏|羌|回|黎)族|蒙古|柯尔克孜|哈萨克)+'

def short(n):
    return re.sub(r'(维吾尔|壮族|回族)?自治区$|[省市]$', '', n.strip())

def provinces(shp):
    r = shapefile.Reader(shp)
    f = [x[0] for x in r.fields[1:]]
    out = {}
    for s in r.iterShapeRecords():
        d = dict(zip(f, s.record))
        if d['adm0_a3'] == 'CHN' and d['type_en']:
            out[short(d['name_zh'])] = shape(s.shape.__geo_interface__).buffer(0)
    return out

def inner_lines(P):
    names, segs = sorted(P), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if P[a].intersects(P[b]):
                x = P[a].boundary.intersection(P[b].boundary)
                segs += [g for g in getattr(x, 'geoms', [x]) if g.geom_type == 'LineString']
    m = linemerge(unary_union(segs))
    return list(getattr(m, 'geoms', [m]))

def cities(folder):
    out = {}
    for fn in sorted(glob.glob(os.path.join(folder, '*.json'))):
        prov = os.path.basename(fn)[:-5]
        if prov in ('taiwan', 'xianggang', 'aomen', 'beijing', 'tianjin', 'shanghai', 'chongqing'):
            continue
        for x in json.load(open(fn, encoding='utf-8'))['features']:
            n, cp = x['properties']['name'], x['properties'].get('cp')
            if cp:
                n = re.sub(ETHNIC + r'自治[州县]$', '', re.sub(r'(市|地区|林区|盟)$', '', n))
                out[n] = [round(v, 2) for v in pt(*cp)]
    for n, c in {'北京': (116.40, 39.90), '天津': (117.20, 39.13), '上海': (121.47, 31.23), '重庆': (106.55, 29.56)}.items():
        out[n] = [round(v, 2) for v in pt(*c)]
    return out

def main(shp, folder):
    P = provinces(shp)
    assert len(P) == 31, sorted(P)
    d = ''
    for l in inner_lines(P):
        q = LineString([pt(*c[:2]) for c in l.coords]).simplify(TOL)
        c = [(round(x, 2), round(y, 2)) for x, y in q.coords]
        c = [p for i, p in enumerate(c) if not i or p != c[i - 1]]
        if len(c) > 1:
            d += 'M' + 'L'.join(f'{x:g},{y:g}' for x, y in c)
    names = {}
    for n, g in P.items():
        big = max(getattr(g, 'geoms', [g]), key=lambda a: a.area)
        c = LABEL.get(n) or polylabel(big, .05).coords[0]
        names[n] = [round(v, 2) for v in pt(*c)]
    names.update({n: [round(v, 2) for v in pt(*c)] for n, c in EXTRA.items()})
    # 取景范围：海南岛到黑龙江
    e = [pt(lo, la) for lo, la in ((73.5, 40), (135, 48), (110, 18.1), (123, 53.6), (97, 40), (80, 30))]
    bb = [round(v, 2) for v in (min(x for x, _ in e), min(y for _, y in e), max(x for x, _ in e), max(y for _, y in e))]
    M = json.load(open('map.json', encoding='utf-8'))
    M['wz']['cn'] = {'d': d, 'bb': bb, 'p': names, 'ci': cities(folder)}
    json.dump(M, open('map.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(d), 'bytes of lines;', len(names), 'names;', len(M['wz']['cn']['ci']), 'cities; bb', bb)

if __name__ == '__main__':
    main(*sys.argv[1:3])

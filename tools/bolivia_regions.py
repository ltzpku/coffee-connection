"""给玻利维亚的永加斯补上 7 个市镇（map.json 的边界 + index.html 的名单）。在仓库根目录运行：python3 tools/bolivia_regions.py <adm3.geojson>
边界：geoBoundaries gbOpen BOL ADM3（https://github.com/wmgeolab/geoBoundaries ，releaseData/gbOpen/BOL/ADM3）。
原来的「永加斯」轮廓正好由这 7 个市镇拼成。重复运行会先去掉旧的再写。需要 shapely。"""
import json, math, re, sys
from shapely import coverage_simplify, make_valid
from shapely.geometry import shape
from shapely.ops import transform
from compact_map import rel

P = '永加斯'
L = [('亚纳卡奇', 'Yanacachi', '南永加斯省 · Takesi 庄园所在地', ['Takesi', 'Agro Takesi', 'Finca Takesi', 'Café Takesi', 'Taquesi', '塔克西']),
     ('丘卢马尼', 'Chulumani', '南永加斯省', []),
     ('伊鲁帕纳', 'Irupana', '南永加斯省', []),
     ('拉亚松塔', 'La Asunta', '南永加斯省', ['Asunta']),
     ('帕洛斯布兰科斯', 'Palos Blancos', '南永加斯省', []),
     ('科罗伊科', 'Coroico', '北永加斯省', []),
     ('科里帕塔', 'Coripata', '北永加斯省', [])]
ALIAS = {P: ['Los Yungas', 'Sud Yungas', 'Nor Yungas', 'South Yungas', 'North Yungas'], '卡拉纳维': ['Alto Beni']}

html = open('index.html', encoding='utf-8').read()
m = re.search(r'(id="geo">)(.*?)(</script>)', html, re.S)
G = json.loads(m[2]); M = json.load(open('map.json', encoding='utf-8')); D = M['d']['玻利维亚']
R = [r for r in G['r']['玻利维亚'] if r[5] != P]; by = {r[0]: r for r in R}
for k in [k for k in D['s'] if k not in by]: del D['s'][k]; del D['p'][k]

# 地图是墨卡托：x 随经度、y 随墨卡托纬度线性变化，用已有产区点反推比例
my = lambda la: math.degrees(math.log(math.tan(math.pi / 4 + math.radians(la) / 2)))
a, b = by['潘多'], by['塔里哈']; w, e = by['永加斯'], by['圣克鲁斯']; p = D['p']
kx = (p[e[0]][0] - p[w[0]][0]) / (e[1] - w[1]); ky = (p[b[0]][1] - p[a[0]][1]) / (my(b[2]) - my(a[2]))
x0 = p[w[0]][0] - kx * w[1]; y0 = p[a[0]][1] - ky * my(a[2])
for r in R:
    q = (x0 + kx * r[1], y0 + ky * my(r[2])); assert math.dist(q, p[r[0]]) < .3, (r[0], q, p[r[0]])

F = {f['properties']['shapeName']: make_valid(shape(f['geometry'])) for f in json.load(open(sys.argv[1]))['features'] if f['properties']['shapeName'] in {l[1] for l in L}}
assert len(F) == len(L)
g0 = [F[l[1]] for l in L]
gs = coverage_simplify([transform(lambda x, y: ([x0 + kx * v for v in x], [y0 + ky * my(v) for v in y]), g) for g in g0], .06)
def path(g):
    ps = [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type == 'Polygon' and q.area > .02]
    return rel(''.join('M' + 'L'.join(f'{round(x, 2):g},{round(y, 2):g}' for x, y in q.exterior.coords[:-1]) + 'Z' for q in ps))
new = []
for (zh, en, note, al), g, o in zip(L, gs, g0):
    c, t = o.representative_point(), g.representative_point()
    D['s'][zh] = path(g); D['p'][zh] = [round(t.x, 2), round(t.y, 2)]
    new.append([zh, round(c.x, 2), round(c.y, 2), en, note, P, al])
D['z'] = 40; D['deep'] = 1  # 市镇很小：全国视图里不标，放大后才显示
for k, v in ALIAS.items(): by[k][6] = v
i = [r[0] for r in R].index(P) + 1
G['r']['玻利维亚'] = R[:i] + new + R[i:]
open('index.html', 'w', encoding='utf-8').write(html[:m.start(2)] + json.dumps(G, ensure_ascii=False, separators=(',', ':')) + html[m.end(2):])
json.dump(M, open('map.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print({k: D['p'][k] for k, *_ in L}, sum(len(D['s'][l[0]]) for l in L))

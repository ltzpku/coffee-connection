"""把 panama_farms.json（庄园名单，含每条的来源）写进 index.html 的 #geo 数据：G.f['巴拿马']。
在仓库根目录运行：python3 tools/panama_farms.py  （需要 shapely；先有 map.json 里的产区边界）
庄园点只标在所属小产区之内，不是精确坐标；只有来源公布了坐标的才用原坐标。只查到省一级的不给点。"""
import json,re,math
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
F=json.load(open('tools/panama_farms.json'));D=json.load(open('map.json'))['d']['巴拿马']
html=open('index.html').read();m=re.search(r'(id="geo">)(.*?)(</script>)',html,re.S);G=json.loads(m[2]);R={r[0]:r for r in G['r']['巴拿马']}
def poly(p):return unary_union([Polygon([tuple(map(float,q.split(','))) for q in s.strip('MZ').split('L')]).buffer(0) for s in re.findall(r'M[^M]+',p)])
A,B=R['卡尼亚斯戈尔达斯'],R['达连'];pa,pb=D['p'][A[0]],D['p'][B[0]];kx=(pb[0]-pa[0])/(B[1]-A[1]);ky=(pb[1]-pa[1])/(B[2]-A[2])
xy=lambda lon,lat:(pa[0]+kx*(lon-A[1]),pa[1]+ky*(lat-A[2]))
S={n:poly(p) for n,p in D['s'].items()};kids=lambda n:[r for r in R if R[r][5]==n]
groups={}
for f in F:assert f['region'] in R,f;groups.setdefault(f['region'],[]).append(f)
for n,L in groups.items():
    if n=='奇里基':continue
    g=S[n];c=Point(D['p'][n])
    if kids(n): # 只知道大区：放在大区里、小产区之外、离小产区不远的空处
        k=unary_union([S[x] for x in kids(n)]);g=g.intersection(k.buffer(.25)).difference(k.buffer(.02))
    g2=g.buffer(-.04);g=g2 if g2.area>.02 else g
    a,b,e,h=g.bounds;st=max(e-a,h-b)/45;C=[(a+i*st,b+j*st) for i in range(47) for j in range(47) if g.covers(Point(a+i*st,b+j*st))]
    P=[tuple(D['p'][n])]
    for f in L:
        p=xy(f['lon'],f['lat']) if f['lat'] else None
        if p and not S[n].buffer(.15).covers(Point(p)):print('坐标不在产区内',f['name'],n);p=None
        f['_p']=p
        if p:P.append(p)
    for f in L:
        if f['_p']:continue
        q=max(C,key=lambda q:min(math.dist(q,o) for o in P)-(.0 if not kids(n) else .8*math.dist(q,(c.x,c.y))));P.append(q);f['_p']=q
# 翡翠庄园是总称，点放在公司地址所在的 Palmira
for f in F:
    if f['name']=='翡翠庄园':f['_p']=S['帕尔米拉'].buffer(-.02).representative_point().coords[0]
def row(f):
    d=' · '.join(x for x in[f['alt'] and f['alt'].replace('-','–')+' 米',f['note']] if x);p=f.get('_p')
    return[f['name'],f['en'],f['region'],f['tier'],d,f['aliases'],f['owner']]+([round(p[0],3),round(p[1],3)] if p else [])
G.setdefault('f',{})['巴拿马']=[row(f) for f in F]
names=[f['name'] for f in F];assert len(names)==len(set(names)),[n for n in names if names.count(n)>1]
open('index.html','w').write(html[:m.start(2)]+json.dumps(G,ensure_ascii=False,separators=(',',':'))+html[m.end(2):]);print(len(F),sum(f['tier']==1 for f in F))
own={}
for f in F:
    for a in [f['name'],f['en']]+f['aliases']:own.setdefault(a.lower(),set()).add(f['name'])
print({k:v for k,v in own.items() if len(v)>1})

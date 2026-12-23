"""生成巴拿马产区（map.json 的边界 + index.html 的名单）。
边界数据：巴拿马 INEC 2010 普查的省 / 县 / 镇 / 居民点多边形，来自
https://github.com/justinelliotmeyers/official_panama_administrative_boundary_shapefile
放到 /tmp/{prv,dis,cor,lug}.{shp,dbf,shx,prj}；/tmp/b/map0.json 和 index0.html 是改动前（v0.3.0）的两个文件。
产区名单：SCAP（巴拿马精品咖啡协会）会员庄园所在地 + INEC 2014/15 咖啡普查 + MIDA 罗布斯塔产省。
小产区按居民点位置就近划分，是近似范围。需要 pyshp、shapely。"""
import shapefile,warnings,json,re;warnings.filterwarnings('ignore')
from shapely.geometry import shape,Point,MultiPolygon,box
from shapely.ops import unary_union,voronoi_diagram
from shapely import make_valid,set_precision,coverage_simplify
R='/home/user/coffee-connection/'
rd=lambda f:shapefile.Reader('/tmp/'+f,encoding='utf8')
V=lambda s:make_valid(shape(s))
prv={s.record['CODIGO']:V(s.shape) for s in rd('prv').shapeRecords()}
dis={s.record['CODIGO']:V(s.shape) for s in rd('dis').shapeRecords()}
cor={s.record['CODIGO']:V(s.shape) for s in rd('cor').shapeRecords()}
lug={}
for s in rd('lug').iterShapeRecords():
    if s.record['CODIGO'][:2]=='04':lug.setdefault((s.record['CODIGO'][:6],s.record['LUPO_NOMB'].replace(' (P)','')),[]).append(V(s.shape))
# 省 / 地区
P=[('科克莱','Coclé','科克莱省 · 罗布斯塔为主',['Cocle','Penonomé','Penonome','La Pintada'],prv['02'],''),
('贝拉瓜斯','Veraguas','贝拉瓜斯省',[],prv['09'],''),
('圣塔菲','Santa Fe','贝拉瓜斯省北部山区',['Santa Fé','Santa Fe de Veraguas','El Tute'],cor['090901'],'贝拉瓜斯'),
('恩戈贝-布格勒','Ngäbe-Buglé','原住民自治区',['Ngobe Bugle','Ngöbe-Buglé','Ngäbe','Comarca'],prv['12'],''),
('西巴拿马','Panamá Oeste','西巴拿马省 · 罗布斯塔为主',['Panama Oeste','Capira'],unary_union([dis[k] for k in('0801','0803','0804','0807','0809')]),''),
('科隆','Colón','科隆省 · 罗布斯塔为主',['Colon','Costa Abajo'],prv['03'],''),
('东巴拿马','Panamá Este','巴拿马省东部 · 罗布斯塔',['Panama Este','Chepo'],unary_union([dis['0805'],dis['0806']]),''),
('达连','Darién','达连省 · 罗布斯塔',['Darien'],unary_union([prv['05'],prv['11']]),''),
('博卡斯德尔托罗','Bocas del Toro','博卡斯德尔托罗省 · 罗布斯塔',['Bocas'],prv['01'],''),
('埃雷拉','Herrera','埃雷拉省 · 罗布斯塔',[],prv['06'],''),
('洛斯桑托斯','Los Santos','洛斯桑托斯省 · 罗布斯塔',[],prv['07'],'')]
BQ=dis['0404'];TA=unary_union([cor['040504'],cor['040512'],cor['040501'].intersection(box(-83,8.665,-82,9))]);RE=dis['0410']
D=[('奇里基','Chiriquí','奇里基省（大区）',['Chiriqui'],prv['04'],''),
('博克特','Boquete','巴鲁火山东坡 · 约 1000–2100 米',[],BQ,'奇里基'),
('沃尔坎','Volcán / Tierras Altas','巴鲁火山西坡 · 约 1200–2200 米',['Volcán','Volcan','Tierras Altas','Bugaba'],TA,'奇里基'),
('雷纳西米恩托','Renacimiento','靠近哥斯达黎加边境 · 约 1000–1900 米',[],RE,'奇里基'),
('奥尔尼托','Hornito','瓜拉卡县',['Hornitos','Gualaca'],cor['040802'],'奇里基')]
b,vo,cp,re_=['0404'],'040512','040504','0410'
S={'博克特':[
('哈拉米约','Jaramillo','博克特东侧 · 约 1300 米起',['Jaramillo Centro','Jaramillo Arriba','Jaramillo Abajo'],[('040405',x) for x in('JARAMILLO CENTRO','JARAMILLO ARRIBA','JARAMILLO ABAJO')]),
('阿尔托哈拉米约','Alto Jaramillo','博克特东侧 · 约 1500–1800 米',[],[('040405','ALTO JARAMILLO')]),
('拉因迪亚','La India','哈拉米约以东 · 约 1550–1800 米',['La India Vieja'],[('040405','LA INDIA VIEJA ABAJO'),('040405','LA INDIA VIEJA ARRIBA')]),
('帕尔米拉','Palmira','博克特西南 · 约 1100–1500 米',['Palmira Arriba','Palmira Centro'],[('040403',x) for x in('PALMIRA CENTRO','PALMIRA ARRIBA','PALMIRA ABAJO')]),
('卡尼亚斯韦德斯','Cañas Verdes','巴鲁火山东坡',['Canas Verdes'],[('040403','CANAS VERDES')]),
('沃尔坎西托','Volcancito','博克特以西 · 约 1450–1900 米',['Volcancito Arriba'],[('040401','VOLCANCITO')]),
('埃尔萨尔托','El Salto','博克特西北 · 约 1500–1780 米',[],[('040401','EL SALTO'),('040406','EL SALTO')]),
('阿尔托基尔','Alto Quiel','博克特西北 · 约 1500–2100 米',['Alto Kiel','Quiel'],[('040406','ALTO QUIEL')]),
('巴霍莫诺','Bajo Mono','博克特西北峡谷 · 约 1400–1750 米',[],[('040406','SAN RAMON O BAJO MONO')]),
('奥尔克塔','Horqueta','博克特以北 · 约 1600 米',['La Horqueta'],[('040406','LA HORQUETA')]),
('卡列洪塞科','Callejón Seco','博克特西北',['Callejon Seco'],[('040406','CALLEJON SECO')]),
('阿尔托利诺','Alto Lino','博克特以北',[],[('040406','ALTO LINO')]),
('帕洛阿尔托','Palo Alto','博克特东北 · 约 1300–1400 米',[],[('040406','PALO ALTO')]),
('洛斯纳兰霍斯','Los Naranjos','博克特镇北侧',[],[('040406','LOS NARANJOS'),('040406','BAJO LINO'),('040406','LOS LADRILLOS')]),
('下博克特','Bajo Boquete','博克特镇中心',['Boquete town'],[('040401','BAJO BOQUETE')]),
('上博克特','Alto Boquete','博克特以南',[],[('040404','ALTO BOQUETE')]),
('卡尔德拉','Caldera','博克特东南',[],[('040402','CALDERA'),('040402','CASITA DE PIEDRA'),('040402','LOS VARGAS')])],
'沃尔坎':[
('班比托','Bambito','沃尔坎与塞罗蓬塔之间的河谷',['Nuevo Bambito'],[(cp,'BAMBITO'),(cp,'ALTO LOS GUERRAS'),(cp,'ALTO TRIBALDO'),(cp,'NUEVO BAMBITO')]),
('帕索安乔','Paso Ancho','班比托以南 · 约 1560–1950 米',[],[(cp,'PASO ANCHO'),(vo,'PASO ANCHO'),(vo,'FINCA CARMEN ESTATE COFFE')]),
('塞罗蓬塔','Cerro Punta','约 1800 米以上',['Guadalupe'],[(cp,x) for x in('CERRO PUNTA','ENTRE RIOS','BARRIO GUADALUPE','LA GARITA','LAS NUBES','BAJO GRANDE')]),
('新瑞士','Nueva Suiza','塞罗蓬塔以南 · 约 1900–2130 米',[],[(cp,'NUEVA SUIZA'),(cp,'EL DESIERTO')]),
('沃尔坎镇','Volcán pueblo','沃尔坎镇及周边',['Volcán town','El Valle del Volcán'],[(vo,'VOLCAN'),(vo,'BELLA VISTA')]),
('新加利福尼亚','Nueva California','沃尔坎西北 · 约 1500 米',[],[(vo,'TISINGAL'),(vo,'ALTO TISINGAL'),(vo,'PALO SANTO')]),
('西拉德潘多','Silla de Pando','新加利福尼亚西北 · 约 1750 米',['Pando'],[(vo,'SILLA DE PANDO')]),
('洛斯波索斯','Los Pozos','新加利福尼亚以北 · 约 1900 米',['Mount Totumas','Totumas'],[(vo,'LOS POZOS')]),
('拉斯拉古纳斯','Las Lagunas','沃尔坎西南 · 约 1350–1700 米',['Lagunas de Volcán'],[(vo,'LAS LAGUNAS'),(vo,'LAGUNA CHICA')]),
('奎斯塔德皮耶德拉','Cuesta de Piedra','沃尔坎以南，海拔较低',[],[('040501','CUESTA DE PIEDRA'),(vo,'BIJAO'),(vo,'MACHO DE MONTE')])],
'雷纳西米恩托':[
('圣克拉拉','Santa Clara','约 1100–1500 米',[],[('041008','SANTA CLARA'),('041008','COTITO')]),
('皮耶德拉坎德拉','Piedra Candela','约 1250–1500 米，邻近阿米斯塔德国家公园',['Piedra de Candela','Candela'],[('041001','PIEDRA CANDELA')]),
('胡鲁通戈','Jurutungo','约 1850 米，邻近阿米斯塔德国家公园',['Nuguo'],[('041001','JURUTUNGO')]),
('里奥塞雷诺','Río Sereno','边境小镇一带',['Rio Sereno'],[('041001','RIO SERENO'),('041001','MIRAFLORES'),('041001','ALTAMIRA')]),
('蒙特利里奥','Monte Lirio','里奥塞雷诺东南',[],[('041004','MONTE LIRIO'),('041004','SAN ANTONIO')]),
('卡尼亚斯戈尔达斯','Cañas Gordas','西部边境',['Canas Gordas','El Copal'],[('041003','CANAS GORDAS'),('041003','COPAL'),('041003','LAS DELICIAS')]),
('普拉萨凯桑','Plaza Caisán','雷纳西米恩托东南',['Caisán','Caisan','Plaza de Caisán'],[('041005','PLAZA DE CAISAN'),('041005','CAISAN  ABAJO O CAISAN CENTRO'),('041005','CAISAN PRIMAVERA')])]}
allsub={}
for par,L in S.items():
    base={'博克特':BQ,'沃尔坎':TA,'雷纳西米恩托':RE}[par];seeds={}
    for n,en,area,al,ks in L:
        gs=[]
        for k in ks:
            assert k in lug,(k,[x for x in lug if x[0]==k[0]]);gs+=lug[k]
        seeds[n]=unary_union(gs)
    pts=[];own=[]
    from shapely import STRtree,segmentize
    for n,g in seeds.items():
        q=segmentize(g,.0012)
        for pg in getattr(q,'geoms',[q]):
            if pg.geom_type!='Polygon':continue
            for xy in pg.exterior.coords[:-1]:pts.append((round(xy[0],5),round(xy[1],5)));own.append(n)
    uq={};[uq.setdefault(p,o) for p,o in zip(pts,own)]
    from shapely.geometry import MultiPoint
    vd=voronoi_diagram(MultiPoint(list(uq)),envelope=base.envelope.buffer(.1))
    cells=list(vd.geoms);tr=STRtree(cells);grp={n:[] for n in seeds}
    for p,o in uq.items():
        i=[j for j in tr.query(Point(p)) if cells[j].covers(Point(p))]
        if i:grp[o].append(cells[i[0]])
    for n,g in seeds.items():
        t=unary_union(grp[n]).buffer(1e-6).intersection(g.buffer(.016)).intersection(base)
        t=t.difference(unary_union([v for m,v in seeds.items() if m!=n])).buffer(0)
        t=max(getattr(t,'geoms',[t]),key=lambda z:z.area) if len(L) else t
        allsub[n]=(par,t,seeds[n])
# 投影：沿用原地图的坐标（由已有的点反推）
old=json.load(open('/tmp/b/map0.json'));d=old['d']['巴拿马']
s0=open('/tmp/b/index0.html').read();G=json.loads(re.search(r'id="geo">(.*?)</script>',s0,re.S).group(1));O={r[0]:r for r in G['r']['巴拿马']}
a,b2=O['雷纳西米恩托'],O['科克莱'];pa,pb=d['p'][a[0]],d['p'][b2[0]]
import math
kx=(pb[0]-pa[0])/(b2[1]-a[1]);x0=pa[0]-kx*a[1];ks=[(O[n][2],d['p'][n][1]) for n in d['p']];ks.sort();ky=(ks[-1][1]-ks[0][1])/(ks[-1][0]-ks[0][0]);y0=ks[0][1]-ky*ks[0][0]
print('proj',kx,ky,[ (n,round(x0+kx*O[n][1]-d['p'][n][0],2),round(y0+ky*O[n][2]-d['p'][n][1],2)) for n in O])
XY=lambda x,y:(x0+kx*x,y0+ky*y)
def path(g,tol,dec,mina):
    g=g.simplify(tol);out=''
    for pg in getattr(g,'geoms',[g]):
        if pg.geom_type!='Polygon' or pg.area<mina:continue
        out+='M'+'L'.join('%g,%g'%tuple(round(v,dec) for v in XY(*c)) for c in pg.exterior.coords[:-1])+'Z'
    return out
rows=[];sh={};pt={}
def add(n,en,area,al,g,par,tol,dec,mina,p=None):
    p=p or g.representative_point();rows.append([n,round(p.x,3),round(p.y,3),en,area,par,[en.split(' / ')[0]]+[x for x in al if x!=en.split(' / ')[0]]]);sh[n]=path(g,tol,dec,mina);x,y=XY(p.x,p.y);pt[n]=[round(x,3),round(y,3)]
for n,en,area,al,g,par in P:add(n,en,area,al,g,par,.004,2,.001)
town={'博克特':Point(-82.44,8.78),'沃尔坎':Point(-82.641,8.785),'雷纳西米恩托':Point(-82.8,8.8),'奇里基':Point(-82.35,8.45)}
for n,en,area,al,g,par in D:add(n,en,area,al,g,par,.0008 if n!='奇里基' else .002,2,.0005,town.get(n))
for par,L in S.items():
    for n,en,area,al,ks in L:
        _,t,sd=allsub[n];big=max(getattr(sd,'geoms',[sd]),key=lambda z:z.area) if n not in('圣克拉拉','塞罗蓬塔') else unary_union(lug[ks[0]])
        p=big.representative_point();p=p if t.contains(p) else t.representative_point()
        add(n,en,area,al,t,par,.0004,3,0,p)
order=['奇里基','博克特','沃尔坎','雷纳西米恩托'];rows.sort(key=lambda r:0 if r[0]=='奇里基' else 1 if r[5]=='奇里基' else 2 if r[5] and r[5]!='贝拉瓜斯' else 3)
rank=[r[0] for r in rows];o2=sorted(rank,key=lambda n:{'奇里基':1,'博克特':2,'沃尔坎':2,'雷纳西米恩托':2,'奥尔尼托':2}.get(n,3 if n in allsub or n=='圣塔菲' else 0))
d['p']={n:pt[n] for n in rank};d['s']={n:sh[n] for n in o2};d['z']=70
d['d']=path(unary_union(list(prv.values())),.0025,2,.002)
old['d']['巴拿马']=d;json.dump(old,open(R+'map.json','w'),ensure_ascii=False,separators=(',',':'))
G['r']['巴拿马']=rows
cur=open(R+'index.html').read();m=re.search(r'(id="geo">)(.*?)(</script>)',cur,re.S);cur=cur[:m.start(2)]+json.dumps(G,ensure_ascii=False,separators=(',',':'))+cur[m.end(2):];open(R+'index.html','w').write(cur)
print(len(rows),{k:len(v) for k,v in sh.items()},len(d['d']));ns=[r[0] for r in rows];assert len(ns)==len(set(ns))

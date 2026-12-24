"""把 colombia_farms.json（庄园名单，含来源）写进 index.html 的 #geo 数据：G.f['哥伦比亚']。
在仓库根目录运行：python3 tools/colombia_farms.py
只列在省份下面，不标在地图上，所以不写坐标。重名的庄园在名字后面加庄主，名字必须全局唯一（App 按名字查庄园）。"""
import json,re,unicodedata
J=json.load(open('tools/colombia_farms.json'));F=J['farms']
html=open('index.html').read();m=re.search(r'(id="geo">)(.*?)(</script>)',html,re.S);G=json.loads(m[2]);R={r[0] for r in G['r']['哥伦比亚']}
def key(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c));return re.sub(r"[\s'’·\-.()]",'',s)
n={}
for f in F:
    assert f['region'] in R,f
    assert all(str(y) in J['coe_sources'] for y in f['coe']) and (f['src'] or f['coe']),f
    n[key(f['farm'])]=n.get(key(f['farm']),0)+1
def row(f):
    name=f['farm']+(f'（{f["owner"]}）' if n[key(f['farm'])]>1 else '')
    d=' · '.join(x for x in[f['town'],f['alt'] and f['alt'].replace('-','–')+' 米',f['note'],f['coe'] and '卓越杯获奖：'+'、'.join(map(str,f['coe']))] if x)
    return[name,f['farm'],f['region'],f['tier'],d,f['aliases'],f['owner']]
L=[row(f) for f in F];names=[key(r[0]) for r in L]+[key(r[0]) for c,l in G['f'].items() if c!='哥伦比亚' for r in l]
assert len(names)==len(set(names)),[x for x in names if names.count(x)>1]
G['f']['哥伦比亚']=L
open('index.html','w').write(html[:m.start(2)]+json.dumps(G,ensure_ascii=False,separators=(',',':'))+html[m.end(2):])
print(len(L),{r:sum(x[2]==r for x in L) for r in sorted(R)})

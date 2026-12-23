"""원본 PDF 텍스트와 산출물 대조: 조문번호, 별표 시작점, 글자 다중집합."""
import json,re,html,pymupdf
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parent.parent;d=pymupdf.open(R/'raw/규정집_20261222.pdf');regs=json.load(open(R/'tools/regs.json'))
NORM=str.maketrans({'․':'·','ᆞ':'·','・':'·','･':'·','‧':'·','ž':'·','➀':'①','➁':'②','➂':'③','ⓛ':'①','｢':'「','｣':'」','⌜':'「','⌟':'」'})
sq=lambda s:re.sub(r'\s+','',s)
bad=0
for r in regs:
    raw=[d[p-1].get_text().translate(NORM).replace('\uf000','').replace('\uffff','') for p in range(r['s'],r['e']+1)]
    full=''.join(raw)
    md=(R/f'docs/reg/{r["code"]}.md').read_text(); an=R/f'docs/annex/{r["code"]}.md'; an=an.read_text() if an.exists() else ''
    heads=set(re.findall(r'^### 제\s*(\d+)\s*조',md,re.M)); orig=set(re.findall(r'^\s*제\s*(\d+)\s*조\s*(?:의\s*\d+)?\s*\(',full,re.M))
    md2=re.sub(r'^---.*?---','',md,count=1,flags=re.S)
    out=html.unescape(md2+an).replace('\\','')
    a,b=Counter(sq(full)),Counter(sq(out)); miss=a-b
    # 머리말/꼬리말은 의도적 제외
    for t in raw:
        ls=[x for x in t.split('\n')]
        for x in ls:
            if re.search(r'/\s*1121\s*-',x) or x.strip()=='안양도시공사 규정집': miss-=Counter(sq(x))
    miss-=Counter({k:v*len(raw) for k,v in Counter('안양도시공사전략기획부개발사업1부종합운동장사업부'+sq('안양도시공사'+r['title'])).items()})
    n=sum(miss.values()); lost=sorted(orig-heads,key=int)
    if n or lost: bad+=1; print(r['code'],r['title'],'부족글자',n,dict(miss.most_common(6)),'원문에만 있는 조',lost[:20])
print('확인 필요',bad)

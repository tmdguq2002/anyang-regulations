"""규정집 PDF -> 규정별 마크다운(본문) + 별표·서식(PDF 조각 + 검색용 텍스트)."""
import pymupdf,re,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parent.parent; SRC=R/'raw/규정집_20261222.pdf'; D=R/'docs'
d=pymupdf.open(SRC); toc=d.get_toc()
for s in ('reg','annex','files'): shutil.rmtree(D/s,ignore_errors=True); (D/s).mkdir(parents=True)
regs=[];part=''
for l,n,s in toc:
    if l==1: part=n
    else:
        c,t=n.split(' ',1); regs.append(dict(code=c,title=t.strip(),part=part,s=s))
for i,r in enumerate(regs): r['e']=regs[i+1]['s']-1 if i+1<len(regs) else len(d)
def fixq(t,p):
    # 글꼴 매핑이 없는 따옴표(U+F000): 원본 화면으로 확인한 본문 쪽만 복원, 나머지는 공백
    q={55:'‘’',222:'“”',227:'“”',515:'“”',518:'“”'}.get(p)
    if q and t.count('\uf000')==2: t=t.replace('\uf000',q[0],1).replace('\uf000',q[1],1)
    return t.replace('\uf000',' ').replace('\uffff',' ')
def lines(p):
    pg=d[p-1];H=pg.rect.height;out=[]
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            t=fixq(''.join(s['text'] for s in l['spans']),p); y=l['bbox'][1]
            if y<74 or y>H-62:
                continue
            if t.strip(): out.append((t,l['bbox']))
    return out
ANX=re.compile(r'^\s*[\[［【<〈〔]\s*(별\s*표|별\s*지|서\s*식)[^\]］】>〉〕]*[\]］】>〉〕]')
CH=re.compile(r'^\s*제\s*(\d+)\s*(장|절|관)(의\s*\d+)?\s+\S'); ART=re.compile(r'^\s*제\s*(\d+)\s*조(?:의\s*(\d+))?\s*(\([^)]*\)?|제\d+조\(|<?삭제|【|\[)')
SUP=re.compile(r'^\s*부\s*칙\s*(<.*|〈.*|\(.*)?$'); HANG=re.compile(r'^\s*[①-⑳㉑-㉟]')
NUM=re.compile(r'^\s*\d{1,2}(의\d+)?\.\s*(?!\d)\S'); GA=re.compile(r'^\s*[가나다라마바사아자차카타파하]\.\s*\S'); PAR=re.compile(r'^\s*(\d{1,2}\)|[가-하]\)|[-○※•])\s*\S')
REV=re.compile(r'^\s*(제\s*정|개\s*정|일부\s*개정|전부\s*개정|전면\s*개정|폐\s*지)\s*\d{4}')
sq=lambda s:re.sub(r'\s+','',s)
esc=lambda s:s.replace('<','&lt;').replace('>','&gt;').replace('*','\\*').replace('~','\\~').replace('[','\\[').replace(']','\\]').replace('_','\\_')
def tight(t):
    t=re.sub(r'\s+',' ',t).strip(); w=t.split(' ')
    return ''.join(w) if len(w)>2 and all(len(x)==1 for x in w) else t
for r in regs:
    body=[];ann=[];cur=None
    for p in range(r['s'],r['e']+1):
        L=lines(p); started=cur is not None
        for t,b in L:
            m=ANX.match(t)
            # 별표/별지 표지는 짧은 단독 줄
            rest=t[m.end():].strip() if m else ''
            inline=bool(re.match(r'^(서식)?\s*(에|의|과|와|을|를|로|으로|및|또는|이|은|는|서식|,|·|호)',rest)) or (len(rest)>60 and rest[0] not in '<〈(（')
            if m and not inline and (cur is None or sq(m.group(0))!=sq(cur['id'])) :
                cur=dict(id=m.group(0).strip(),s=p,e=p,txt=[]); ann.append(cur)
            if cur is None: body.append((t,p))
            else:
                cur['e']=p; cur['txt'].append(t)
    # 본문
    paras=[];hist=[];last=0;insup=False;seen=False
    for t,p in body:
        if not seen and not CH.match(t) and not ART.match(t) and not SUP.match(t): hist.append(t.strip()); continue
        seen=True; k=None
        a=ART.match(t)
        if SUP.match(t): k='sup';insup=True
        elif CH.match(t) and not insup and len(t.strip())<45: k='ch'
        elif a:
            n=int(a.group(1))
            if insup: k='sart'
            elif last<=n<=last+3 : k='art'; last=n
        elif HANG.match(t):k='hang'
        elif NUM.match(t):k='num'
        elif GA.match(t):k='ga'
        elif PAR.match(t):k='par'
        if k or not paras or paras[-1][0] in('ch',): paras.append([k or 'p',t])
        else: paras[-1][1]+=t
    r['arts']=sum(1 for k,_ in paras if k=='art'); r['nums']=[int(ART.match(t).group(1)) for k,t in paras if k=='art']
    ttl=[h for h in hist]; h2=[]
    for h in ttl:
        if REV.match(h): h2.append(re.sub(r'\s+',' ',h))
        elif h2: h2[-1]+=' '+h
    r['enacted']=h2[0] if h2 else ''; r['latest']=h2[-1] if h2 else ''
    r['abolished']=any(re.match(r'폐\s*지',x) for x in h2)
    o=['---',f'title: "{r["code"]} {r["title"]}"',f'part: "{r["part"]}"',f'source_pages: "{r["s"]}-{r["e"]}"',f'latest_revision: "{r["latest"]}"','---','',f'# {r["title"]}','',
       f'<small>{r["part"]} · 사규번호 {r["code"]} · 원본 PDF {r["s"]}–{r["e"]}쪽</small>','']
    if r['abolished']: o+=['!!! warning "폐지된 사규입니다"','']
    if h2: o+=[f'??? note "제·개정 이력 ({len(h2)}건) — 최근: {esc(h2[-1])}"','']+[f'    - {esc(x)}' for x in h2]+['']
    if ann: o+=[f'[별표·서식 {len(ann)}건 보기](../annex/{r["code"]}.md){{ .md-button }}','']
    for k,t in paras:
        t=re.sub(r'[ \t]+',' ',t).strip()
        if k=='ch': o+=[f'## {esc(t)}','']
        elif k=='sup': o+=[f'## {esc(t)}','']
        elif k=='art':
            m=re.match(r'(제\s*\d+\s*조(?:의\s*\d+)?\s*(?:\([^)]*\))?)\s*(.*)',t,re.S)
            q=ART.match(t); aid='a'+q.group(1)+('-'+q.group(2) if q.group(2) else '')
            o+=[f'### {esc(m.group(1).strip())} {{ #{aid} }}','']+([esc(m.group(2)),''] if m.group(2) else [])
        else:
            cls={'num':'n1','ga':'n2','par':'n3'}.get(k)
            t=esc(t)
            if k in('num',): t=re.sub(r'^(\d+(?:의\d+)?)\.',r'\1\\.',t)
            if k=='par': t=re.sub(r'^-','\\-',t)
            o+=[t+(f'\n{{: .{cls} }}' if cls else ''),'']
    (D/'reg'/f'{r["code"]}.md').write_text('\n'.join(o),encoding='utf8')
    if ann:
        a=['---',f'title: "{r["code"]} 별표·서식"','---','',f'# {r["title"]} — 별표·서식','',f'[← 본문으로](../reg/{r["code"]}.md)','','표와 서식의 모양은 PDF가 기준입니다. 아래 텍스트는 검색용입니다.','']
        for i,x in enumerate(ann,1):
            fn=f'{r["code"]}-{i:02d}.pdf'; q=pymupdf.open(); q.insert_pdf(d,from_page=x['s']-1,to_page=x['e']-1); q.subset_fonts(); q.save(D/'files'/fn,garbage=4,deflate=True,use_objstms=1)
            head=' '.join(tight(ANX.sub('',t)) for t in x['txt'][:4]); head=re.sub(r'[<〈][^>〉]*[>〉]?','',head).strip()[:50]
            a+=[f'## {esc(x["id"])} {esc(head)} {{ #x{i} }}','',f'[PDF 열기 ({x["e"]-x["s"]+1}쪽)](../files/{fn}){{ .md-button }}','','??? abstract "검색용 텍스트"','']
            a+=['    '+esc(re.sub(r'\s+',' ',t).strip())+'  ' for t in x['txt']]+['']
        (D/'annex'/f'{r["code"]}.md').write_text('\n'.join(a),encoding='utf8')
    # 대조: 본문 원문 글자수 == md 글자수
    src=sq(''.join(t for t,_ in body)); got=sq(''.join(t for _,t in paras)+''.join(hist))
    r['annex']=[re.sub(r'\s+','',x['id']) for x in ann]; r['ok']=sorted(src)==sorted(got); r['ann']=len(ann); r['annp']=len({p for x in ann for p in range(x['s'],x['e']+1)})
    miss=[n for n in range(1,max(r['nums'] or [0])+1) if n not in r['nums']]
    r['miss']=miss
    print(r['code'],r['title'],'| 조',r['arts'],'누락번호',miss,'| 별표',r['ann'],f"{r['annp']}쪽",'| 글자대조',r['ok'],'| 최근',r['latest'][:40],'폐지' if r['abolished'] else '')
idx=['# 안양도시공사 규정집','','기준일: 2026. 12. 22. 개정 · 공식 효력은 원본 규정집이 우선합니다.','']
pp=None
for r in regs:
    if r['part']!=pp: pp=r['part']; idx+=['',f'## {pp}','','| 번호 | 규정 | 최근 제·개정 | 별표·서식 |','|---|---|---|---|']
    an=f'[{r["ann"]}건](annex/{r["code"]}.md)' if r['ann'] else '-'
    idx.append(f'| {r["code"]} | [{r["title"]}](reg/{r["code"]}.md){" (폐지)" if r["abolished"] else ""} | {esc(r["latest"][:45])} | {an} |')
(D/'index.md').write_text('\n'.join(idx),encoding='utf8')
json.dump(regs,open(R/'tools/regs.json','w'),ensure_ascii=False,indent=1)
print('TOTAL',len(regs),'조',sum(r['arts'] for r in regs),'별표·서식',sum(r['ann'] for r in regs),'annex쪽',sum(r['annp'] for r in regs),'대조실패',[r['code'] for r in regs if not r['ok']])

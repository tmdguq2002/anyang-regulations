"""규정집 PDF -> 규정별 마크다운(본문) + 별표·서식(PDF 조각 + 검색용 텍스트)."""
import pymupdf,re,json,shutil
from PIL import Image
from pathlib import Path
R=Path(__file__).resolve().parent.parent; SRC=R/'raw/규정집_20261222.pdf'; D=R/'docs'
d=pymupdf.open(SRC); toc=d.get_toc()
for s in ('img','files'): (D/s).mkdir(parents=True,exist_ok=True)  # 재사용: 규정집이 바뀌면 docs/img, docs/files를 지우고 실행
for s in ('reg','annex'): shutil.rmtree(D/s,ignore_errors=True); (D/s).mkdir(parents=True)
regs=[];part=''
for l,n,s in toc:
    if l==1: part=n.replace('․','·')
    else:
        c,t=n.translate(str.maketrans('․・','··')).split(' ',1); regs.append(dict(code=c,title=t.strip(),part=part,s=s))
for i,r in enumerate(regs): r['e']=regs[i+1]['s']-1 if i+1<len(regs) else len(d)
NORM=str.maketrans({'․':'·','ᆞ':'·','・':'·','･':'·','‧':'·','ž':'·','➀':'①','➁':'②','➂':'③','ⓛ':'①','｢':'「','｣':'」','⌜':'「','⌟':'」'})
def fixq(t,p):
    t=t.translate(NORM); t=re.sub(r'(?<=승진)[^가-힣\s,.·](?=전보)','·',t)
    # 글꼴 매핑이 없는 따옴표(U+F000): 원본 화면으로 확인한 본문 쪽만 복원, 나머지는 공백
    q={55:'‘’',222:'“”',227:'“”',515:'“”',518:'“”'}.get(p)
    if q and t.count('\uf000')==2: t=t.replace('\uf000',q[0],1).replace('\uf000',q[1],1)
    return t.replace('\uf000',' ').replace('\uffff',' ')
# 본문 안의 계산식·표: 원본 모양 그대로 이미지로 (쪽: 위, 아래)
FIG={134:(498,568),135:(200,258),522:(316,490)}
def lines(p):
    pg=d[p-1];H=pg.rect.height;out=[]
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            t=fixq(''.join(s['text'] for s in l['spans']),p); y=l['bbox'][1]
            if (y<74 or y>H-62) and not re.search(r'[\[［]\s*별\s*[지표]',t):  # 쪽 맨 위 서식 제목은 유지
                continue
            if t.strip(): out.append((t,l['bbox']))
    return out
ANX=re.compile(r'^\s*(?:■\s*임·?직원\s*행동강령\s*)?\[?[\[［【<〈〔]\s*(별\s*표|별\s*지|서\s*식)[^\]］】>〉〕]*[\]］】>〉〕]')
CH=re.compile(r'^\s*제\s*(\d+)\s*(장|절|관)(의\s*\d+)?\s+\S'); ART=re.compile(r'^\s*제\s*(\d+)\s*조(?:의\s*(\d+)|(\d+)(?=\())?\s*(\([^)]*\)?|제\d+조\(|<?삭제|【|\[)')
SUP=re.compile(r'^\s*부\s*칙\s*(<.*|〈.*|\(.*)?$'); HANG=re.compile(r'^\s*[①-⑳㉑-㉟]')
NUM=re.compile(r'^\s*\d{1,2}(의\d+)?\.\s*(?!\d)\S'); GA=re.compile(r'^\s*[가나다라마바사아자차카타파하]\.\s*\S'); PAR=re.compile(r'^\s*(\d{1,2}\)|[가-하]\)|[-○※•])\s*\S')
REV=re.compile(r'^\s*(제\s*정|개\s*정|일부\s*개정|전부\s*개정|전면\s*개정|폐\s*지)\s*\d{4}')
sq=lambda s:re.sub(r'\s+','',s)
esc=lambda s:s.replace('<','&lt;').replace('>','&gt;').replace('*','\\*').replace('[','\\[').replace(']','\\]').replace('_','\\_')
def shot(x,p,fn):
    if (D/'img'/fn).exists(): return Image.open(D/'img'/fn).size
    pg=d[p-1];R0=pg.rect;top,bot=(71 if any(l[1][1]<74 for l in lines(p)) else 79),R0.height-58
    if p==x['s'] and x['y0']: top=x['y0']
    if p==x['e'] and x['y1'] and x['y1']-top>50: bot=x['y1']
    pm=pg.get_pixmap(dpi=150,clip=pymupdf.Rect(0,top,R0.width,bot)); im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
    # 여백 잘라내기
    bb=im.convert('L').point(lambda v:255 if v<235 else 0).getbbox()
    if bb: im=im.crop((max(0,bb[0]-24),max(0,bb[1]-20),min(im.width,bb[2]+24),min(im.height,bb[3]+20)))
    im.save(D/'img'/fn,'WEBP',quality=72,method=4); return im.size
def atitle(x):
    L=[ANX.sub('',x['txt'][0])]+x['txt'][1:40]; out=''
    for t in L:
        t=re.sub(r'[<〈][^>〉]*[>〉]?','',t); t=re.sub(r'[(（][^)）]*(관련|개정|신설)[^)）]*[)）]?','',t).strip()
        if not re.search(r'[가-힣A-Za-z]',t):
            if out: break
            continue
        if re.search(r'^\d{4}\.|(개정|신설)\s*\d{4}',t): continue
        if t.startswith('['): continue
        if len(t)==1: out+=t; continue
        if out: break
        out=tight(t); break
    w=out.split(' ')
    if len(w)>2 and sum(len(k)==1 for k in w)/len(w)>=.6: out=''.join(w)
    out=re.sub(r'^년월일제(회|호)','',out)
    return '' if out in ('구분','안양도시공사','상가','징계사유') else out[:40]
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
            num=lambda x:re.sub(r'\(.*|[^\d가-힣의-]','',sq(x))
            if m and not inline and not (r['code']=='040102' and num(m.group(0)) in {num(a['id']) for a in ann}) and (cur is None or sq(m.group(0))!=sq(cur['id'])) :
                H=d[p-1].rect.height
                if cur is not None and cur['e']==p and b[1]>H*.3: cur['y1']=b[1]-5
                cur=dict(id=re.sub(r'^\s*■[^\[]*','',m.group(0)).strip(),s=p,e=p,txt=[],y0=b[1]-5 if b[1]>H*.3 else None,y1=None); ann.append(cur)
            if cur is None and p in FIG and FIG[p][0]<b[1]<FIG[p][1]:
                if body and body[-1][0].startswith('\ue000') and body[-1][1]==p: body[-1]=(body[-1][0]+t,p)
                else: body.append(('\ue000'+t,p))
            elif cur is None: body.append((t,p))
            else:
                cur['e']=p; cur['txt'].append(t)
    # 본문
    paras=[];hist=[];last=0;insup=False;seen=False
    for t,p in body:
        if not seen and not CH.match(t) and not ART.match(t) and not SUP.match(t): hist.append(t.strip()); continue
        seen=True; k=None
        a=ART.match(t)
        if t.startswith('\ue000'): k='fig'; t=f'{p}'+t
        elif SUP.match(t): k='sup';insup=True
        elif CH.match(t) and not insup and len(t.strip())<45: k='ch'
        elif a:
            n=int(a.group(1))
            if insup: k='sart'
            elif last<=n<=last+3 : k='art'; last=n
        elif HANG.match(t):k='hang'
        elif NUM.match(t):k='num'
        elif GA.match(t):k='ga'
        elif PAR.match(t):k='par'
        if k or not paras or paras[-1][0] in('ch','fig'): paras.append([k or 'p',t])
        else: paras[-1][1]+=t
    r['arts']=sum(1 for k,_ in paras if k=='art'); r['nums']=[int(ART.match(t).group(1)) for k,t in paras if k=='art']
    ttl=[h for h in hist]; h2=[]
    for h in ttl:
        if REV.match(h): h2.append(re.sub(r'\s+',' ',h))
        elif h2: h2[-1]+=' '+h
    r['enacted']=h2[0] if h2 else ''; r['latest']=h2[-1] if h2 else ''
    r['abolished']=any(re.match(r'폐\s*지',x) for x in h2)
    o=['---',f'title: "{r["title"]}"','hide: [navigation]',f'part: "{r["part"]}"',f'source_pages: "{r["s"]}-{r["e"]}"',f'latest_revision: "{r["latest"]}"','---','',f'# {r["title"]}','',
       f'<small>{r["part"]} · 사규번호 {r["code"]} · 원본 {r["s"]}–{r["e"]}쪽</small>','']
    if r['abolished']: o+=['!!! warning "폐지된 사규입니다"','']
    if h2: o+=[f'??? note "제·개정 이력 ({len(h2)}건) — 최근: {esc(h2[-1])}"','']+[f'    - {esc(x)}' for x in h2]+['']
    for k,t in paras:
        t=re.sub(r'[ \t]+',' ',t).strip()
        if k=='fig':
            pg,alt=t.split('\ue000'); pg=int(pg); fn=f'body-{pg}.webp'; q=d[pg-1]; pm=q.get_pixmap(dpi=170,clip=pymupdf.Rect(40,FIG[pg][0],q.rect.width-30,FIG[pg][1])); Image.frombytes('RGB',(pm.width,pm.height),pm.samples).save(D/'img'/fn,'WEBP',quality=80)
            o+=[f'![{esc(alt)}](../img/{fn}){{ .page width={pm.width} height={pm.height} loading=lazy }}','']; continue
        if k=='ch': o+=[f'## {esc(t)}','']
        elif k=='sup': o+=[f'## {esc(t)}','']
        elif k=='art':
            m=re.match(r'(제\s*\d+\s*조(?:의\s*\d+|\d+(?=\())?\s*(?:\([^)]*\))?)\s*(.*)',t,re.S)
            q=ART.match(t); sfx=q.group(2) or q.group(3); aid='a'+q.group(1)+('-'+sfx if sfx else '')
            o+=[f'### {esc(m.group(1).strip())} {{ #{aid} }}','']+([esc(m.group(2)),''] if m.group(2) else [])
        else:
            cls={'num':'n1','ga':'n2','par':'n3'}.get(k)
            t=esc(t)
            if k in('num',): t=re.sub(r'^(\d+(?:의\d+)?)\.',r'\1\\.',t)
            if k=='par': t=re.sub(r'^-','\\-',t)
            o+=[t+(f'\n{{: .{cls} }}' if cls else ''),'']
    (D/'reg'/f'{r["code"]}.md').write_text('\n'.join(o),encoding='utf8')
    if ann:
        a=['---',f'title: "{r["title"]} 별표·서식"','hide: [navigation]','---','',f'# {r["title"]} 별표·서식','',f'[← {r["title"]} 본문으로](../reg/{r["code"]}.md)','']
        for i,x in enumerate(ann,1):
            fn=f'{r["code"]}-{i:02d}'; pf=D/'files'/f'{fn}.pdf'
            if not pf.exists(): q=pymupdf.open(); q.insert_pdf(d,from_page=x['s']-1,to_page=x['e']-1); q.subset_fonts(); q.save(D/'files'/f'{fn}.pdf',garbage=4,deflate=True,use_objstms=1)
            idt=re.sub(r'\s+',' ',x['id']).strip('[]［］<>〈〉【】〔〕 '); x['t']=atitle(x)
            a+=[f'## {esc(idt)} <small>{esc(x["t"])}</small> {{ #x{i} }}','',f'[PDF로 열기·인쇄 ({x["e"]-x["s"]+1}쪽)](../files/{fn}.pdf){{ .pdf }}','']
            for k,p in enumerate(range(x['s'],x['e']+1),1):
                w,h=shot(x,p,f'{fn}-{k}.webp')
                a+=[f'![{esc(idt)} {k}쪽](../img/{fn}-{k}.webp){{ .page width={w} height={h} loading=lazy }}','']
            a+=['??? abstract "글자로 보기 (복사·검색용)"','','    '+' '.join(esc(re.sub(r'\s+',' ',t).strip()) for t in x['txt']),'']
        r['annex_t']=[x['t'] for x in ann]
        (D/'annex'/f'{r["code"]}.md').write_text('\n'.join(a),encoding='utf8')
    # 대조: 본문 원문 글자수 == md 글자수
    src=sq(''.join(t.replace('\ue000','') for t,_ in body)); got=sq(''.join(t.split('\ue000')[-1] for _,t in paras)+''.join(hist))
    r['annex']=[re.sub(r'\s+','',x['id']) for x in ann]; r['ok']=sorted(src)==sorted(got); r['ann']=len(ann); r['annp']=len({p for x in ann for p in range(x['s'],x['e']+1)})
    miss=[n for n in range(1,max(r['nums'] or [0])+1) if n not in r['nums']]
    r['miss']=miss
    print(r['code'],r['title'],'| 조',r['arts'],'누락번호',miss,'| 별표',r['ann'],f"{r['annp']}쪽",'| 글자대조',r['ok'],'| 최근',r['latest'][:40],'폐지' if r['abolished'] else '')
def day(t):
    m=re.search(r'(\d{4})\.\s*(\d+)\.\s*(\d+)',t); return f'{m[1]}.{int(m[2]):02d}.{int(m[3]):02d}' if m else ''
idx=['---','title: 홈','hide: [navigation, toc]','---','','# 안양도시공사 규정집','','기준일: 2026. 12. 22. 개정 · 참고용으로 정리한 비공식 사본이며, 공식 효력은 원본 규정집이 우선합니다.','','<div class="parts" markdown>','']
pp=None
for r in regs:
    if r['part']!=pp:
        if pp: idx+=['</div>','']
        pp=r['part']; idx+=['<div class="part" markdown>','',f'## {pp}','']
    sub=' .sub' if len(r['code'])==6 else ''
    idx+=[f'[{r["title"]}{" (폐지)" if r["abolished"] else ""} <span>{day(r["latest"])}</span>](reg/{r["code"]}.md){{ .row{sub} }}','']
idx+=['</div>','','</div>','']
(D/'index.md').write_text('\n'.join(idx),encoding='utf8')
# 편별 목록 화면 (상단 메뉴에서 연결)
shutil.rmtree(D/'part',ignore_errors=True); (D/'part').mkdir()
for n,pt in enumerate(dict.fromkeys(r['part'] for r in regs),1):
    o=['---',f'title: "{pt}"','hide: [navigation, toc]','---','',f'# {pt}','','<div class="parts one" markdown>','']
    for r in regs:
        if r['part']!=pt: continue
        sub=' .sub' if len(r['code'])==6 else ''
        o+=[f'[{r["title"]}{" (폐지)" if r["abolished"] else ""} <span>{day(r["latest"])}</span>](../reg/{r["code"]}.md){{ .row{sub} }}','']
    (D/'part'/f'{n}.md').write_text('\n'.join(o+['</div>','']),encoding='utf8')
json.dump(regs,open(R/'tools/regs.json','w'),ensure_ascii=False,indent=1)
print('TOTAL',len(regs),'조',sum(r['arts'] for r in regs),'별표·서식',sum(r['ann'] for r in regs),'annex쪽',sum(r['annp'] for r in regs),'대조실패',[r['code'] for r in regs if not r['ok']])

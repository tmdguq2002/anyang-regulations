"""convert.py 다음에 실행: 조문/규정/별표 링크, 역링크, 그래프 데이터 생성."""
import json,re
from collections import defaultdict,Counter
from pathlib import Path
R=Path(__file__).resolve().parent.parent;D=R/'docs';regs=json.load(open(R/'tools/regs.json'));by={r['code']:r for r in regs}
heads={r['code']:set(re.findall(r'\{ #(a[\d-]+) \}',(D/f'reg/{r["code"]}.md').read_text())) for r in regs}
def pat(t):
    t=re.sub(r'[․・·]','·',re.sub(r'\s+','',t)); return r'\s*'.join('[․・·ᆞ]' if c=='·' else re.escape(c) for c in t)
names=sorted(((r['title'].replace('안양도시공사 ',''),r['code']) for r in regs),key=lambda x:-len(x[0]))
names=[(n,c) for n,c in names if c!='01']+[('안양도시공사 설립 및 운영 조례','01')]
NAME='|'.join(f'(?P<n{c}>{pat(n)})' for n,c in sorted(names,key=lambda x:-len(x[0])))
PLAIN=re.sub(r'\(\?P<n\d+>','(?:',NAME)
# 따옴표 없이 쓰인 법령 이름
BARE=['성폭력방지 및 피해자 보호 등에 관한 법률','집합건물의 소유 및 관리에 관한 법률','기간제 및 단시간근로자 보호 등에 관한 법률','상가건물 임대차보호법','주택공급에 관한 규칙','양성평등기본법','건설기술진흥법','근로기준법','지방공기업법','전자정부법','형사소송법','지방세법','민법']
SFX=r'(?:\s*(?:시행령|시행규칙))'
TOK=re.compile(rf"""(?P<law>[「『“”"‘'](?!\s*(?:안양도시공사\s*)?(?:{PLAIN})\s*[」』”"’'])(?P<ln>[가-힣·ㆍ\s]{{1,45}}?(?:법|법률|령|규칙|규정|조례){SFX}?)\s*[」』”"’'](?:\s*\(\s*이하[^)]*\))?(?P<ls>{SFX}[」]?)?)"""
 rf"""|(?P<bare>(?<![가-힣])(?:{'|'.join(pat(x) for x in BARE)})(?P<bs>{SFX})?)"""
 rf"""|(?P<same>(?<![가-힣])(?:같은|동)\s*법(?:률)?(?P<ss>{SFX})?(?=\s*제\s*\d))"""
 rf"""|(?P<ali>(?<![가-힣])(?:법|영|공급규칙)(?P<as>{SFX})?(?=\s*제?\s*\d+\s*조))"""
 rf"""|(?P<name>(?<![가-힣])(?:안양도시공사\s*|공사\s*)?(?:{NAME}|(?P<n01b>설립\s*및\s*운영\s*조례))(?![가-힣]*위원회))"""
 r"""|(?P<art>제\s*(?P<a>\d+)\s*조(?:의\s*(?P<b>\d+)(?!\s*[항호])|(?P<b2>\d+)(?=\())?)"""
 r"""|(?P<rng>(?<=[~∼～\-–])\s*(?P<ra>\d+)\s*조(?:의\s*(?P<rb>\d+))?|(?<=부터)\s*(?P<ra2>\d+)\s*조|(?<=내지)\s*(?P<ra3>\d+)\s*조|(?<=[\s(]법)\s*(?P<ra4>\d+)\s*조)"""
 r"""|(?P<anx>별표\s*(?:제?\s*(?P<t>\d+(?:의\s*\d+|-\d+)?)\s*호?)?|별지\s*제?\s*(?P<f>\d+(?:의\s*\d+|-\d+)?)\s*호(?:의\s*(?P<f2>\d+))?(?:\s*서식)?|(?:(?<=및 )|(?<=또는 )|(?<=\[))제\s*(?P<f3>\d+(?:-\d+)?)\s*호\s*서식)""")
# 법령 이름 -> 국가법령정보센터 주소 (이름이 실제로 있는지 확인하고 tools/laws.json 에 저장)
import html,urllib.parse,urllib.request
LF=R/'tools/laws.json';LAWS=json.loads(LF.read_text()) if LF.exists() else {}
key=lambda n:re.sub(r'[\sㆍ·」]','',n)
def lawurl(n):
    k=key(n)
    if k not in LAWS:
        LAWS[k]=None
        for kind in (['자치법규','법령'] if k.startswith('안양시') else ['법령']):
            u=f'https://www.law.go.kr/{urllib.parse.quote(kind)}/{urllib.parse.quote(k)}'
            t=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40).read().decode('utf8','ignore')
            m=re.search(r'<title>(.*?)</title>',t,re.S); ti=html.unescape(m[1]).split('>')[0].strip() if m else ''
            if ti and '법제처' not in ti: LAWS[k]=dict(url=u,title=ti); break
    return LAWS[k]
def aliases(md):
    o={}
    for m in re.finditer(r'[「]([^」]{2,45})[」]\s*\(\s*이하\s*[“”"‘\'「]?\s*(법|영|공급규칙|[가-힣]{1,8}법)\s*[“”"’\'」]?\s*이?라',md): o.setdefault(m[2],m[1])
    return o
review=[];ext=[];dangling=[];nolaw=Counter()
GAP=re.compile(r'^(?:[\s,·․ㆍ~∼～\\\-–]|제\s*\d+\s*[장절]|의\s*규정(?=\s*(?:제|$))|에(?=\s*$)|단서|본문|전단|후단|각\s*호|[가-하]목|(?:의)?(?=제\s*\d+항)|제\s*\d+\s*항|제\s*\d+\s*호(?:의\s*\d+)?|및|또는|내지|부터|까지|와|과|제\d+항|제\d+호|각\s*호|의|」|』|”|"|\([^)]*\))*$')
EXT=re.compile(r'(」|』|법|법률|시행령|시행규칙|영|령|규칙|조례|규정|내규|정관|지침|기준|요령|계약서|강령|헌법)$'); SELF=re.compile(r'(?:^|[^가-힣])(이|본|동)\s*(규정|내규|강령|정관|조례)$')
def anxkey(m):
    if m['f3']: return '별지제'+m['f3']+'호'
    if m['f']: return '별지제'+re.sub(r'\s','',m['f'])+'호'+('의'+m['f2'] if m['f2'] else '')
    return '별표'+(re.sub(r'\s','',m['t']) if m['t'] else '')
def anxmap(r):
    o={}
    for i,x in enumerate(r.get('annex',[]),1):
        k=re.sub(r'\(.*','',x); k=re.sub(r'[^\d가-힣-]','',k); k=re.sub(r'^별지(?=\d)','별지제',k); k=re.sub(r'^별표제?(\d+)호?',r'별표\1',k); k=re.sub(r'^(별지제?[\d-]+호(?:의\d+)?).*',r'\1',k).replace('별지제','별지제'); o.setdefault(k,i)
    return o
FORCE={('040101','조 및 공사 '):('x',None),('0409','안전관리자와 '):('l','산업안전보건법')}  # 문맥으로만 알 수 있는 곳
edges=Counter();back=defaultdict(list);stat=Counter();samples=[]
for r in regs:
    c=r['code'];f=D/f'reg/{c}.md';out=[];art=None;sup=False;am=anxmap(r);hdr=0;src=f.read_text();AL=aliases(src); AL.update({'0703':{'법':'주택법'}}.get(c,{}));amend=False
    for ln in src.split('\n'):
        if ln.startswith('---'): hdr+=1
        if ln.startswith('#'):
            m=re.match(r'### (제\s*\d+\s*조(?:의\s*\d+)?).*\{ #(\S+) \}',ln); art=(re.sub(r'\s','',m[1]),m[2]) if m else art
            if re.match(r'## 부\s*칙',ln): sup=True;art=('부칙',None)
            out.append(ln);continue
        if hdr<2 or not ln.strip() or ln.startswith(('![','{:','???','    ','!!!','<small','[별표·서식')): out.append(ln);continue
        res='';pos=0;last=None;lend=-1;done=set();lawbase=None;amend=sup and bool(re.search(r'일부를\s*다음과\s*같이',ln))
        for m in TOK.finditer(ln):
            before=ln[:m.start()]; txt=m[0]; url=None
            if m['law'] or m['bare'] or m['same'] or m['ali']:
                if m['law']: nm=m['ln']; sf=m['ls']; nm=AL.get(key(nm),nm) if key(nm).endswith('법') else next((v+k2 for k,v in AL.items() for k2 in ('시행령','시행규칙') if key(nm)==k+k2),nm)
                elif m['bare']: nm=re.sub(SFX+'$','',m['bare']); sf=m['bs']
                elif m['same']: nm=lawbase; sf=m['ss']
                else: k=re.match('공급규칙|법|영',m['ali'])[0]; nm=AL.get(k); sf=m['as']
                if nm and not m['same']: lawbase=re.sub(SFX+'$','',nm)
                if m['ali'] and not nm: nolaw[c,ln[max(0,m.start()-20):m.end()+10]]+=1
                last=('l',nm+(sf or '')) if nm else ('x',None); lend=m.end(); continue
            if m['name']:
                tc='01' if m['n01b'] else next(k[1:] for k,v in m.groupdict().items() if k[0]=='n' and k[1:].isdigit() and v)
                if re.search(r'(공무원|국가|지방|표준)\s*$',before): last=('x',None);lend=m.end();continue
                last=('r',tc);lend=m.end()
                if tc!=c:
                    if tc not in done: url=f'{tc}.md';done.add(tc)
                    edges[c,tc]+=1
                    if art and (art[0],art[1]) not in back[tc,c]: back[tc,c].append(art)
                    if len(samples)<4000: samples.append((c,tc,before[-14:]+'['+txt+']'))
            elif m['art'] or m['rng']:
                b=re.sub(r'(\s*\([^()]*\))+\s*$','',before).rstrip(); gap=ln[lend:m.start()] if lend>=0 else None
                if (c,before[-7:]) in FORCE: tgt=FORCE[c,before[-7:]]
                elif gap is not None and GAP.match(gap): tgt=last
                elif m['rng']: tgt=('x',None)
                elif re.search(r'(?:^|[^가-힣])(?:당\s*규정|시행내규|내규)$',b): tgt=('r',c)
                elif sup and not amend and re.search(r'(?:다만|단),$',b): tgt=('r',c)
                elif SELF.search(b) or (c=='040102' and b.endswith('행동강령')): tgt=('r',c)
                elif r['title'].endswith('시행내규') and len(c)==6 and c[:4] in by and re.search(r'(?:^|[^가-힣])규정$',b) and not sup:
                    tgt=('r',c[:4]);edges[c,c[:4]]+=1;stat['상위규정']+=1
                    if art and art not in back[c[:4],c]: back[c[:4],c].append(art)
                elif EXT.search(b): tgt=('x',None)
                else: tgt=('r',c) if not sup else ('x',None)
                if c=='0703' and art and art[1]=='a84' and m.start()==0: tgt=('x',None)   # 제목이 '제84조제85조(…)'인 곳
                last=tgt;lend=m.end()
                no=m['a'] or m['ra'] or m['ra2'] or m['ra3'] or m['ra4']; su=m['b'] or m['b2'] or m['rb']; aid='a'+no+('-'+su if su else '')
                if tgt and tgt[0]=='l':
                    L=lawurl(tgt[1])
                    if L: url=L['url']+'/'+urllib.parse.quote(f'제{no}조'+(f'의{su}' if su else ''))+'){ .law target=_blank rel=noopener title="'+L['title']+' 제'+no+'조'+(f'의{su}' if su else '')+'" }'; stat['법령']+=1
                    else: nolaw[c,tgt[1]]+=1
                if tgt[0]=='r' and aid not in heads[tgt[1]] and not amend: dangling.append((c,art and art[0],tgt[1],before[-22:]+txt+ln[m.end():m.end()+8]))
                if tgt[0]=='r' and aid in heads[tgt[1]] and not (tgt[1]==c and art and art[1]==aid):
                    url=(f'{tgt[1]}.md' if tgt[1]!=c else '')+f'#{aid}'; stat['조문']+=1; review.append((c,tgt[1],before[-32:]+'«'+txt.strip()+'»'+ln[m.end():m.end()+10]))
            else:
                key_=anxkey(m); g2=ln[lend:m.start()] if lend>=0 else None; tc=c; M=am
                near=g2 is not None and re.fullmatch(r'(?:[\s“”"’\[〔(」]|및|의|제\s*\d+\s*[조항호])*',g2)
                if last and last[0]=='r' and last[1]!=c and near: tc=last[1]; M=anxmap(by[tc])   # 다른 규정의 별표
                i=M.get(key_)
                if not i and key_=='별표' and sum(k.startswith('별표') for k in M)==1: i=M.get('별표1')
                if (last and last[0] in 'lx' and near) or re.search(r'(?:시행령|시행규칙|규칙|지침|고시\)?)[\s’”」의]*[“"\[〔(]?\s*$',before):
                    ext.append((c,before[-45:]+'«'+txt+'»')); i=None   # 외부 법령·지침의 별표
                if i and not sup: url=f'../annex/{tc}.md#x{i}';stat['별표']+=1
                elif not sup: stat['별표미연결']+=1
            if url: lead=txt[:len(txt)-len(txt.lstrip())]; res+=ln[pos:m.start()]+lead+f'[{txt.strip()}]({url}'+('' if url.endswith('}') else ')')+txt[len(txt.rstrip()):];pos=m.end()
        out.append(res+ln[pos:])
    r['_md']='\n'.join(out)
for r in regs:
    c=r['code'];o=['','## 연결된 사규 { #links }','']
    up=by.get(c[:4]) if len(c)==6 else None; down=[x for x in regs if len(c)==4 and len(x['code'])==6 and x['code'].startswith(c)]
    lk=lambda x:f'[{x["title"]}]({x["code"]}.md)'
    if up:o+=[f'- **상위 규정:** {lk(up)}']
    if down:o+=['- **하위 내규:** '+' · '.join(map(lk,down))]
    to=[by[t] for (a,t) in edges if a==c]
    if to:o+=['- **이 사규가 인용:** '+' · '.join(map(lk,to))]
    fr=[(by[s],v) for (t,s),v in back.items() if t==c]
    if fr:
        o+=['- **이 사규를 인용한 곳:**']
        for s,v in fr:o+=[f'    - {lk(s)}: '+', '.join(f'[{n}]({s["code"]}.md#{a})' if a else n for n,a in v[:12])]
    o+=['',f'[그래프에서 보기](../graph.md?focus={c})'.replace('.md?focus=','/?focus=') if False else '']
    (D/f'reg/{c}.md').write_text(r['_md']+'\n'.join(o),encoding='utf8')
REVT=re.compile(r'&lt;\s*(?:(?:개정|신설|삭제|본조|전문|본항|종전|제목|전부|일부)[^&]*?)&gt;|\\\[(?:본조|전문|제목|종전|본항|개정|신설)[^\]]*?\\\]|〔(?:본조|전문|제목|종전|본항)[^〕]*〕')
def dress(r,md):
    # 읽기용 구조: 조 단위 묶음, 개정표시 흐리게, 항 내어쓰기, 부칙 접기, 별표 목록
    top,_,rest=md.partition('\n## 연결된 사규'); out=[];sup=[];ins=False;hdr=0;op=False
    def close():
        nonlocal op
        if op: out.extend(['','</section>','']); op=False
    for ln in top.split('\n'):
        if ln.startswith('---') and hdr<2: hdr+=1; out.append(ln); continue
        if hdr>=2 and not ln.startswith(('    ','???')):
            ln=REVT.sub(lambda m:'<span class="rev">'+m[0].replace('&lt;','‹').replace('&gt;','›').strip()+'</span>',ln)
        if re.match(r'## 부\s*칙',ln): close(); ins=True; sup.append('**'+ln[3:].strip()+'**'); continue
        if ln=='---': close(); ins=False; continue
        if ins:
            if ln.startswith('### '): ln='**'+re.sub(r'\s*\{ #.*\}$','',ln[4:])+'**'
            sup.append(ln); continue
        if ln.startswith('## '):
            close()
            if re.match(r'## 제\s*\d+\s*(절|관)',ln): ln+=' { .jeol }'
        m=re.match(r'### (제\s*\d+\s*조(?:의\s*\d+)?)\s*(.*?)\s*(\{ #.*\})$',ln)
        if m:
            close(); out+=['<section class="art" markdown>','']; op=True
            ln=f'### {re.sub(chr(92)+"s","",m[1])}{m[2]} {m[3]}'
        out.append(ln)
        if re.match(r'^(<span class="rev">)?[①-⑳㉑-㉟]',ln): out.append('{: .n0 }')
    close()
    if r['ann']:
        out+=['## 별표·서식 { #annex }','','<div class="alist" markdown>','']
        for i,(k,t) in enumerate(zip(r['annex'],r['annex_t']),1):
            k=re.sub(r'[\[\]［］<>〈〉【】〔〕]','',k); k=re.sub(r'^별표(?=\S)','별표 ',k); k=re.sub(r'^별지(?=\S)','별지 ',k).replace('서식',' 서식')
            out+=[f'[<b>{k}</b> {t}](../annex/{r["code"]}.md#x{i})','']
        out+=['</div>','']
    if sup:
        n=sum(1 for x in sup if re.match(r'\*\*부\s*칙',x))
        out+=['## 부칙 { #sup }','',f'??? quote "부칙 {n}건 펼치기"','']+[('    '+x if x.strip() else '') for x in sup]+['']
    return '\n'.join(out).rstrip()+'\n\n## 연결된 사규'+rest
for r in regs:
    f=D/f'reg/{r["code"]}.md'; f.write_text(dress(r,f.read_text()),encoding='utf8')
nodes=[dict(id=r['code'],name=r['title'],part=r['part']) for r in regs]
E=[dict(source=a,target=b,n=n,kind='cite') for (a,b),n in edges.items()]
E+=[dict(source=r['code'],target=r['code'][:4],n=1,kind='tree') for r in regs if len(r['code'])==6 and r['code'][:4] in by]
(D/'js').mkdir(exist_ok=True);json.dump(dict(nodes=nodes,links=E),open(D/'js/graph.json','w'),ensure_ascii=False)
(D/'graph.md').write_text('''---
title: 연결 그래프
hide: [toc, navigation]
---

# 규정 연결 그래프

점을 누르면 해당 규정으로 이동합니다. 올려두면 연결된 규정만 강조됩니다. 실선은 인용, 옅은 선은 상·하위 관계입니다.

<div id="reg-graph"></div>
''',encoding='utf8')
print('인용관계',len(edges),'인용횟수',sum(edges.values()),dict(stat),'고립',sum(1 for r in regs if not any(r['code'] in (e['source'],e['target']) for e in E)))
json.dump(samples,open('/tmp/samples.json','w'),ensure_ascii=False)
LF.write_text(json.dumps(LAWS,ensure_ascii=False,indent=1,sort_keys=True))
json.dump(dict(ext=ext,review=review,dangling=dangling,nolaw=[[*k,v] for k,v in nolaw.items()]),open('/tmp/review.json','w'),ensure_ascii=False)

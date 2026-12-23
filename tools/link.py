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
TOK=re.compile(rf'(?P<name>(?<![가-힣])(?:안양도시공사\s*)?(?:{NAME})(?![가-힣]*위원회))|(?P<art>제\s*(?P<a>\d+)\s*조(?:의\s*(?P<b>\d+))?)|(?P<anx>별표\s*(?:제?\s*(?P<t>\d+(?:의\s*\d+|-\d+)?)\s*호?)?|별지\s*제?\s*(?P<f>\d+(?:의\s*\d+|-\d+)?)\s*호(?:의\s*(?P<f2>\d+))?\s*서식)')
GAP=re.compile(r'^(?:[\s,·․ㆍ]|및|또는|내지|부터|까지|와|과|제\d+항|제\d+호|각\s*호|의|」|』|”|"|\([^)]*\))*$')
EXT=re.compile(r'(」|』|법|법률|시행령|시행규칙|영|령|규칙|조례|규정|내규|정관|지침|기준|요령|계약서|강령|헌법)$'); SELF=re.compile(r'(?:^|[^가-힣])(이|본|동)\s*(규정|내규|강령|정관|조례)$')
def anxkey(m):
    if m['f']: return '별지제'+re.sub(r'\s','',m['f'])+'호'+('의'+m['f2'] if m['f2'] else '')
    return '별표'+(re.sub(r'\s','',m['t']) if m['t'] else '')
def anxmap(r):
    o={}
    for i,x in enumerate(r.get('annex',[]),1):
        k=re.sub(r'[^\d가-힣-]','',x); k=re.sub(r'^별표제?(\d+)호?',r'별표\1',k); k=re.sub(r'^(별지제?[\d-]+호(?:의\d+)?).*',r'\1',k).replace('별지제','별지제'); o.setdefault(k,i)
    return o
edges=Counter();back=defaultdict(list);stat=Counter();samples=[]
for r in regs:
    c=r['code'];f=D/f'reg/{c}.md';out=[];art=None;sup=False;am=anxmap(r);hdr=0
    for ln in f.read_text().split('\n'):
        if ln.startswith('---'): hdr+=1
        if ln.startswith('#'):
            m=re.match(r'### (제\s*\d+\s*조(?:의\s*\d+)?).*\{ #(\S+) \}',ln); art=(re.sub(r'\s','',m[1]),m[2]) if m else art
            if re.match(r'## 부\s*칙',ln): sup=True;art=('부칙',None)
            out.append(ln);continue
        if hdr<2 or not ln.strip() or ln.startswith(('{:','???','    ','!!!','<small','[별표·서식')): out.append(ln);continue
        res='';pos=0;last=None;lend=-1;done=set()
        for m in TOK.finditer(ln):
            before=ln[:m.start()]; txt=m[0]; url=None
            if m['name']:
                tc=next(k[1:] for k,v in m.groupdict().items() if k[0]=='n' and k[1:].isdigit() and v)
                if re.search(r'(공무원|국가|지방|표준)\s*$',before): last=('x',None);lend=m.end();continue
                last=('r',tc);lend=m.end()
                if tc!=c:
                    if tc not in done: url=f'{tc}.md';done.add(tc)
                    edges[c,tc]+=1
                    if art and (art[0],art[1]) not in back[tc,c]: back[tc,c].append(art)
                    if len(samples)<4000: samples.append((c,tc,before[-14:]+'['+txt+']'))
            elif m['art']:
                b=re.sub(r'(\s*\([^()]*\))+\s*$','',before).rstrip(); gap=ln[lend:m.start()] if lend>=0 else None
                if gap is not None and GAP.match(gap): tgt=last
                elif SELF.search(b) or (c=='040102' and b.endswith('행동강령')): tgt=('r',c)
                elif r['title'].endswith('시행내규') and len(c)==6 and c[:4] in by and re.search(r'(?:^|[^가-힣])규정$',b) and not sup:
                    tgt=('r',c[:4]);edges[c,c[:4]]+=1;stat['상위규정']+=1
                    if art and art not in back[c[:4],c]: back[c[:4],c].append(art)
                elif EXT.search(b): tgt=('x',None)
                else: tgt=('r',c) if not sup else ('x',None)
                last=tgt;lend=m.end()
                aid='a'+m['a']+('-'+m['b'] if m['b'] else '')
                if tgt[0]=='r' and aid in heads[tgt[1]] and not (tgt[1]==c and art and art[1]==aid):
                    url=(f'{tgt[1]}.md' if tgt[1]!=c else '')+f'#{aid}'; stat['조문']+=1
            else:
                i=am.get(anxkey(m))
                if i and not sup: url=f'../annex/{c}.md#x{i}';stat['별표']+=1
                elif not sup: stat['별표미연결']+=1
            if url: res+=ln[pos:m.start()]+f'[{txt.strip()}]({url})'+txt[len(txt.rstrip()):];pos=m.end()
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

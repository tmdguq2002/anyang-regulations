// 조문 선택 인쇄: 조문·장·절 체크 → 선택한 것만 인쇄
(function(){
  const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x)e.textContent=x;return e;};
  const title=h=>{const c=h.cloneNode(true);c.querySelectorAll('.headerlink,input').forEach(x=>x.remove());return c.textContent.trim();};
  document$.subscribe(()=>{
    document.querySelectorAll('.pickbar').forEach(b=>b.remove()); document.body.classList.remove('print-sel');
    const root=document.querySelector('.md-content__inner');
    if(!root||!/\/reg\/\d+\//.test(location.pathname)||root.querySelector('.pick')) return;
    const arts=[...root.querySelectorAll(':scope>.art')]; if(!arts.length) return;
    const box=(label,cls)=>{const i=el('input','pick '+cls);i.type='checkbox';i.autocomplete='off';i.setAttribute('aria-label',label+' 인쇄 선택');i.title='인쇄할 조문으로 선택';return i;};
    arts.forEach(a=>{const i=box(title(a.querySelector('h3')),'pick-art');a.prepend(i);a._c=i;i.onchange=sync;});
    // 장·절 → 포함된 조문
    const groups=[]; let ch=null,je=null;
    for(const n of root.children){
      if(n.tagName==='H2'){ const g={h:n,a:[]}; if(n.classList.contains('jeol')){je=g;}else{ch=g;je=null;} groups.push(g); }
      else if(n.classList.contains('art')){ ch&&ch.a.push(n); je&&je.a.push(n); }
    }
    groups.filter(g=>g.a.length).forEach(g=>{g.c=box(title(g.h)+' 전체','pick-grp');g.h.prepend(g.c);g.c.onchange=()=>{g.a.forEach(a=>a._c.checked=g.c.checked);sync();};});
    const bar=el('div','pickbar'); bar.hidden=true; bar.setAttribute('role','region'); bar.setAttribute('aria-label','선택한 조문 인쇄');
    const cnt=el('span'); cnt.setAttribute('aria-live','polite');
    const go=el('button','go','선택 인쇄'), no=el('button','','해제'); go.type=no.type='button'; bar.append(cnt,go,no); document.body.append(bar);
    const picked=()=>arts.filter(a=>a._c.checked);
    function sync(){
      const p=picked(); arts.forEach(a=>a.classList.toggle('picked',a._c.checked));
      groups.forEach(g=>{if(!g.c)return;const n=g.a.filter(a=>a._c.checked).length;g.c.checked=n===g.a.length;g.c.indeterminate=n>0&&n<g.a.length;g.h.classList.toggle('picked',n>0);});
      cnt.textContent=p.length===1?title(p[0].querySelector('h3')):p.length+'개 조문'; bar.hidden=!p.length;
    }
    no.onclick=()=>{arts.forEach(a=>a._c.checked=false);sync();};
    const head=el('div','print-head'); root.prepend(head);
    go.onclick=()=>{
      const h=(root.querySelector('details.note summary')||{}).textContent||'', d=new Date();
      head.replaceChildren(el('strong','','안양도시공사 '+title(root.querySelector('h1')).replace(/^안양도시공사\s*/,'')),
        el('div','',[h.split('최근:')[1]&&h.split('최근:')[1].trim(),`인쇄일 ${d.getFullYear()}. ${d.getMonth()+1}. ${d.getDate()}.`].filter(Boolean).join(' · ')),
        el('div','','참고용 비공식 사본이며, 공식 효력은 원본 규정집이 우선합니다.'));
      document.body.classList.add('print-sel'); print();
    };
  });
  addEventListener('afterprint',()=>document.body.classList.remove('print-sel'));
})();

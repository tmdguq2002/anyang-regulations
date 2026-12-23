// 읽기 도구: 규정 이동, 글자 크기, 개정표시, 목차 펼치기, 인쇄
(function(){
  const base=new URL('..',document.currentScript.src).href, root=document.documentElement;
  const get=k=>{try{return localStorage.getItem('reg-'+k)}catch(e){return null}}, put=(k,v)=>{try{localStorage.setItem('reg-'+k,v)}catch(e){}};
  let size=+get('fs')||17, regs;
  const apply=()=>{root.style.setProperty('--fs',size/20+'rem');root.classList.toggle('no-rev',get('rev')==='0');};
  apply();
  const btn=(t,label,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=t;if(label)b.setAttribute('aria-label',label);b.onclick=()=>fn(b);return b;};
  document$.subscribe(async()=>{
    apply();
    const m=location.pathname.match(/\/(reg|annex)\/(\d+)\//), art=document.querySelector('.md-content__inner');
    document.body.classList.toggle('reading',!!m);
    if(!m||!art||art.querySelector('.tools')) return;
    const bar=document.createElement('div'); bar.className='tools';
    const sel=document.createElement('select'); sel.setAttribute('aria-label','다른 규정으로 이동'); bar.append(sel);
    const f=document.createElement('span'); f.className='grp';
    f.append(btn('가−','글자 작게',()=>{size=Math.max(14,size-1);put('fs',size);apply();}),btn('가+','글자 크게',()=>{size=Math.min(24,size+1);put('fs',size);apply();})); bar.append(f);
    if(m[1]==='reg'){
      const lab=()=>get('rev')==='0'?'개정표시 보기':'개정표시 숨기기';
      bar.append(btn(lab(),'',b=>{put('rev',get('rev')==='0'?'1':'0');apply();b.textContent=lab();}));
    }
    bar.append(btn('전체 인쇄','',()=>print()));
    if(art.querySelector('.art')){const t=document.createElement('p');t.className='hint';t.textContent='조문 왼쪽 네모를 선택하면 그 조문만 인쇄할 수 있습니다.';bar.append(t);}
    art.prepend(bar);
    const nav=document.querySelector('.md-sidebar--secondary .md-nav--secondary');
    if(nav&&nav.querySelector('.md-nav__list .md-nav__list')){
      const b=btn('전체 펼치기','',b=>{const o=nav.classList.toggle('open-all');b.textContent=o?'접기':'전체 펼치기';}); b.className='toc-all'; nav.prepend(b);
    }
    document.querySelectorAll('.md-nav--secondary .md-nav__item').forEach(i=>{const a=i.querySelector(':scope>.md-nav__link');if(a&&/^\s*제\s*\d+\s*(절|관)/.test(a.textContent))i.classList.add('toc-jeol');});
    regs=regs||(await (await fetch(base+'js/graph.json')).json()).nodes;
    let g,p; for(const r of regs){ if(r.part!==p){p=r.part;g=document.createElement('optgroup');g.label=p;sel.append(g);}
      const o=document.createElement('option');o.value=r.id;o.textContent=(r.id.length===6?'  └ ':'')+r.name;o.selected=r.id===m[2];g.append(o);}
    sel.onchange=()=>location.href=base+'reg/'+sel.value+'/';
  });
  addEventListener('beforeprint',()=>document.body.classList.contains('print-sel')||document.querySelectorAll('article details').forEach(d=>d.open=true));
})();

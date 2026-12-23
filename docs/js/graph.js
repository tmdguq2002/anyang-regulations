(function(){
  const base=new URL('..',document.currentScript.src).href;
  const colors={'Ⅰ':'#7e57c2','Ⅱ':'#1e88e5','Ⅲ':'#00897b','Ⅳ':'#f4511e','Ⅴ':'#c0a000','Ⅵ':'#6d4c41','Ⅶ':'#d81b60'};
  async function draw(){
    const el=document.getElementById('reg-graph'); if(!el||el.dataset.done) return; el.dataset.done=1;
    const g=await (await fetch(base+'js/graph.json')).json(), nb={}, deg={};
    g.nodes.forEach(n=>nb[n.id]=new Set([n.id]));
    g.links.forEach(l=>{nb[l.source].add(l.target);nb[l.target].add(l.source);});
    let hot=null; const lit=id=>!hot||nb[hot].has(id);
    const dark=()=>document.body.getAttribute('data-md-color-scheme')==='slate';
    const G=ForceGraph()(el).width(el.clientWidth).height(el.clientHeight).graphData(g)
      .nodeLabel(n=>n.id+' '+n.name).nodeVal(n=>nb[n.id].size)
      .linkColor(l=>{const on=!hot||l.source.id===hot||l.target.id===hot;const c=dark()?'255,255,255':'0,0,0';return `rgba(${c},${on?(l.kind==='cite'?.35:.12):.03})`;})
      .linkDirectionalArrowLength(l=>l.kind==='cite'?3:0).linkDirectionalArrowRelPos(1)
      .nodeCanvasObject((n,ctx,s)=>{const r=2+Math.sqrt(nb[n.id].size)*1.3;ctx.globalAlpha=lit(n.id)?1:.12;ctx.fillStyle=colors[n.part[0]]||'#888';
        ctx.beginPath();ctx.arc(n.x,n.y,r,0,7);ctx.fill();
        if(s>1.1||nb[n.id].size>9||(hot&&lit(n.id))){ctx.font=`${11/s}px Pretendard Variable,sans-serif`;ctx.textAlign='center';ctx.fillStyle=dark()?'#eee':'#222';ctx.fillText(n.name,n.x,n.y+r+11/s);}
        ctx.globalAlpha=1;})
      .nodePointerAreaPaint((n,c,ctx)=>{ctx.fillStyle=c;ctx.beginPath();ctx.arc(n.x,n.y,4+Math.sqrt(nb[n.id].size)*1.3,0,7);ctx.fill();})
      .onNodeHover(n=>{hot=n?n.id:null;el.style.cursor=n?'pointer':'';})
      .onNodeClick(n=>location.href=base+'reg/'+n.id+'/').autoPauseRedraw(false);
    G.d3Force('charge').strength(-260).distanceMax(260); G.d3Force('link').distance(55); let once; G.onEngineStop(()=>{if(!once){once=1;G.zoomToFit(400,30);}});G.cooldownTime(4000);
    window.regGraph=G; addEventListener('resize',()=>G.width(el.clientWidth));
  }
  document$.subscribe(draw);
})();

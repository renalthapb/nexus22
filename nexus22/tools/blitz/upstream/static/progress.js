'use strict';
// Progress is based on completed stages, not elapsed time. Multiple tasks can coexist.
(function(root) {
  const doc = root.document;
  function begin(title, detail = 'Menyiapkan...') {
    const host = doc.getElementById('progressDock');
    const item = doc.createElement('div'); item.className = 'progress-item';
    const ring = doc.createElementNS('http://www.w3.org/2000/svg', 'svg');
    ring.setAttribute('viewBox','0 0 48 48'); ring.setAttribute('class','progress-ring');
    ring.setAttribute('aria-hidden','true');
    for (const cls of ['progress-track','progress-fill']) {
      const circle=doc.createElementNS(ring.namespaceURI,'circle');
      for(const [k,v] of Object.entries({cx:24,cy:24,r:20,pathLength:100,class:cls})) circle.setAttribute(k,v);
      ring.append(circle);
    }
    const fill=ring.lastChild, label=doc.createElement('span'), gauge=doc.createElement('div');
    gauge.className='progress-gauge'; label.className='progress-percent'; gauge.append(ring,label);
    const body=doc.createElement('div'), heading=doc.createElement('strong'), status=doc.createElement('small');
    heading.textContent=title; body.append(heading,status); item.append(gauge,body);
    item.setAttribute('role','progressbar'); item.setAttribute('aria-label',title);
    item.setAttribute('aria-valuemin','0'); item.setAttribute('aria-valuemax','100'); host.append(item);
    let ended=false, current=0;
    function update(value,message) {
      if(ended) return;
      current=Math.max(current,Math.min(100,Math.max(0,Math.round(value))));
      fill.setAttribute('stroke-dasharray',`${current} 100`); label.textContent=current+'%';
      item.setAttribute('aria-valuenow',String(current));
      if(message) status.textContent=message;
      item.setAttribute('aria-valuetext',`${current}%: ${status.textContent}`);
    }
    function finish(ok,message) {
      if(ended)return;
      update(ok?100:current,message || (ok?'Selesai':'Gagal'));
      ended=true; item.classList.add(ok?'progress-success':'progress-failed');
      if(!ok){item.setAttribute('aria-valuetext',`Gagal: ${status.textContent}`);}
      root.setTimeout(()=>item.remove(),ok?2600:6000);
    }
    update(0,detail);
    return {update,success: message=>finish(true,message),fail: message=>finish(false,message)};
  }
  root.CBProgress={begin};
})(window);

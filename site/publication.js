(() => {
  'use strict';
  const id=k=>document.getElementById(k);
  const menu=id('im-toggle'), nav=id('im-nav'), links=id('im-links');
  const more=id('im-data').querySelector('button'), open=id('im-open');
  const narrow=matchMedia('(max-width: 900px)');
  function dataMenu(show) {
    links.hidden=!show;
    more.setAttribute('aria-expanded',show);
  }
  function mainMenu(show) {
    nav.classList.toggle("im-expanded",show);
    menu.setAttribute('aria-expanded',show);
    if(!show)dataMenu(false);
  }
  function adapt(){
    mainMenu(false);
  }
  more.hidden=menu.hidden=false;
  adapt();
  narrow.addEventListener('change',adapt);
  menu.onclick=()=>mainMenu(menu.getAttribute('aria-expanded')!=='true');
  more.onclick=()=>dataMenu(links.hidden);
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape'){
      if(!links.hidden){dataMenu(false);more.focus()}
      else if(narrow.matches&&menu.getAttribute('aria-expanded')==='true'){mainMenu(false);menu.focus()}
    }
  });
  function away(e) {
    if(!id('im-data').contains(e.target))dataMenu(false);
    if(!menu.contains(e.target)&&!nav.contains(e.target))mainMenu(false);
  }
  document.addEventListener('click',away);
  document.addEventListener('focusin',away);
  nav.addEventListener('click',e=>{if(e.target.closest('a'))mainMenu(false)});
  const filters=document.querySelector('.press-filter');
  if(filters){
    const list=document.querySelectorAll('.press-game,.press-row');
    filters.hidden=false;
    filters.querySelectorAll('button').forEach(b=>b.onclick=()=>{
      filters.querySelectorAll('button').forEach(t=>t.setAttribute('aria-pressed',t===b));
      list.forEach(el=>{
        el.hidden=b!==filters.firstElementChild&&(b.dataset.filter?el.dataset.genre!==b.dataset.filter:
          el.querySelector('.press-tag').textContent!==b.textContent);
      });
    });
  }
  // This index is part of the local bundle. Search never sends keystrokes anywhere.
  const catalog=/*catalog*/[];
  const dialog=document.createElement('dialog');
  dialog.id='im-search';
  dialog.setAttribute('aria-label','Search The Imbalance');
  dialog.innerHTML='<div><input type="search" placeholder="Search essays, tools, countries and games" aria-label="Search the site" autocomplete="off"><button type="button" aria-label="Close search">×</button></div><p role="status"></p><ul></ul>';
  document.body.append(dialog);
  const input=dialog.querySelector('input'), hits=dialog.querySelector('ul');
  if(!('showModal' in dialog))return;
  const clean=v=>v.toLowerCase().replace(/[.’'&]/g,'').replace(/[-/]/g,' ').trim();
  function search(){
    const term=clean(input.value);
    const q=new Map([['games','game'],['essays','essay'],['countries','economy']]).get(term)||term;
    const score=([name,,type,description])=>{
      const title=clean(name), line=clean(name+' '+type+' '+description);
      if(!q)return 1;
      return title.includes(q)?3:clean(type).includes(q)?2:q.split(/\s+/).every(s=>line.includes(s))?1:0;
    };
    const matches=catalog.filter(r=>score(r)).sort((a,b)=>score(b)-score(a));
    hits.replaceChildren();
    dialog.querySelector('p').textContent=!q?'Browse the site':!matches.length?'No matches. Try GDP, Japan or games.':matches.length+(matches.length===1?' match':' matches');
    matches.forEach(([name,url,type])=>{
      const li=document.createElement('li'),a=document.createElement('a'),span=document.createElement('span');
      a.href=url;a.textContent=name;span.textContent=type;a.append(span);li.append(a);hits.append(li);
    });
    hits.scrollTop=0;
  }
  open.hidden=false;
  open.onclick=()=>{mainMenu(false);input.value='';search();dialog.showModal();input.focus()};
  input.oninput=search;
  dialog.querySelector('button').onclick=()=>dialog.close();
  dialog.onclick=e=>{if(e.target===dialog||e.target.closest('a'))dialog.close()};
  dialog.onkeydown=e=>{
    if(e.key==='Enter'&&e.target===input){e.preventDefault();hits.querySelector('a')?.click()}
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      e.preventDefault();
      const rows=[input,...hits.querySelectorAll('a')],i=rows.indexOf(document.activeElement);
      rows[(i+(e.key==='ArrowDown'?1:-1)+rows.length)%rows.length].focus();
    }
  };
  document.querySelectorAll('.body figure').forEach(fig=>{
    if(!fig.querySelector('svg,img'))return;
    const b=document.createElement('button');
    b.type='button';b.className='press-zoom';b.textContent='Enlarge chart';
    b.onclick=()=>{
      const d=document.createElement('dialog'),close=document.createElement('button'),wrap=document.createElement('div');
      d.id='im-enlarged';d.setAttribute('aria-label','Enlarged chart');close.textContent='Close ×';
      wrap.append(fig.querySelector('svg,img').cloneNode(true));d.append(close,wrap);
      close.onclick=()=>d.close();d.onclose=()=>{d.remove();b.focus({preventScroll:true})};
      document.body.append(d);d.showModal();
    };
    fig.append(b);
  });
})();

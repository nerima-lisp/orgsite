(()=>{
  const root=document.documentElement,theme=document.querySelector('#theme');
  try{theme.value=localStorage.getItem('orgsite-theme')||'auto'}catch(e){}
  theme.addEventListener('change',()=>{const value=theme.value;if(value==='auto')delete root.dataset.theme;else root.dataset.theme=value;try{localStorage.setItem('orgsite-theme',value)}catch(e){}});
  document.querySelectorAll('.copy').forEach(button=>{button.hidden=false;button.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(button.closest('.code-wrap').querySelector('code').textContent);button.textContent='Copied';setTimeout(()=>button.textContent='Copy',1800)}catch(e){button.textContent='Copy unavailable'}})});
  const search=document.querySelector('.search'),input=document.querySelector('#search'),results=document.querySelector('#results'),base=document.body.dataset.root;
  search.hidden=false;
  const mobile=matchMedia('(max-width:600px)');
  const placeholder=()=>{input.placeholder=mobile.matches?'Search':'Search documentation'};
  placeholder();mobile.addEventListener('change',placeholder);
  let index;
  function loadIndex(){return index??=fetch(base+'search.json').then(response=>{if(!response.ok)throw Error('Search unavailable');return response.json()}).catch(error=>{index=undefined;throw error})}
  const prefetch=()=>{loadIndex().catch(()=>{})};
  input.addEventListener('focus',prefetch);input.addEventListener('pointerenter',prefetch);
  async function update(){
    const query=input.value.trim().toLowerCase();results.replaceChildren();
    if(!query){results.hidden=true;return}
    try{
      const entries=await loadIndex();
      if(query!==input.value.trim().toLowerCase())return;
      const matches=entries.filter(entry=>(entry.title+' '+entry.text).toLowerCase().includes(query));
      if(matches.length){matches.forEach(entry=>{const link=document.createElement('a');link.href=base+entry.url;link.textContent=entry.title;results.append(link)})}
      else{const message=document.createElement('p');message.textContent='No matching sections';results.append(message)}
    }catch(e){const message=document.createElement('p');message.textContent='Search unavailable';results.append(message)}
    results.hidden=false;
  }
  input.addEventListener('input',update);document.querySelector('.search-submit').addEventListener('click',()=>{update();input.focus()});
  document.addEventListener('click',event=>{if(!event.target.closest('.search'))results.hidden=true});
  input.addEventListener('keydown',event=>{if(event.key==='Escape')results.hidden=true});
  if('IntersectionObserver'in window){const links=[...document.querySelectorAll('.toc a')],observer=new IntersectionObserver(entries=>{entries.forEach(entry=>{if(entry.isIntersecting)links.forEach(link=>link.classList.toggle('active',link.getAttribute('href')==='#'+entry.target.id))})},{rootMargin:'-100px 0px -70% 0px'});document.querySelectorAll('article h2,article h3').forEach(heading=>observer.observe(heading))}
})();

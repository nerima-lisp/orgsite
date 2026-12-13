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
  function loadIndex(){return index??=fetch(base+'search.json').then(response=>{if(!response.ok)throw Error('Search unavailable');return response.json()}).then(entries=>entries.map(entry=>({...entry,searchText:(entry.title+' '+entry.text).toLowerCase()}))).catch(error=>{index=undefined;throw error})}
  const prefetch=()=>{loadIndex().catch(()=>{})};
  input.addEventListener('focus',prefetch);input.addEventListener('pointerenter',prefetch);
  const resultLimit=20;
  async function update(){
    const query=input.value.trim().toLowerCase();
    if(!query){results.replaceChildren();results.hidden=true;return}
    const fragment=document.createDocumentFragment();
    try{
      const entries=await loadIndex();
      if(query!==input.value.trim().toLowerCase())return;
      const matches=entries.filter(entry=>entry.searchText.includes(query));
      if(matches.length){
        matches.slice(0,resultLimit).forEach(entry=>{const link=document.createElement('a');link.href=base+entry.url;link.textContent=entry.title;fragment.append(link)});
        if(matches.length>resultLimit){const message=document.createElement('p');message.textContent=`${matches.length-resultLimit} more results`;fragment.append(message)}
      }else{const message=document.createElement('p');message.textContent='No matching sections';fragment.append(message)}
    }catch(e){if(query!==input.value.trim().toLowerCase())return;const message=document.createElement('p');message.textContent='Search unavailable';fragment.append(message)}
    results.replaceChildren(fragment);results.hidden=false;
  }
  input.addEventListener('input',update);document.querySelector('.search-submit').addEventListener('click',()=>{update();input.focus()});
  document.addEventListener('click',event=>{if(!event.target.closest('.search'))results.hidden=true});
  input.addEventListener('keydown',event=>{if(event.key==='Escape')results.hidden=true});
  if('IntersectionObserver'in window){const links=[...document.querySelectorAll('.toc a')],observer=new IntersectionObserver(entries=>{entries.forEach(entry=>{if(entry.isIntersecting)links.forEach(link=>link.classList.toggle('active',link.getAttribute('href')==='#'+entry.target.id))})},{rootMargin:'-100px 0px -70% 0px'});document.querySelectorAll('article h2,article h3').forEach(heading=>observer.observe(heading))}
})();

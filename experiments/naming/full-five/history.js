// Render user and assistant text as inert text nodes, including untrusted Markdown.
const modal=$('fullChat')
function entry([u,a,state],index){
 const d=el('article','','turn')
 d.dataset.index=index
 const note=state==='completed'?'':' · '+state
 d.append(el('div','YOU  /  '+(index+1)+note,'user'),el('p',u))
 d.append(el('div','ASSISTANT','user reply'),el('p',a||'No final reply was recorded.','answer'))
 return d
}
function selectTurn(box,index){
 const target=Array.from(box.children).find(n=>+n.dataset.index===index)
 if(target)box.scrollTop=target.offsetTop-box.offsetTop
}
function showContext(r){
 $('context').replaceChildren(...r.shown.map(ix=>entry(r.history[ix],ix)))
 $('context').scrollTop=0
 $('scope').textContent=r.shown.length+' of '+r.history.length+' exchanges'
 $('expand').textContent='Expand full chat ('+r.history.length+')'
 $('recent').onclick=()=>selectTurn($('context'),r.shown.at(-1))
 $('expand').onclick=()=>{
   $('history').replaceChildren(...r.history.map(entry))
   $('jumpTurn').replaceChildren(...r.history.map(([u],j)=>new Option((j+1)+' • '+u.replace(/\s+/g,' ').slice(0,48),j)))
   $('dialogName').textContent='Chat '+(i+1)+' / '+rows.length
   modal.showModal()
   function jump(j){$('jumpTurn').value=j;selectTurn($('history'),j)}
   $('start').onclick=()=>jump(0)
   $('window').onclick=()=>jump(r.shown[0])
   $('last').onclick=()=>jump(r.history.length-1)
   $('jumpTurn').onchange=e=>jump(+e.target.value)
   $('history').onscroll=()=>{
     const box=$('history')
     const atTop=Array.from(box.children).filter(n=>n.offsetTop-box.offsetTop<=box.scrollTop+6).pop()
     if(atTop)$('jumpTurn').value=atTop.dataset.index
   }
   jump(0)
 }
}
$('dismiss').onclick=()=>modal.close()
modal.addEventListener('close',()=>{$('history').replaceChildren();$('expand').focus()})

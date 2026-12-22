'use strict';

const $=id=>document.getElementById(id);
let state=null, selected='red_guard',busy=false, showSight=true, showRadio=true, guideStep=0, guideVisible=true;
const canvas=$('map'),ctx=canvas.getContext('2d');
const colors={player:'#42e2b2',guard:'#fe837c',witness:'#edbb62',scout:'#edbb62',dispatcher:'#8eb5f5',relay:'#c9a2ed',decoy:'#ef96c3'};
const cell=50;
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function text(x,y,t,c='#ddeaef',size=13){ctx.fillStyle=c;ctx.font='700 '+size+'px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(t,x,y);}
function center(p){return [p[0]*cell+cell/2,p[1]*cell+cell/2];}
function square(p,color,label){const [x,y]=center(p);ctx.fillStyle=color+'35';ctx.strokeStyle=color;ctx.lineWidth=2;ctx.fillRect(x-14,y-14,28,28);ctx.strokeRect(x-14,y-14,28,28);text(x,y,label,color,18);}
const nameOf=n=>n.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
const faction=a=>a.startsWith('red')?'#fe837c':'#edbb62';
function line(a,b,color,dashed){
  ctx.strokeStyle=color;ctx.lineWidth=dashed?2:4;ctx.setLineDash(dashed?[6,6]:[]);
  ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();ctx.setLineDash([]);
}
function draw(){
  if(!state)return;
  ctx.clearRect(0,0,canvas.width,canvas.height);
  for(let y=0;y<state.map.length;y++)for(let x=0;x<state.map[y].length;x++){
    const blocked=state.map[y][x]==='#', px=x*cell,py=y*cell;
    ctx.fillStyle=blocked?'#344657':x<6?'#30282e':x<13?'#1c263d':'#302e24';
    ctx.fillRect(px,py,cell,cell);ctx.strokeStyle=blocked?'#4b6271':'#253d49';ctx.lineWidth=1;
    ctx.strokeRect(px+.5,py+.5,cell-1,cell-1);
    if(blocked){ctx.fillStyle='#263847';ctx.fillRect(px+3,py+36,cell-6,10);}
  }
  if(showSight)for(const [actor,cells] of Object.entries(state.ui.sight)){
    ctx.fillStyle=faction(actor)+(actor===selected?'65':'29');
    for(const [x,y] of cells){ctx.fillRect(x*cell+2,y*cell+2,cell-4,cell-4);}
  }
  const p=state.points;
  for(const [key,points] of [['jam',p.relays],['decoy',p.decoys]]){
    const t=state.ui.tools[key];
    points.forEach((pos,i)=>{
      const ready=t.enabled&&t.near.includes(i);
      square(pos,ready?'#42e2b2':key==='jam'?colors.relay:colors.decoy,key==='jam'?(state.jam?'×':'J'):'D');
      if(ready){const [x,y]=center(pos);ctx.strokeStyle='#42e2b2';ctx.lineWidth=3;ctx.strokeRect(x-22,y-22,44,44);}
    });
  }
  for(const [name,pos] of Object.entries(p.objectives))if(!state.collected.includes(name)){
    const [x,y]=center(pos);ctx.strokeStyle='#f4d271';ctx.lineWidth=3;ctx.strokeRect(x-21,y-21,42,42);
    square(pos,'#f4d271',name);
  }
  for(const [name,pos] of Object.entries(p.exits)){
    const [ex,ey]=center(pos),open=state.ui.gates[name].open,gate=open?'#42e2b2':'#fe837c';
    ctx.fillStyle=gate+'45';ctx.fillRect(ex-22,ey-22,44,44);ctx.strokeStyle=gate;ctx.lineWidth=3;ctx.strokeRect(ex-20,ey-20,40,40);text(ex,ey,open?(name==='north'?'↑':'→'):'×',gate,27);
  }
  const positions={...state.positions,player:state.player};
  if(showRadio){
    for(const m of state.ui.messages){
      const a=center(positions[m.speaker]),b=center(positions[m.listener]);
      const color=m.paused?'#c9a2ed':faction(m.speaker);line(a,b,color,true);
      const x=a[0]+(b[0]-a[0])*m.progress,y=a[1]+(b[1]-a[1])*m.progress;
      ctx.beginPath();ctx.arc(x,y,6,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
    }
    for(const event of state.events.filter(x=>x.turn===state.turn&&x.kind==='report')){
      const to=event.text.split(' → ')[1]?.split(':')[0];
      if(positions[event.actor]&&positions[to])line(center(positions[event.actor]),center(positions[to]),'#f1cf77',false);
    }
  }
  for(const [a,pos] of Object.entries(positions)){
    const [x,y]=center(pos),palette=a==='player'?'#42e2b2':faction(a);
    const label=a==='player'?'P':a.includes('dispatch')?'R':a.includes('witness')?'W':a.includes('scout')?'S':a.includes('rover')?'2':'1';
    const policy=state.actors[a]?.action||'';
    if(a===selected||policy.startsWith('pursue')||a==='player'&&state.ui.seeing.length){
      ctx.beginPath();ctx.arc(x,y,23,0,Math.PI*2);ctx.strokeStyle=policy.startsWith('pursue')?'#fff0ca':a==='player'?'#fe837c':'#e1f9ff';ctx.lineWidth=3;ctx.stroke();
    }
    ctx.beginPath();ctx.arc(x,y,17,0,Math.PI*2);ctx.fillStyle=palette;ctx.fill();
    ctx.strokeStyle='#0b121b';ctx.lineWidth=3;ctx.stroke();text(x,y,label,'#0b121b',20);
  }
}
const chapters=[
  ['Your mission','Pick up A and B by walking onto them. Only then can you use a clear exit.','The gold squares are your targets. Both red gate squares start closed until you have both seals.'],
  ['Move and avoid sight','An accepted move or Wait advances one turn. Sight on shows colored tiles within NPC line of sight; walls stop sight. Sight off hides only those tiles, not enemy vision.','North is up, east right, south down and west left. Tap a guard to highlight their current sight; this does not predict the next patrol move. Toggle Sight without spending a turn.'],
  ['Create a false report','Stand on or directly beside a pink D tile. Choose West, North, East or South to feed the nearby faction’s witness or scout a false report about your location. Guards may search the reported sector after receiving it.','You remain in place. Each use costs one turn and one of two charges. A real sighting can immediately correct the false report, so a decoy does not guarantee escape.'],
  ['Watch the radio','Radio on shows queued messages as dashed lines with progress markers. Solid gold links indicate deliveries this turn. Radio off only hides these lines; messages still travel.','Toggle Radio without spending a turn. The traffic list still shows recipients and message age when the overlay is off. Use a relay jam to actually pause deliveries.'],
  ['Jam communications','Stand on or beside a purple J tile. Jam pauses all radio deliveries for five turns, including the activation turn.','Queued reports remain in transit. Guards can still see and pursue you.'],
  ['Read minds, not hidden truth','Tap an NPC or their name to inspect current, expired and superseded reports. A bright ring marks a guard whose last policy was pursuit.','Fresh reports affect the guard’s policy; conflicting claims do not automatically unlock a gate.'],
  ['Extract and experiment','Recover both seals, check the exit reasons, and use Checkpoint before a risky move. Restore rewinds both backends together.','Both implementations run together; see Developer diagnostics for comparison. You can hide this guide and resume any time.']
];
function renderGuide(){
  $('guide').hidden=!guideVisible;$('guide-open').setAttribute('aria-expanded',String(guideVisible));
  $('guide-count').textContent=(guideStep+1)+' / '+chapters.length;
  const [title,body,tip]=chapters[guideStep];$('guide-title').textContent=title;$('guide-text').textContent=body;
  let live=tip;
  if(state){
    if(guideStep===0||guideStep===6)live+=' Seals: '+state.collected.length+'/2.';
    if(guideStep===1)live+=' Sight overlay: '+(showSight?'on':'off')+'. Currently visible to '+state.ui.seeing.length+' sensor(s).';
    if(guideStep===2)live+=' Decoy: '+state.ui.tools.decoy.reason+'.';
    if(guideStep===3)live+=' Radio overlay: '+(showRadio?'on':'off')+'. '+state.ui.messages.length+' queued now.';
    if(guideStep===4)live+=' Jam: '+state.ui.tools.jam.reason+'.';
    if(guideStep===5)live+=' Selected: '+nameOf(selected)+' — '+state.actors[selected].action+'.';
  }
  $('guide-live').textContent=live;$('guide-prev').disabled=guideStep===0;
  $('guide-next').textContent=guideStep===chapters.length-1?'Finish':'Next';
}
function renderTactical(s){
  for(const a of ['A','B']){
    const e=$('seal-'+a.toLowerCase()),done=s.collected.includes(a);
    e.textContent=(done?'✓':'○')+' Seal '+a;e.classList.toggle('done',done);
  }
  const seen=s.ui.seeing;
  $('threat').textContent=seen.length?'In sight: '+seen.map(nameOf).join(', '):'Outside current sight';
  $('threat').classList.toggle('danger',seen.length>0);
  const actor=s.actors[selected];$('selected-summary').textContent=nameOf(selected)+' · '+actor.action+' · '+(actor.directions.length?actor.directions.join(' / '):'no fresh information');
  $('gates').replaceChildren();
  for(const [name,g] of Object.entries(s.ui.gates)){
    const d=el('div',undefined,'gate-card'+(g.open?' open':''));
    d.append(el('b',nameOf(name)+' gate · '+(g.open?'OPEN':'LOCKED')),el('small',g.open?'Ready for extraction':g.reasons.join(' · ')));$('gates').append(d);
  }
  for(const key of ['jam','decoy']){
    const t=s.ui.tools[key],e=$(key+'-reason');
    e.textContent=t.reason+(key==='decoy'&&t.enabled?' ('+(t.near[0]===0?'Red witness':'Amber scout')+')':'')+' · '+t.charges+' left'+(key==='jam'&&s.jam?' · '+s.jam+' turns remaining':'');e.classList.toggle('ready',t.enabled);
  }
  $('radio-count').textContent=s.ui.messages.length+' queued';
  $('queue').replaceChildren();
  for(const m of s.ui.messages){
    const d=el('div',undefined,'queue-row');d.append(el('b',nameOf(m.speaker)+' → '+nameOf(m.listener)),el('small',m.direction.toUpperCase()+' · source age '+m.age+' turns · '+(m.paused?'paused by jam':m.remaining?m.remaining+' turns to delivery':'due now')));$('queue').append(d);
  }
  if(!s.ui.messages.length)$('queue').append(el('p','No queued messages.'));
  renderGuide();
}
function render(s){
  state=s;draw();renderTactical(s);
  $('parity').textContent=s.parity?'PARITY PASS':'PARITY FAILED';
  $('status').textContent=({playing:'SEALS '+s.collected.length+'/2 · N '+(s.ui.gates.north.open?'OPEN':'LOCKED')+' · E '+(s.ui.gates.east.open?'OPEN':'LOCKED'),escaped:'EXTRACTED — YOU WIN',caught:'CAUGHT — TRY AGAIN',timeout:'TIME EXPIRED'})[s.status]||s.status;
  $('counter').textContent='TURN '+s.turn+' / '+s.max_turns;
  for(const b of document.querySelectorAll('button[data-action]')){
    const a=b.dataset.action;
    b.classList.toggle('ready',(a==='jam'&&s.ui.tools.jam.enabled)||(a.startsWith('decoy_')&&s.ui.tools.decoy.enabled));
    b.title=s.ui.moves[a]?.reason||(a==='jam'?s.ui.tools.jam.reason:a.startsWith('decoy_')?s.ui.tools.decoy.reason:'');
    b.disabled=busy||(a==='jam'&&(!s.can_jam||s.status!=='playing'))||(a.startsWith('decoy_')&&(!s.can_decoy||s.status!=='playing'))||(a==='load'&&!s.can_load)||(s.ui.moves[a]&&!s.ui.moves[a].enabled)||(a==='wait'&&s.status!=='playing');
  }
  $('actors').replaceChildren();
  for(const [name,v] of Object.entries(s.actors)){
    const b=el('button',undefined,'actor '+(name.startsWith('red')?'red':'amber')+(selected===name?' selected':''));
    b.append(el('b',name.replace('_',' ')),el('span',v.directions.length?v.directions.join(' / '):'unknown'),el('span',v.action,v.action.startsWith('pursue')?'pursuit':v.action.startsWith('search')||v.action.startsWith('investigate')?'searching':'patrol'));
    b.addEventListener('click',()=>{selected=name;render(state);});$('actors').append(b);
  }
  $('actor-head').textContent=nameOf(selected)+' history';
  $('history').replaceChildren();
  for(const r of s.actors[selected].history.slice().reverse()){
    const current=Object.keys(r.current).length, same=r.details.direction===r.current.direction;
    const d=el('div',undefined,'record'+(current&&same&&r.fresh?'':' stale'));
    d.append(el('b',r.details.direction||'unknown'),el('span',' · '+(current&&same?(r.fresh?'current':'expired for policy'):'superseded')));
    d.append(el('small',(r.speaker?'from '+r.speaker:'direct observation')+' · age '+(s.turn-s.origin_turn[r.label])+' turns · '+r.label));$('history').append(d);
  }
  if(!s.actors[selected].history.length)$('history').append(el('p','No information received.'));
  $('events').replaceChildren();
  for(const event of s.events.slice(-20).reverse()){const d=el('div',undefined,'event');d.append(el('span','T'+event.turn,'turn'),el('span',event.text));$('events').append(d);}
  const table=el('table'),head=el('tr');for(const t of ['Measurement','Ghost','Conventional'])head.append(el('th',t));table.append(head);
  const row=(title,fn)=>{const tr=el('tr');tr.append(el('td',title));for(const n of ['ghost','conventional'])tr.append(el('td',fn(s.comparison[n],n)));table.append(tr);};
  const ms=v=>typeof v==='number'?v.toFixed(3)+' ms':'—';
  row('Last turn',v=>ms(v.step_ms));row('Knowledge API',v=>ms(v.knowledge_ms));row('Calls',v=>String(v.operations));
  row('Checkpoint',v=>ms(v.save?.save_ms));row('Restore',v=>ms(v.save?.restore_ms));row('Save bytes',v=>v.save?String(v.save.bytes):'—');
  
  $('metrics').replaceChildren(table,el('small',s.records+' retained records · trace '+s.digest.slice(0,12)));
  $('evidence').textContent=s.evidence?'Evidence: '+s.evidence:'';
}
let worker=null,requestId=0,pending=new Map(),receipt=null,stopped=false;
function stopRuntime(message){
  stopped=true;$('receipt').disabled=true;
  if(worker)worker.terminate();
  for(const {reject,timer} of pending.values()){clearTimeout(timer);reject(Error(message));}
  pending.clear();$('runtime-status').textContent='Stopped: '+message;
  $('parity').textContent='STOPPED';
  $('notice').textContent='Reload to restart. No simulated fallback.';
  for(const button of document.querySelectorAll('button[data-action]'))button.disabled=true;
}
function callWorker(type,action){
  if(stopped)return Promise.reject(Error('Runtime stopped'));
  return new Promise((resolve,reject)=>{
    const id=++requestId;
    const timer=setTimeout(()=>stopRuntime('Python worker timed out'),180000);
    pending.set(id,{resolve,reject,timer});
    worker.postMessage({id,type,action});
  });
}
function downloadJson(name,data){
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
async function startRuntime(){
  try{
    worker=new Worker(new URL('./worker.mjs',location.href),{type:'module'});
    worker.addEventListener('message',({data})=>{
      const row=pending.get(data.id);if(!row)return;
      pending.delete(data.id);clearTimeout(row.timer);
      if(data.error){row.reject(Error(data.error));stopRuntime(data.error);}
      else row.resolve(data.result);
    });
    worker.addEventListener('error',()=>stopRuntime('Unable to load the browser Python runtime'));
    const result=await callWorker('init');
    receipt=result.receipt;
    $('receipt').disabled=false;
    $('runtime-status').textContent='Verified Pyodide '+receipt.runtime+' · '+Object.keys(receipt.traces).length+' native/WASM traces match';
    render(result.state);
  }catch(e){stopRuntime(e.message);}
}
async function command(action){
  if(stopped||busy||!state)return;
  busy=true;render(state);$('notice').textContent='';
  try{
    const result=await callWorker('command',action);const s=result.state;state=s;
    if(result.evidence)downloadJson('signal_run_gameplay.json',result.evidence);
    $('notice').textContent=s.accepted===false?'That action is unavailable. No turn spent.':action==='export'?'Gameplay evidence downloaded.':action==='save'?'In-memory checkpoint saved on both backends.':action==='load'?'Checkpoint restored and compared.':'';
  }catch(e){$('notice').textContent=e.message;}
  finally{busy=false;if(!stopped)render(state);}
}
document.querySelectorAll('button[data-action]').forEach(b=>b.addEventListener('click',()=>command(b.dataset.action)));
window.addEventListener('keydown',e=>{
  const a={ArrowUp:'up',ArrowDown:'down',ArrowLeft:'left',ArrowRight:'right',w:'up',s:'down',a:'left',d:'right',' ':'wait'}[e.key];
  if(a){e.preventDefault();if(!e.repeat)command(a);}
});
$('vision-toggle').addEventListener('click',()=>{showSight=!showSight;$('vision-toggle').textContent='Sight '+(showSight?'on':'off');$('vision-toggle').setAttribute('aria-pressed',String(showSight));draw();renderGuide();});
$('radio-toggle').addEventListener('click',()=>{showRadio=!showRadio;$('radio-toggle').textContent='Radio '+(showRadio?'on':'off');$('radio-toggle').setAttribute('aria-pressed',String(showRadio));draw();renderGuide();});
$('guide-open').addEventListener('click',()=>{guideVisible=!guideVisible;renderGuide();if(guideVisible)$('guide').scrollIntoView({block:'nearest'});});
$('guide-prev').addEventListener('click',()=>{guideStep=Math.max(0,guideStep-1);renderGuide();});
$('guide-next').addEventListener('click',()=>{if(guideStep===chapters.length-1)guideVisible=false;else guideStep++;renderGuide();});
$('guide-skip').addEventListener('click',()=>{guideVisible=false;renderGuide();});
canvas.addEventListener('click',e=>{
  if(!state)return;const rect=canvas.getBoundingClientRect(),x=Math.floor((e.clientX-rect.left)*canvas.width/rect.width/cell),y=Math.floor((e.clientY-rect.top)*canvas.height/rect.height/cell);
  const match=Object.entries(state.positions).filter(([a,p])=>p[0]===x&&p[1]===y).map(([a])=>a);
  if(match.length){selected=match[(match.indexOf(selected)+1)%match.length];render(state);}
});
$('receipt').addEventListener('click',()=>{if(receipt)downloadJson('signal_run_browser_receipt_v3.json',receipt);});
for(const b of document.querySelectorAll('button[data-action]'))b.disabled=true;
startRuntime();

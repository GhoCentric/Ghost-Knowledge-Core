'use strict';

const $=id=>document.getElementById(id);
let state=null, selected='red_guard',busy=false, showSight=true, showRadio=true, guideStep=0, guideVisible=true;
const canvas=$('map'),ctx=canvas.getContext('2d');
const colors={player:'#50f3cf',red:'#ff797d',amber:'#ffd16a',relay:'#c49aff',decoy:'#ff93d9',seal:'#ffed91'};
const cell=50;
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function text(x,y,t,c='#ddeaef',size=13){ctx.fillStyle=c;ctx.font='700 '+size+'px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(t,x,y);}
function center(p){return [p[0]*cell+cell/2,p[1]*cell+cell/2];}
function marker(x,y,shape,color,label,{filled=true,r=19,size=20}={}){
  ctx.beginPath();
  if(shape==='circle')ctx.arc(x,y,r,0,Math.PI*2);
  else if(shape==='square'){ctx.moveTo(x-r,y-r);ctx.lineTo(x+r,y-r);ctx.lineTo(x+r,y+r);ctx.lineTo(x-r,y+r);ctx.closePath();}
  else{
    const points=shape==='diamond'?[[0,-r],[r,0],[0,r],[-r,0]]:
      shape==='triangle'?[[0,-r],[r,r],[-r,r]]:
      [[-r*.55,-r],[r*.55,-r],[r,0],[r*.55,r],[-r*.55,r],[-r,0]];
    points.forEach(([dx,dy],i)=>i?ctx.lineTo(x+dx,y+dy):ctx.moveTo(x+dx,y+dy));ctx.closePath();
  }
  ctx.fillStyle=filled?color:'#101a26';ctx.fill();
  ctx.strokeStyle=filled?'#07121c':color;ctx.lineWidth=3;ctx.stroke();
  text(x,y+(shape==='triangle'?5:0),label,filled?'#07121c':color,size);
}
const nameOf=n=>n.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
const faction=a=>a.startsWith('red')?colors.red:colors.amber;
function line(a,b,color,dashed){
  ctx.strokeStyle=color;ctx.lineWidth=dashed?3:5;ctx.setLineDash(dashed?[9,6]:[]);
  ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();ctx.setLineDash([]);
}
function draw(){
  if(!state)return;
  ctx.clearRect(0,0,canvas.width,canvas.height);
  for(let y=0;y<state.map.length;y++)for(let x=0;x<state.map[y].length;x++){
    const blocked=state.map[y][x]==='#', px=x*cell,py=y*cell;
    ctx.fillStyle=blocked?'#3d5064':'#162435';
    ctx.fillRect(px,py,cell,cell);ctx.strokeStyle=blocked?'#62778a':'#2a3b4d';ctx.lineWidth=1;
    ctx.strokeRect(px+.5,py+.5,cell-1,cell-1);
    if(blocked){ctx.fillStyle='#27394b';ctx.fillRect(px+3,py+36,cell-6,10);}
  }
  if(showSight){
    // Merge by tile and faction. Two visible halves preserve overlap instead of
    // letting the last drawn faction obscure the first.
    const seen=new Map();
    for(const [actor,cells] of Object.entries(state.ui.sight)){
      const side=actor.startsWith('red')?'red':'amber';
      for(const [x,y] of cells){
        const key=x+','+y,tile=seen.get(key)||{x,y,red:false,amber:false,selected:false};
        tile[side]=true;tile.selected||=actor===selected;seen.set(key,tile);
      }
    }
    for(const {x,y,red,amber,selected:focus} of seen.values()){
      const px=x*cell+2,py=y*cell+2,w=cell-4;
      for(const [on,side] of [[red,'red'],[amber,'amber']])if(on){
        const both=red&&amber,offset=both&&side==='amber'?w/2:0,width=both?w/2:w;
        ctx.fillStyle=colors[side]+(focus?'78':'55');ctx.fillRect(px+offset,py,width,w);
        ctx.strokeStyle=colors[side]+(focus?'ff':'bd');ctx.lineWidth=focus?2.5:1.5;
        ctx.strokeRect(px+offset+.5,py+.5,width-1,w-1);
      }
    }
  }
  const p=state.points;
  for(const [key,points] of [['jam',p.relays],['decoy',p.decoys]]){
    const t=state.ui.tools[key];
    points.forEach((pos,i)=>{
      const ready=t.enabled&&t.near.includes(i);
      const [x,y]=center(pos);marker(x,y,key==='jam'?'hexagon':'square',key==='jam'?colors.relay:colors.decoy,key==='jam'?(state.jam?'×':'J'):'D',{filled:false,r:16,size:18});
      if(ready){const [x,y]=center(pos);ctx.strokeStyle=colors.player;ctx.lineWidth=3;ctx.strokeRect(x-22,y-22,44,44);}
    });
  }
  for(const [name,pos] of Object.entries(p.objectives))if(!state.collected.includes(name)){
    const [x,y]=center(pos);marker(x,y,'diamond',colors.seal,name,{filled:false,r:22,size:20});
  }
  for(const [name,pos] of Object.entries(p.exits)){
    const [ex,ey]=center(pos),open=state.ui.gates[name].open,gate=open?colors.player:colors.red;
    ctx.fillStyle=gate+'45';ctx.fillRect(ex-22,ey-22,44,44);ctx.strokeStyle=gate;ctx.lineWidth=3;ctx.strokeRect(ex-20,ey-20,40,40);text(ex,ey,open?(name==='north'?'↑':'→'):'×',gate,27);
  }
  const positions={...state.positions,player:state.player};
  if(showRadio){
    for(const m of state.ui.messages){
      const a=center(positions[m.speaker]),b=center(positions[m.listener]);
      const color=m.paused?colors.relay:faction(m.speaker);line(a,b,color,true);
      const x=a[0]+(b[0]-a[0])*m.progress,y=a[1]+(b[1]-a[1])*m.progress;
      ctx.beginPath();ctx.arc(x,y,6,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
    }
    for(const event of state.events.filter(x=>x.turn===state.turn&&x.kind==='report')){
      const to=event.text.split(' → ')[1]?.split(':')[0];
      if(positions[event.actor]&&positions[to])line(center(positions[event.actor]),center(positions[to]),'#f1cf77',false);
    }
  }
  for(const [a,pos] of Object.entries(positions)){
    const [x,y]=center(pos),palette=a==='player'?colors.player:faction(a);
    const label=a==='player'?'P':a.includes('dispatch')?'R':a.includes('witness')?'W':a.includes('scout')?'S':a.includes('rover')?'2':'1';
    const policy=state.actors[a]?.action||'';
    if(a===selected||policy.startsWith('pursue')||a==='player'&&state.ui.seeing.length){
      ctx.beginPath();ctx.arc(x,y,23,0,Math.PI*2);ctx.strokeStyle=policy.startsWith('pursue')?'#fff0ca':a==='player'?'#fe837c':'#e1f9ff';ctx.lineWidth=3;ctx.stroke();
    }
    const shape=a==='player'?'diamond':a.includes('dispatch')?'square':a.includes('witness')||a.includes('scout')?'triangle':'circle';
    marker(x,y,shape,palette,label,{r:a==='player'?22:18,size:20});
  }
}
const chapters=[
  ['Your mission','Pick up A and B by walking onto them. Only then can you use a clear exit.','The outlined gold diamonds are your targets. Both red gate squares start closed until you have both seals.'],
  ['Move and avoid sight','An accepted move or Wait advances one turn. Sight on shows outlined red or amber tiles within NPC line of sight; split tiles mean both factions can see them. Walls stop sight. Sight off hides only those tiles, not enemy vision.','North is up, east right, south down and west left. Tap a guard to highlight their current sight; this does not predict the next patrol move. Toggle Sight without spending a turn.'],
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
  let live='';$('guide-tip').textContent=tip;
  if(state){
    if(guideStep===0||guideStep===6)live+=' Seals: '+state.collected.length+'/2.';
    if(guideStep===1)live+=' Sight overlay: '+(showSight?'on':'off')+'. Currently visible to '+state.ui.seeing.length+' sensor(s).';
    if(guideStep===2)live+=' Decoy: '+state.ui.tools.decoy.reason+'.';
    if(guideStep===3)live+=' Radio overlay: '+(showRadio?'on':'off')+'. '+state.ui.messages.length+' queued now.';
    if(guideStep===4)live+=' Jam: '+state.ui.tools.jam.reason+'.';
    if(guideStep===5)live+=' Selected: '+nameOf(selected)+' — '+state.actors[selected].action+'.';
  }
  $('guide-live-state').textContent=live.trim();$('guide-prev').disabled=guideStep===0;
  $('guide-next').textContent=guideStep===chapters.length-1?'Finish':'Next';
}
const BEST_KEY='ghocore.signalrun2.crossedsignals.bestTurns.v1';
function readBest(){
  try{const raw=localStorage.getItem(BEST_KEY);if(raw===null)return null;
    const value=Number(raw);return Number.isInteger(value)&&value>0&&value<=100?value:null;
  }catch{return null;}
}
let bestTurns=readBest();
function renderOutcome(s){
  const panel=$('mission-result'),escaped=s.status==='escaped';
  panel.hidden=s.status==='playing';
  if(escaped&&(bestTurns===null||s.turn<bestTurns)){
    bestTurns=s.turn;try{localStorage.setItem(BEST_KEY,String(bestTurns));}catch{}
  }
  $('best-turns').textContent=bestTurns===null?'No extraction yet':'Best extraction: '+bestTurns+' turns';
  if(panel.hidden)return;
  panel.classList.toggle('victory',escaped);
  $('result-title').textContent=escaped?'MISSION COMPLETE':s.status==='caught'?'COURIER INTERCEPTED':'EXTRACTION WINDOW CLOSED';
  $('result-summary').textContent=escaped?'Both seals secured. You escaped.':'Try a different route or use a decoy to redirect the patrol.';
  $('result-stats').textContent=s.collected.length+'/2 seals · '+s.turn+' turns · '+(2-s.decoys_left)+' decoy charges used · '+(2-s.jams_left)+' jam charges used';
  $('result-best').textContent=escaped&&s.turn===bestTurns?'Matches your best extraction.':escaped?'Best: '+bestTurns+' turns. Can you beat it?':'';
}
function renderSignal(s){
  const current=s.events.filter(e=>e.turn===s.turn);
  const clue=current.find(e=>e.kind==='observe'&&e.text.startsWith('decoy creates false clue'));
  const jam=current.some(e=>e.kind==='jam');
  const deliveries=current.filter(e=>e.kind==='report');
  const notes=[];
  if(clue){
    const corrected=current.some(e=>e.kind==='observe'&&e.actor===clue.actor&&e.text.includes('direct sight'));
    notes.push('FALSE CLUE · '+nameOf(clue.actor)+' recorded '+clue.text.split(' → ')[1].toUpperCase()+(corrected?' — direct sight also recorded this turn.':'.'));
  }
  if(jam||s.jam)notes.push('RADIO JAM · '+(s.jam?s.jam+' turns of pause remaining.':'Pause ended after this turn.')+' Queued reports are retained.');
  if(deliveries.length)notes.push('RADIO RECEIVED · '+deliveries.map(e=>e.text).join(' | '));
  const signal=$('signal-feedback');
  signal.hidden=!notes.length;signal.replaceChildren(...notes.map(t=>el('p',t)));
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
  state=s;draw();renderTactical(s);renderSignal(s);renderOutcome(s);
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
    $('notice').textContent=s.accepted===false?'That action is unavailable. No turn spent.':action==='export'?'Gameplay evidence downloaded.':action==='save'?'In-memory checkpoint saved on both backends.':action==='load'?'Checkpoint restored and compared.':action.startsWith('decoy_')?'Decoy charge used. Check the signal feedback and enemy knowledge.':action==='jam'?'Radio jamming activated.':'';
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
$('receipt').addEventListener('click',()=>{if(receipt)downloadJson('signal_run_browser_receipt_controls_close_v1.json',receipt);});
for(const b of document.querySelectorAll('button[data-action]'))b.disabled=true;
startRuntime();

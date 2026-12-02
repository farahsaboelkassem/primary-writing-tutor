"""The Power-Up Sentences game page (HTML/CSS/JS), embedded so no separate .html file is needed."""

PAGE_HTML = r'''<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Power-Up Sentences</title>
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{--night:#15123b;--night2:#241d63;--card:#fff8e7;--ink:#15123b;--gold:#ffd23f;--pink:#ff5d8f;
--open:#4cc9f0;--det:#3ddc97;--verb:#ff9f1c;color-scheme:dark}
*{box-sizing:border-box}
html,body{margin:0;height:100%}
body{font-family:"Fredoka","Trebuchet MS",system-ui,sans-serif;color:#fff;background:radial-gradient(circle at 20% 15%,#3b2f9a 0,transparent 40%),radial-gradient(circle at 85% 80%,#6a2c91 0,transparent 38%),var(--night)}
#game{position:relative;max-width:940px;height:100%;min-height:580px;margin:0 auto;padding:8px 12px 12px;display:flex;flex-direction:column;gap:8px}
.hud{display:flex;justify-content:space-between;align-items:center;font-weight:600;font-size:18px;gap:8px}
.hud .mid{display:flex;align-items:center;gap:10px}
#score{color:var(--gold);font-size:24px;font-weight:700}
#combo{background:var(--pink);border-radius:999px;padding:0 12px;font-size:16px;font-weight:700;visibility:hidden}
#combo.on{visibility:visible;animation:pulse .5s}
.ib{border:2px solid #fff6;background:#ffffff1a;color:#fff;border-radius:12px;font-size:18px;cursor:pointer;padding:2px 10px;font-family:inherit}
.ib:hover,.ib:focus-visible{background:#ffffff40;outline:none}
#sentenceCard{background:var(--card);color:var(--ink);border-radius:22px;padding:18px 22px;min-height:104px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:clamp(22px,4.6vw,36px);font-weight:600;line-height:1.7;box-shadow:0 8px 0 #0006;white-space:pre-wrap}
#sentenceCard.surge{animation:surge 1.2s ease;box-shadow:0 0 0 6px var(--gold),0 0 50px var(--gold)}
.slot{display:inline-block;border-radius:12px;padding:0 10px;margin:0 2px;white-space:pre-wrap}
.slot.plain{border-bottom:4px dotted #8a86b3;color:#59557f}
.slot.active{animation:glow 1.1s ease-in-out infinite alternate}
.slot.active.c-open{--c:var(--open)}.slot.active.c-det{--c:var(--det)}.slot.active.c-verb{--c:var(--verb)}
.slot.up{color:var(--ink);font-weight:700}
.slot.up.c-open{background:var(--open)}.slot.up.c-det{background:var(--det)}.slot.up.c-verb{background:var(--verb)}
.slot.pop{animation:pop .6s cubic-bezier(.2,1.6,.4,1)}
#chips{display:flex;gap:8px;justify-content:center;flex-wrap:wrap}
.chip{border-radius:999px;padding:3px 14px;font-weight:600;font-size:16px;border:3px solid #ffffff40;color:#ffffffaa}
.chip.active{color:var(--ink);border-color:#fff}
.chip.active.c-open,.chip.done.c-open{background:var(--open)}.chip.active.c-det,.chip.done.c-det{background:var(--det)}.chip.active.c-verb,.chip.done.c-verb{background:var(--verb)}
.chip.done{color:var(--ink);border-color:transparent}
.chip.done:after{content:" ✓"}
#msg{min-height:50px;text-align:center;font-size:clamp(16px,2.7vw,20px);display:flex;align-items:center;justify-content:center;gap:12px;flex-wrap:wrap;padding:0 6px}
#msg b{color:var(--gold)}
#arena{position:relative;flex:1;min-height:250px;display:grid;grid-template-columns:140px 1fr;align-items:center;gap:6px;border-radius:24px;background:#ffffff0d;border:2px solid #ffffff22;overflow:hidden}
#pipBox{position:relative;display:flex;justify-content:center}
#pip{width:128px;height:150px;overflow:visible}
#pip .aura{fill:var(--gold);opacity:0;transition:opacity .5s,r .5s}
#pip .body{fill:#8d93b8;transition:fill .5s}
#pip .cape,#pip .crown,#pip .spark,#pip .awake,#pip .zzz{opacity:0;transition:opacity .4s}
#pip .asleep{opacity:1}
#pip .ball{fill:#8d93b8;transition:fill .5s}
#pip.l1 .body{fill:#ffd23f}#pip.l1 .ball{fill:#fff}#pip.l1 .awake{opacity:1}#pip.l1 .asleep{opacity:0}#pip.l1 .aura{opacity:.25}
#pip.l2 .body{fill:#ff9f1c}#pip.l2 .ball{fill:#fff}#pip.l2 .awake{opacity:1}#pip.l2 .asleep{opacity:0}#pip.l2 .cape{opacity:1}#pip.l2 .aura{opacity:.4}
#pip.l3 .body{fill:#ffe066}#pip.l3 .awake{opacity:1}#pip.l3 .asleep{opacity:0}#pip.l3 .cape{opacity:1}#pip.l3 .crown,#pip.l3 .spark{opacity:1}#pip.l3 .aura{opacity:.6;fill:var(--pink)}
#pip.l0 .zzz{opacity:1;animation:zz 2s ease-in-out infinite}
#pip.l3{animation:bob 1s ease-in-out infinite alternate}
#lvl{position:absolute;top:-4px;left:50%;transform:translateX(-50%);font-weight:700;font-size:22px;color:var(--gold);pointer-events:none;white-space:nowrap}
#orbs{display:flex;flex-wrap:wrap;gap:18px 22px;justify-content:center;align-content:center;padding:14px 10px;min-height:200px}
.orb{--c:var(--open);border:0;cursor:pointer;font-family:inherit;font-weight:600;font-size:clamp(17px,3vw,24px);line-height:1.25;color:var(--ink);
min-width:140px;max-width:270px;padding:16px 22px;border-radius:40px;background:radial-gradient(circle at 28% 22%,#fff9,transparent 38%),var(--c);
box-shadow:0 0 0 4px #ffffff55,0 0 30px var(--c);animation:rise .5s both,drift var(--t) ease-in-out .5s infinite alternate}
.orb.c-det{--c:var(--det)}.orb.c-verb{--c:var(--verb)}
.orb:hover,.orb:focus-visible{outline:none;filter:brightness(1.12);box-shadow:0 0 0 5px #fff,0 0 40px var(--c)}
.orb.dud{animation:shake .5s both;background:#8d93b8;box-shadow:none;color:#fff;text-decoration:line-through;pointer-events:none}
.orb.gone{animation:fade .5s both;pointer-events:none}
.orb.fly{visibility:hidden}
.fx{position:fixed;pointer-events:none;z-index:20}
#flash{position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none}
#flash.on{animation:flash .8s}
#overlay{position:absolute;inset:0;z-index:30;display:flex;align-items:center;justify-content:center;background:#15123bee;padding:14px}
#overlay[hidden]{display:none}
.panel{background:var(--card);color:var(--ink);border-radius:26px;padding:24px 26px;max-width:600px;width:100%;max-height:100%;overflow:auto;text-align:center}
.panel h1{margin:0 0 6px;font-size:clamp(30px,6vw,44px);line-height:1.1}
.panel p{margin:6px 0 14px;font-size:19px}
.big{border:0;background:var(--pink);color:#fff;font:700 22px/1 inherit;font-family:inherit;padding:14px 30px;border-radius:999px;cursor:pointer;box-shadow:0 5px 0 #b03a63}
.big:hover,.big:focus-visible{filter:brightness(1.1);outline:none}
.next{border:0;background:var(--gold);color:var(--ink);font:700 19px/1 inherit;font-family:inherit;padding:10px 24px;border-radius:999px;cursor:pointer;box-shadow:0 4px 0 #b8941f}
.tip{background:#ffffff1f;border-radius:14px;padding:6px 14px}
.stars{font-size:40px;letter-spacing:4px}
.list{text-align:left;margin:8px 0 16px;padding:0;list-style:none;font-size:17px;line-height:1.4}
.list li{margin:8px 0;padding:8px 12px;background:#fff;border-radius:12px;border-left:6px solid var(--det)}
.list s{color:#8a86b3}
@keyframes drift{from{transform:translate(0,0) rotate(0)}to{transform:translate(var(--dx),var(--dy)) rotate(var(--r))}}
@keyframes rise{from{transform:translateY(60px) scale(.6);opacity:0}to{transform:none;opacity:1}}
@keyframes pop{0%{transform:scale(.5)}100%{transform:scale(1)}}
@keyframes glow{from{box-shadow:0 0 0 3px var(--c)}to{box-shadow:0 0 0 6px var(--c),0 0 22px var(--c)}}
@keyframes pulse{0%{transform:scale(1.5)}100%{transform:scale(1)}}
@keyframes shake{0%,100%{transform:translateX(0)}20%,60%{transform:translateX(-10px)}40%,80%{transform:translateX(10px)}}
@keyframes fade{to{opacity:0;transform:scale(.5)}}
@keyframes flash{0%{opacity:.9}100%{opacity:0}}
@keyframes surge{0%,100%{transform:scale(1)}30%{transform:scale(1.05)}}
@keyframes zz{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
@keyframes bob{from{transform:translateY(0)}to{transform:translateY(-8px)}}
@media (max-width:560px){#arena{grid-template-columns:1fr;grid-template-rows:auto 1fr}#pip{width:84px;height:100px}}
@media (prefers-reduced-motion:reduce){.orb,#pip.l3,#pip.l0 .zzz,.slot.active{animation:none}}
</style>
</head>
<body>
<div id="game">
  <div class="hud">
    <div id="round">Sentence 1 of 6</div>
    <div class="mid"><span><span id="score">0</span> power</span><span id="combo"></span></div>
    <div><button class="ib" id="hear" title="Hear the sentence">🔊</button> <button class="ib" id="mute" title="Sound on or off">🔔</button></div>
  </div>
  <div id="sentenceCard"><div id="sentence"></div></div>
  <div id="chips"></div>
  <div id="msg"></div>
  <div id="arena">
    <div id="pipBox"><div id="lvl"></div>
      <svg id="pip" class="l0" viewBox="0 0 120 140" aria-hidden="true">
        <circle class="aura" cx="60" cy="86" r="58"/>
        <path class="cape" d="M34 80 Q8 100 14 132 Q40 118 52 110Z M86 80 Q112 100 106 132 Q80 118 68 110Z" fill="#e5484d"/>
        <line x1="60" y1="44" x2="60" y2="26" stroke="#59557f" stroke-width="4"/>
        <circle class="ball" cx="60" cy="22" r="8"/>
        <circle class="body" cx="60" cy="86" r="38"/>
        <g class="asleep"><path d="M42 84 Q49 91 56 84M64 84 Q71 91 78 84" stroke="#15123b" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M52 100 h16" stroke="#15123b" stroke-width="4" stroke-linecap="round"/></g>
        <g class="awake"><circle cx="48" cy="82" r="8" fill="#fff"/><circle cx="72" cy="82" r="8" fill="#fff"/><circle cx="50" cy="83" r="4.5" fill="#15123b"/><circle cx="74" cy="83" r="4.5" fill="#15123b"/><path d="M46 98 Q60 112 74 98Z" fill="#15123b"/><circle cx="36" cy="96" r="5" fill="#ff5d8f" opacity=".6"/><circle cx="84" cy="96" r="5" fill="#ff5d8f" opacity=".6"/></g>
        <path class="crown" d="M40 54 L46 36 L54 48 L60 32 L66 48 L74 36 L80 54Z" fill="#ffd23f" stroke="#b8941f" stroke-width="2"/>
        <g class="spark" fill="#fff"><path d="M14 40l3 7 7 3-7 3-3 7-3-7-7-3 7-3z"/><path d="M104 30l2 5 5 2-5 2-2 5-2-5-5-2 5-2z"/></g>
        <text class="zzz" x="84" y="46" font-size="22" font-weight="700" fill="#cfd2ff">z z</text>
      </svg>
    </div>
    <div id="orbs"></div>
    <div id="flash"></div>
    <div id="overlay"><div class="panel" id="panel"></div></div>
  </div>
</div>

<script>/*__POWERUP_DATA__*/</script>
<script>
// Talks to Streamlit when the game runs as a custom component (so the app can award XP).
function sendToStreamlit(type,extra){try{window.parent.postMessage(Object.assign({isStreamlitMessage:true,type:'streamlit:'+type},extra),'*')}catch(e){}}
let booted=false;
function boot(){
const $=id=>document.getElementById(id);
const DATA=window.POWERUP_DATA||{questions:[],seen:[]};
const R=DATA.rounds||6, SEEN_KEY='power_up_seen';
const ICON=n=>/open|start/i.test(n)?['🚀','c-open']:/verb|action/i.test(n)?['⚡','c-verb']:['💎','c-det'];
const SETS=(DATA.questions||[]).map(q=>({id:q.template,template:q.template,tip:q.tip||'',
  slots:[1,2,3].map(n=>({name:q['slot'+n+'_name'],plain:q['slot'+n+'_plain'],why:q['slot'+n+'_why']||'',
    good:[q['slot'+n+'_good1'],q['slot'+n+'_good2']].filter(Boolean)}))}));
let queue=[],idx=0,score=0,combo=0,cur=null,lock=true,muted=false,actx=null,results=[],totalMistakes=0;

const shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}return a};
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');
const wait=ms=>new Promise(r=>setTimeout(r,ms));

function beep(notes,type='sine',vol=.14){
  if(muted)return;
  try{actx=actx||new (window.AudioContext||window.webkitAudioContext)();let t=actx.currentTime;
    notes.forEach(([f,d])=>{const o=actx.createOscillator(),g=actx.createGain();o.type=type;o.frequency.value=f;
      g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(.001,t+d);o.connect(g);g.connect(actx.destination);o.start(t);o.stop(t+d);t+=d*.85});}catch(e){}
}

/* never repeat a sentence until every one has been played */
function loadSeen(){const s=new Set(DATA.seen||[]);try{JSON.parse(localStorage.getItem(SEEN_KEY)||'[]').forEach(x=>s.add(x))}catch(e){}return s}
function markSeen(id){try{const s=loadSeen();s.add(id);localStorage.setItem(SEEN_KEY,JSON.stringify([...s]))}catch(e){}(DATA.seen=DATA.seen||[]).push(id)}
function choose(n){
  const seen=loadSeen(),fresh=shuffle(SETS.filter(s=>!seen.has(s.id)));
  if(fresh.length>=n)return fresh.slice(0,n);
  const all=new Set(SETS.map(s=>s.id));DATA.seen=(DATA.seen||[]).filter(i=>!all.has(i));
  try{localStorage.setItem(SEEN_KEY,JSON.stringify([...seen].filter(i=>!all.has(i))))}catch(e){}
  return fresh.concat(shuffle(SETS.filter(s=>!fresh.includes(s))).slice(0,n-fresh.length));
}

function segs(){
  return cur.set.template.split(/(\{s[123]\})/).filter(x=>x!=='').map(p=>{
    const m=p.match(/^\{s([123])\}$/);
    if(!m)return{t:p};
    const k=+m[1]-1,v=cur.state[k];
    return{slot:k,t:v??cur.set.slots[k].plain,up:v!=null};
  });
}
function renderSentence(pop){
  const a=segs();
  for(const s of a){const i=s.t.search(/[A-Za-z]/);if(i>=0){s.t=s.t.slice(0,i)+s.t[i].toUpperCase()+s.t.slice(i+1);break}}
  $('sentence').innerHTML=a.map(s=>s.slot==null?esc(s.t):
    `<span class="slot ${s.up?'up':'plain'} ${ICON(cur.set.slots[s.slot].name)[1]}${s.slot===cur.step&&!cur.done?' active':''}${pop===s.slot?' pop':''}" data-slot="${s.slot}">${esc(s.t)}</span>`).join('');
}
function renderChips(){
  $('chips').innerHTML=cur.set.slots.map((s,i)=>{const [ic,c]=ICON(s.name);
    return `<span class="chip ${c} ${cur.state[i]!=null?'done':i===cur.step&&!cur.done?'active':''}">${ic} ${esc(s.name)}</span>`}).join('');
}
function hud(){$('round').textContent=`Sentence ${Math.min(idx+1,queue.length)} of ${queue.length}`;$('score').textContent=score;
  const c=$('combo');if(combo>=2){c.textContent=`Combo x${Math.min(combo,3)}`;c.className='on'}else{c.className='';c.textContent=''}}
function setLevel(n,show){
  $('pip').setAttribute('class','l'+n);
  if(show&&n>0){const l=$('lvl');l.textContent=n===3?'Max power!':`Level ${n+1}`;l.animate([{opacity:0,transform:'translate(-50%,10px)'},{opacity:1,transform:'translate(-50%,-6px)'},{opacity:0,transform:'translate(-50%,-26px)'}],{duration:1400})}
}

function showOrbs(){
  const slot=cur.set.slots[cur.step],[ic,c]=ICON(slot.name);
  renderSentence();renderChips();
  $('msg').innerHTML=`${ic} <span>Tap the power-up that makes the <b>${esc(slot.name.toLowerCase())}</b> stronger.</span>`;
  const opts=shuffle([...slot.good.map(t=>({t,good:true})),{t:slot.plain,good:false}]);
  $('orbs').innerHTML='';
  opts.forEach(o=>{
    const b=document.createElement('button');b.className='orb '+c;b.textContent=o.t;
    b.style.setProperty('--t',(2.4+Math.random()*1.6).toFixed(1)+'s');
    b.style.setProperty('--dx',((Math.random()-.5)*26).toFixed(0)+'px');
    b.style.setProperty('--dy',((Math.random()-.5)*26).toFixed(0)+'px');
    b.style.setProperty('--r',((Math.random()-.5)*5).toFixed(1)+'deg');
    b.onclick=()=>pick(b,o);$('orbs').appendChild(b);
  });
  lock=false;
}

function burst(el,color){
  const r=el.getBoundingClientRect(),cx=r.left+r.width/2,cy=r.top+r.height/2;
  for(let i=0;i<14;i++){
    const p=document.createElement('div');p.className='fx';p.textContent=['✨','⭐','💥'][i%3];p.style.cssText+=`left:${cx}px;top:${cy}px;font-size:${14+Math.random()*14}px`;
    document.body.appendChild(p);
    const a=Math.random()*6.28,d=50+Math.random()*80;
    p.animate([{transform:'translate(-50%,-50%) scale(.4)',opacity:1},{transform:`translate(${Math.cos(a)*d-12}px,${Math.sin(a)*d-12}px) scale(1.2)`,opacity:0}],{duration:800,easing:'ease-out'}).onfinish=()=>p.remove();
  }
}
async function fly(btn,target){
  const a=btn.getBoundingClientRect(),b=target.getBoundingClientRect();
  const c=btn.cloneNode(true);c.className+=' fx';c.style.cssText+=`left:${a.left}px;top:${a.top}px;width:${a.width}px;animation:none;margin:0`;
  document.body.appendChild(c);btn.classList.add('fly');
  const dx=b.left+b.width/2-(a.left+a.width/2),dy=b.top+b.height/2-(a.top+a.height/2);
  await c.animate([{transform:'none',opacity:1},{transform:`translate(${dx}px,${dy}px) scale(.35)`,opacity:.3}],{duration:550,easing:'cubic-bezier(.5,0,.8,.4)'}).finished.catch(()=>{});
  c.remove();
}

async function pick(btn,o){
  if(lock)return;
  const slot=cur.set.slots[cur.step];
  if(!o.good){
    cur.mistakes++;totalMistakes++;combo=0;hud();btn.classList.add('dud');beep([[260,.18],[200,.25]],'triangle',.12);
    $('msg').innerHTML=`<span>Not that one. “${esc(o.t)}” is the plain choice. ${esc(slot.why)}</span>`;
    await wait(1100);btn.classList.add('gone');await wait(400);btn.remove();return;
  }
  lock=true;combo++;const pts=10*Math.min(combo,3);score+=pts;hud();
  document.querySelectorAll('.orb').forEach(x=>{if(x!==btn)x.classList.add('gone')});
  const target=document.querySelector(`[data-slot="${cur.step}"]`);
  beep([[523+cur.step*110,.1],[784+cur.step*110,.16]],'square',.1);
  await fly(btn,target);
  const k=cur.step;cur.state[k]=o.t;
  const lvl=cur.state.filter(x=>x!=null).length;
  cur.step=k+1;cur.done=lvl===3;
  renderSentence(k);renderChips();setLevel(lvl,true);burst(document.querySelector(`[data-slot="${k}"]`));
  $('orbs').innerHTML='';
  $('msg').innerHTML=`<span><b>+${pts}</b> ${esc(slot.why)}</span>`;
  if(cur.done)return surge();
  await wait(2200);showOrbs();
}

async function surge(){
  beep([[523,.1],[659,.1],[784,.1],[1047,.3]],'square',.1);
  $('flash').className='';void $('flash').offsetWidth;$('flash').className='on';
  $('sentenceCard').classList.add('surge');
  let bonus='';if(cur.mistakes===0){score+=20;bonus=' Perfect round, +20!'}
  hud();
  const final=$('sentence').textContent;
  results.push({id:cur.set.id,before:plainSentence(),after:final,mistakes:cur.mistakes});
  const last=idx>=queue.length-1;
  $('msg').innerHTML=`<span><b>Power surge!</b>${bonus}</span>`;
  await wait(900);
  $('orbs').innerHTML=`<div class="panel tip" style="max-width:520px;color:#fff;background:#ffffff1f"><p style="margin:6px 0;font-size:18px">✍️ Writer’s tip: ${esc(cur.set.tip)}</p><button class="next" id="nx">${last?'See my score':'Next sentence'}</button></div>`;
  $('nx').onclick=()=>{idx++;nextRound()};
}
function plainSentence(){
  const a=cur.set.template.split(/(\{s[123]\})/).filter(x=>x!=='').map(p=>{const m=p.match(/^\{s([123])\}$/);return m?cur.set.slots[+m[1]-1].plain:p}).join('');
  return a.slice(0,1).toUpperCase()+a.slice(1);
}

function nextRound(){
  if(idx>=queue.length)return endGame();
  cur={set:queue[idx],state:[null,null,null],step:0,done:false,mistakes:0};
  markSeen(cur.set.id);$('sentenceCard').classList.remove('surge');
  setLevel(0);hud();showOrbs();
}

function panel(html){$('panel').innerHTML=html;$('overlay').hidden=false}
function menu(){
  if(!SETS.length){panel('<h1>Power-Up Sentences</h1><p>No sentences found. Check that sentence_powerup.csv has rows.</p>');return}
  panel(`<h1>Power-Up Sentences</h1>
   <p>Pip is fast asleep because the sentences are plain. Tap the power-ups that make each sentence stronger and wake Pip up!</p>
   <button class="big" id="go">Start</button>`);
  $('go').onclick=start;
}
function start(){
  queue=choose(Math.min(R,SETS.length));idx=0;score=0;combo=0;results=[];totalMistakes=0;
  $('overlay').hidden=true;beep([[523,.08]],'square',.1);nextRound();
}
function endGame(){
  setLevel(3);$('orbs').innerHTML='';
  const stars=totalMistakes===0?3:totalMistakes<=queue.length?2:1;
  panel(`<h1>${score} power!</h1><div class="stars" aria-label="${stars} stars">${'⭐'.repeat(stars)}</div>
   <p>${stars===3?'Perfect power-ups, every time!':stars===2?'Great writing power!':'Good work. Play again to get even stronger.'}</p>
   <ul class="list">${results.map(r=>`<li><s>${esc(r.before)}</s><br><b>${esc(r.after)}</b></li>`).join('')}</ul>
   <button class="big" id="again">Play again</button>`);
  $('again').onclick=start;
  try{window.parent.postMessage({type:'power_up_result',score,sentences:results,mistakes:totalMistakes},'*')}catch(e){}
  sendToStreamlit('setComponentValue',{dataType:'json',value:{score,mistakes:totalMistakes,total:queue.length,
    ids:results.map(r=>r.id),perfectIds:results.filter(r=>r.mistakes===0).map(r=>r.id),nonce:Date.now()+':'+Math.random()}});
}

$('hear').onclick=()=>{if(!cur||!('speechSynthesis' in window))return;
  const u=new SpeechSynthesisUtterance($('sentence').textContent);u.lang='en-GB';u.rate=.85;speechSynthesis.cancel();speechSynthesis.speak(u)};
$('mute').onclick=()=>{muted=!muted;$('mute').textContent=muted?'🔕':'🔔'};
hud();menu();
}
if(window.POWERUP_DATA||window.parent===window){booted=true;boot()}   // injected data, or opened on its own
else{                                                                  // Streamlit component: wait for the data
  window.addEventListener('message',e=>{
    const m=e.data;
    if(!booted&&m&&m.type==='streamlit:render'&&m.args&&m.args.data){
      booted=true;window.POWERUP_DATA=m.args.data;
      sendToStreamlit('setFrameHeight',{height:m.args.height||760});
      boot();
    }
  });
  sendToStreamlit('componentReady',{apiVersion:1});
}
</script>
</body>
</html>
'''

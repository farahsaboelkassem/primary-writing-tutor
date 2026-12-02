"""The Spelling Ducks game page (HTML/CSS/JS), embedded so no separate .html file is needed."""

PAGE_HTML = r'''<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spelling Ducks</title>
<link href="https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;700;800&display=swap" rel="stylesheet">
<style>
:root{--ink:#23224a;--good:#2fa84f;--bad:#e5484d;--grass:#58b947;--grass2:#3a8f36;--panel:#fffdf5;color-scheme:light}
*{box-sizing:border-box}
html,body{margin:0;height:100%}
body{font-family:"Baloo 2","Trebuchet MS",system-ui,sans-serif;color:var(--ink);background:#dff3ff}
#game{position:relative;max-width:920px;height:100%;min-height:560px;margin:0 auto;display:flex;flex-direction:column;padding:8px 10px 10px}
.hud{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:2px 6px 8px;font-weight:700;font-size:18px}
.hud .r{display:flex;align-items:center;gap:8px}
.icon-btn{border:2px solid var(--ink);background:var(--panel);border-radius:10px;font-size:18px;cursor:pointer;padding:2px 8px;line-height:1.4;font-family:inherit}
#panel{position:relative;background:var(--panel);border:3px solid var(--ink);border-radius:18px;padding:12px 56px 12px 16px;text-align:center;font-size:clamp(21px,4.2vw,32px);font-weight:700;line-height:1.35;min-height:72px;display:flex;align-items:center;justify-content:center}
#hear{position:absolute;right:10px;top:50%;transform:translateY(-50%)}
.blank{display:inline-block;min-width:3.4em;padding:0 .25em;margin:0 .1em;border-bottom:4px dashed var(--ink);color:transparent;border-radius:6px}
.blank.good{color:var(--good);border-bottom:4px solid var(--good);background:#e6f7ea}
#msg{min-height:44px;padding:6px 8px;text-align:center;font-size:clamp(16px,2.6vw,20px);font-weight:500;display:flex;justify-content:center;align-items:center;gap:12px;flex-wrap:wrap}
#msg b{font-weight:800}
.next{border:3px solid var(--ink);background:#ffd23f;color:var(--ink);font:800 18px/1 inherit;font-family:inherit;padding:8px 18px;border-radius:12px;cursor:pointer}
#sky{position:relative;flex:1;min-height:300px;border:3px solid var(--ink);border-radius:18px;overflow:hidden;background:linear-gradient(#7fd0ff 0%,#c8ecff 70%,#eaf9ff 100%);
cursor:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' fill='none' stroke='%23e5484d' stroke-width='3'><circle cx='16' cy='16' r='10'/><path d='M16 1v8M16 23v8M1 16h8M23 16h8'/></svg>") 16 16,crosshair;touch-action:manipulation}
.sun{position:absolute;right:6%;top:8%;width:70px;height:70px;border-radius:50%;background:#ffd23f;box-shadow:0 0 0 12px #ffe58a66}
.cloud{position:absolute;height:26px;border-radius:20px;background:#fff;opacity:.9}
.cloud:before{content:"";position:absolute;left:20%;top:-14px;width:40%;height:28px;border-radius:50%;background:#fff}
.ground{position:absolute;left:0;right:0;bottom:0;height:64px;background:linear-gradient(var(--grass),var(--grass2));border-top:4px solid #2c7a2b}
.ground:before{content:"";position:absolute;left:0;right:0;top:-18px;height:18px;background:radial-gradient(circle at 10px 18px,var(--grass) 9px,transparent 10px) 0 0/22px 18px repeat-x}
#dog{position:absolute;left:3%;bottom:34px;font-size:46px;line-height:1;z-index:3;pointer-events:none}
#dog.hop{animation:hop .6s ease}
#dog.hop:after{content:"Woof!";position:absolute;left:52px;top:-10px;font:800 16px/1 inherit;font-family:inherit;background:#fff;border:2px solid var(--ink);border-radius:10px;padding:4px 8px;color:var(--ink)}
@keyframes hop{0%,100%{transform:translateY(0)}40%{transform:translateY(-34px)}}
.duck{position:absolute;left:0;top:0;width:132px;z-index:2;will-change:transform;user-select:none;-webkit-user-select:none}
.duck svg{display:block;width:112px;height:84px;margin:0 auto}
.duck .wing{transform-box:fill-box;transform-origin:85% 40%;animation:flap .28s ease-in-out infinite alternate}
@keyframes flap{from{transform:rotate(18deg) scaleY(1)}to{transform:rotate(-28deg) scaleY(.6)}}
.tag{display:block;margin:-2px auto 0;width:max-content;max-width:132px;background:#fff;border:3px solid var(--ink);border-radius:12px;padding:0 12px;font-size:23px;font-weight:800;line-height:1.35}
.duck.wrong .tag{background:#ffd9da;border-color:var(--bad)}
.duck.right .tag{background:#d6f5de;border-color:var(--good);box-shadow:0 0 0 5px #2fa84f55}
#overlay{position:absolute;inset:0;z-index:10;display:flex;align-items:center;justify-content:center;background:#23224acc;padding:14px}
#overlay[hidden]{display:none}
.card{background:var(--panel);border:4px solid var(--ink);border-radius:22px;padding:22px 24px;max-width:560px;width:100%;text-align:center;max-height:100%;overflow:auto}
.card h1{margin:0 0 4px;font-size:clamp(30px,6vw,44px);line-height:1.1}
.card p{margin:6px 0 14px;font-size:18px;font-weight:500}
.modes{display:grid;gap:10px}
.mode{border:3px solid var(--ink);background:#fff;color:var(--ink);border-radius:14px;padding:10px 14px;cursor:pointer;font-family:inherit;font-size:20px;font-weight:800;text-align:left}
.mode small{display:block;font-size:15px;font-weight:500}
.mode:hover,.mode:focus-visible,.next:hover,.icon-btn:hover{background:#ffe58a;outline:none}
.miss{margin:6px 0 14px;font-size:18px;font-weight:700;line-height:1.7}
.miss span{display:inline-block;background:#e6f7ea;border:2px solid var(--good);border-radius:10px;padding:0 10px;margin:2px 3px}
.stars{font-size:38px;letter-spacing:4px}
@media (prefers-reduced-motion:reduce){.duck .wing{animation:none}#dog.hop{animation:none}}
</style>
</head>
<body>
<div id="game">
  <div class="hud">
    <div id="round">Round 1 of 10</div>
    <div>Score: <span id="score">0</span></div>
    <div class="r"><span id="hearts" aria-label="Lives"></span><button class="icon-btn" id="mute" title="Sound on or off">🔔</button></div>
  </div>
  <div id="panel"><span id="sentence"></span><button class="icon-btn" id="hear" title="Hear the sentence">🔊</button></div>
  <div id="msg">Tap the duck with the right spelling.</div>
  <div id="sky">
    <div class="sun"></div>
    <div class="cloud" style="left:8%;top:14%;width:110px"></div>
    <div class="cloud" style="left:48%;top:30%;width:84px"></div>
    <div class="ground"></div>
    <div id="dog">🐕</div>
    <div id="overlay"><div class="card" id="card"></div></div>
  </div>
</div>

<script>/*__DUCKS_DATA__*/</script>
<script>
// Talks to Streamlit when the game runs as a custom component (so the app can award XP).
function sendToStreamlit(type,extra){try{window.parent.postMessage(Object.assign({isStreamlitMessage:true,type:'streamlit:'+type},extra),'*')}catch(e){}}
let booted=false;
function boot(){
const DATA=window.DUCKS_DATA||{questions:[],seen:[]};
const BANK=(DATA.questions||[]).map(q=>({cat:q.category,s:q.sentence,a:q.answer,
  w:[q.wrong1,q.wrong2,q.wrong3].filter(Boolean),h:q.hint||'',snd:q.sound||'',id:q.sentence+'|'+q.answer}));
const CATS=[...new Set(BANK.map(q=>q.cat))];
const SEEN_KEY='spelling_ducks_seen';
const CAT_NOTES={'Sound spellings':'Choose the right letters for a sound','Homophones':'Same sound, different spelling'};
const $=id=>document.getElementById(id), sky=$('sky'), N=DATA.rounds||10, GROUND=70, DW=132, DH=128;
let queue=[],idx=0,score=0,lives=3,missed=[],got=[],item=null,locked=true,ducks=[],mode='mix',muted=false,actx=null,last=0;

const shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}return a};

function beep(notes,type){
  if(muted)return;
  try{
    actx=actx||new (window.AudioContext||window.webkitAudioContext)();
    let t=actx.currentTime;
    notes.forEach(([f,d])=>{
      const o=actx.createOscillator(),g=actx.createGain();
      o.type=type;o.frequency.value=f;g.gain.setValueAtTime(.15,t);g.gain.exponentialRampToValueAtTime(.001,t+d);
      o.connect(g);g.connect(actx.destination);o.start(t);o.stop(t+d);t+=d*.9;
    });
  }catch(e){}
}

const DUCK_SVG=`<svg viewBox="0 0 124 90" aria-hidden="true">
<path d="M20 50 L2 36 L28 42Z" fill="#8a5a2b"/>
<ellipse cx="56" cy="56" rx="40" ry="25" fill="#b9773a"/>
<path d="M44 66 Q60 78 84 66 Q70 74 44 66Z" fill="#d9a066"/>
<rect x="80" y="30" width="18" height="6" rx="3" fill="#fff"/>
<circle cx="94" cy="28" r="18" fill="#1f8a58"/>
<path d="M108 28 Q125 29 122 38 Q112 42 106 36Z" fill="#f7a81b"/>
<circle cx="99" cy="23" r="3.6" fill="#222"/><circle cx="100.2" cy="22" r="1.2" fill="#fff"/>
<ellipse class="wing" cx="52" cy="52" rx="22" ry="12" fill="#8e5a2a"/>
</svg>`;

function makeDuck(word,i,total,round){
  const el=document.createElement('div');el.className='duck';
  el.innerHTML=DUCK_SVG+'<span class="tag"></span>';
  el.querySelector('.tag').textContent=word;
  sky.appendChild(el);
  const W=sky.clientWidth,H=sky.clientHeight,lim=Math.max(20,H-GROUND-DH-10),band=lim/total;
  const sp=(70+round*7)*(.8+Math.random()*.5),d={el,word,state:'fly',
    x:Math.random()*(W-DW),by:Math.min(lim-20,12+i*band+Math.random()*band*.4)+14,amp:10+Math.random()*14,
    f:1+Math.random()*1.4,p:Math.random()*6,vx:(Math.random()<.5?-1:1)*sp,vy:0,rot:0,vr:0,y:0};
  el.addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();pick(d)});
  return d;
}

function clearDucks(){ducks.forEach(d=>d.el.remove());ducks=[]}

function drawHud(){
  $('round').textContent=`Round ${Math.min(idx+1,queue.length||N)} of ${queue.length||N}`;
  $('score').textContent=score;
  $('hearts').textContent='❤️'.repeat(lives)+'🤍'.repeat(3-lives);
}

function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;')}

function nextRound(){
  if(idx>=queue.length||lives<=0)return endGame();
  item=queue[idx];
  const [pre,post]=item.s.split('___');markSeen(item.id);
  $('sentence').innerHTML=esc(pre)+'<span class="blank" id="blank">?</span>'+esc(post);
  $('msg').textContent='Tap the duck with the right spelling.'+(item.snd?'  (Sound: '+item.snd+')':'');
  clearDucks();
  ducks=shuffle([item.a,...item.w]).map((w,i,a)=>makeDuck(w,i,a.length,idx));
  locked=false;drawHud();
}

function fillBlank(){const b=$('blank');b.textContent=item.a;b.classList.add('good')}

function pick(d){
  if(locked||d.state!=='fly')return;
  locked=true;d.state='fall';d.vy=-160;d.vr=(Math.random()<.5?-1:1)*160;
  if(d.word===item.a){
    score++;got.push(item.id);beep([[660,.1],[880,.1],[1175,.18]],'square');
    fillBlank();
    $('msg').innerHTML=`<b>Yes!</b> ${esc(item.a)} is correct.`;
    ducks.forEach(o=>{if(o!==d&&o.state==='fly'){o.state='leave'}});
    const dog=$('dog');dog.classList.remove('hop');void dog.offsetWidth;dog.classList.add('hop');
    idx++;drawHud();setTimeout(nextRound,1500);
  }else{
    lives--;missed.push(item);beep([[220,.2],[160,.3]],'sawtooth');
    d.el.classList.add('wrong');
    const right=ducks.find(o=>o.word===item.a);if(right)right.el.classList.add('right');
    fillBlank();
    $('msg').innerHTML=`<span><b>Not quite.</b> The right spelling is <b>${esc(item.a)}</b>.${item.h?' '+esc(item.h):''}</span>`;
    const b=document.createElement('button');b.className='next';b.textContent=lives>0?'Next word':'See my score';
    b.onclick=()=>{idx++;nextRound()};$('msg').appendChild(b);
    drawHud();
  }
}

function loop(t){
  const dt=Math.min(.05,(t-last)/1000||0);last=t;
  const W=sky.clientWidth,H=sky.clientHeight;
  for(const d of ducks){
    if(d.state==='fly'){
      d.x+=d.vx*dt;
      if(d.x<0){d.x=0;d.vx=Math.abs(d.vx)}
      if(d.x>W-DW){d.x=W-DW;d.vx=-Math.abs(d.vx)}
      d.y=d.by+Math.sin(t/1000*d.f+d.p)*d.amp;
    }else if(d.state==='fall'){
      d.vy+=1000*dt;d.y+=d.vy*dt;d.rot+=d.vr*dt;
      if(d.y>H-GROUND+20){d.el.style.visibility='hidden';d.state='gone'}
    }else if(d.state==='leave'){
      d.y-=420*dt;d.x+=d.vx*dt*1.6;
      if(d.y<-DH-20)d.state='gone',d.el.style.visibility='hidden';
    }
    if(d.state!=='gone'){
      d.el.style.transform=`translate(${d.x}px,${d.y}px) rotate(${d.rot}deg)`;
      const s=d.el.querySelector('svg');s.style.transform=d.vx<0?'scaleX(-1)':'none';
    }
  }
  requestAnimationFrame(loop);
}

function overlay(html){const o=$('overlay');$('card').innerHTML=html;o.hidden=false}

function loadSeen(){
  const s=new Set(DATA.seen||[]);
  try{JSON.parse(localStorage.getItem(SEEN_KEY)||'[]').forEach(x=>s.add(x))}catch(e){}
  return s;
}
function markSeen(id){
  try{const s=loadSeen();s.add(id);localStorage.setItem(SEEN_KEY,JSON.stringify([...s]))}catch(e){}
  (DATA.seen=DATA.seen||[]).push(id);
}
// Choose n questions, using ones not seen yet first. When a pool runs out, it starts again.
function choose(pool,n){
  const seen=loadSeen();
  const fresh=shuffle(pool.filter(q=>!seen.has(q.id)));
  if(fresh.length>=n)return fresh.slice(0,n);
  const used=new Set(pool.map(q=>q.id));
  DATA.seen=(DATA.seen||[]).filter(id=>!used.has(id));
  try{localStorage.setItem(SEEN_KEY,JSON.stringify([...seen].filter(id=>!used.has(id))))}catch(e){}
  const rest=shuffle(pool.filter(q=>!fresh.includes(q))).slice(0,n-fresh.length);
  return fresh.concat(rest);
}

function menu(){
  clearDucks();
  if(!BANK.length){overlay(`<h1>Spelling Ducks</h1><p>No questions found. Check that spelling_ducks.csv has rows.</p>`);return}
  const note={};CATS.forEach(c=>note[c]=BANK.filter(q=>q.cat===c).length);
  overlay(`<h1>Spelling Ducks</h1>
  <p>Read the sentence. Tap the duck with the right spelling. You have three lives.</p>
  <div class="modes">`+CATS.map((c,i)=>`<button class="mode" data-i="${i}">${esc(c)}<small>${CAT_NOTES[c]?esc(CAT_NOTES[c])+' · ':''}${note[c]} sentences</small></button>`).join('')+
  (CATS.length>1?`<button class="mode" data-i="-1">Mixed<small>All the games together</small></button>`:'')+`</div>`);
  document.querySelectorAll('.mode').forEach(b=>b.onclick=()=>start(+b.dataset.i<0?'*':CATS[+b.dataset.i]));
}

function start(m){
  mode=m;
  const n=Math.min(N,BANK.length);
  let pool;
  if(m==='*'){
    const per=Math.ceil(n/CATS.length);
    pool=shuffle(CATS.flatMap(c=>choose(BANK.filter(q=>q.cat===c),Math.min(per,BANK.filter(q=>q.cat===c).length)))).slice(0,n);
  }else pool=choose(BANK.filter(q=>q.cat===m),n);
  queue=shuffle(pool);idx=0;score=0;lives=3;missed=[];got=[];
  $('overlay').hidden=true;beep([[523,.08]],'square');nextRound();
}

function endGame(){
  clearDucks();drawHud();
  const stars=score>=9?3:score>=6?2:score>=3?1:0;
  const msg=lives<=0?'Out of lives, but every try helps you learn.':score>=9?'Superb spelling!':score>=6?'Great work!':'Good effort. Practise and play again.';
  const miss=missed.length?`<p>Words to practise:</p><div class="miss">${missed.map(m=>`<span>${esc(m.a)}${m.snd?` <small>(${esc(m.snd)})</small>`:''}</span>`).join('')}</div>`:'<p>You spelled every word right!</p>';
  overlay(`<h1>${score} out of ${queue.length}</h1>
  <div class="stars" aria-label="${stars} stars">${'⭐'.repeat(stars)||'🦆'}</div>
  <p>${msg}</p>${miss}
  <div class="modes">
   <button class="mode" id="again">Play again</button>
   <button class="mode" id="change">Choose a different game</button>
  </div>`);
  $('again').onclick=()=>start(mode);$('change').onclick=menu;
  const result={mode,score,total:queue.length,missed:missed.map(m=>m.a),correctIds:got.slice(),nonce:Date.now()+':'+Math.random()};
  try{window.parent.postMessage(Object.assign({type:'spelling_ducks_result'},result),'*')}catch(e){}
  sendToStreamlit('setComponentValue',{value:result,dataType:'json'});
}

$('hear').onclick=e=>{
  e.stopPropagation();
  if(!item||!('speechSynthesis' in window))return;
  const u=new SpeechSynthesisUtterance(item.s.replace('___','blank'));u.lang='en-GB';u.rate=.85;
  speechSynthesis.cancel();speechSynthesis.speak(u);
};
$('mute').onclick=()=>{muted=!muted;$('mute').textContent=muted?'🔕':'🔔'};

drawHud();menu();requestAnimationFrame(loop);
}
if(window.DUCKS_DATA||window.parent===window){booted=true;boot()}   // injected data, or opened on its own
else{                                                              // Streamlit component: wait for the data
  window.addEventListener('message',e=>{
    const m=e.data;
    if(!booted&&m&&m.type==='streamlit:render'&&m.args&&m.args.data){
      booted=true;window.DUCKS_DATA=m.args.data;
      sendToStreamlit('setFrameHeight',{height:m.args.height||680});
      boot();
    }
  });
  sendToStreamlit('componentReady',{apiVersion:1});
}
</script>
</body>
</html>
'''

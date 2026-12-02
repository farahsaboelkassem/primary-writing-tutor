"""The PEEL Paragraph Builder game page (HTML/CSS/JS), embedded so no separate .html file is needed."""

PAGE_HTML = r'''<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PEEL Paragraph Builder</title>
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Patrick+Hand&display=swap" rel="stylesheet">
<style>
:root{--desk:#0f4c5c;--desk2:#0b3a47;--paper:#fffef9;--ink:#1d2a33;--gold:#ffd23f;--pink:#ff5d8f;
--p:#2563eb;--pt:#dbeafe;--e:#16a34a;--et:#dcfce7;--x:#d97706;--xt:#fef3c7;--l:#9333ea;--lt:#f3e8ff;color-scheme:light}
*{box-sizing:border-box}
html,body{margin:0;min-height:100%}
body{font-family:"Fredoka","Trebuchet MS",system-ui,sans-serif;color:#fff;background:repeating-linear-gradient(45deg,var(--desk) 0 22px,var(--desk2) 22px 44px)}
#game{position:relative;max-width:900px;min-height:100vh;margin:0 auto;padding:10px 12px 28px;display:flex;flex-direction:column;gap:10px}
.hud{display:flex;justify-content:space-between;align-items:center;gap:8px;font-weight:600;font-size:18px;flex-wrap:wrap}
#topic{font-size:clamp(18px,3.4vw,24px);font-weight:700;color:var(--gold)}
#score{color:var(--gold);font-weight:700;font-size:22px}
#combo{background:var(--pink);border-radius:999px;padding:0 12px;font-size:15px;font-weight:700;margin-left:8px}
#combo:empty{display:none}
.ib{border:2px solid #fff6;background:#ffffff1f;color:#fff;border-radius:12px;font-size:18px;cursor:pointer;padding:2px 10px;font-family:inherit}
.ib:hover,.ib:focus-visible{background:#ffffff40;outline:none}
#chips{display:flex;gap:8px;flex-wrap:wrap}
.chip{flex:1;min-width:110px;text-align:center;border-radius:14px;padding:5px 8px;font-weight:600;font-size:16px;border:3px solid #ffffff3a;color:#ffffffb0}
.chip b{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:#ffffff26;margin-right:6px}
.chip.active,.chip.done{color:var(--ink);border-color:#fff}
.chip.active.p,.chip.done.p{background:var(--pt)}.chip.active.e,.chip.done.e{background:var(--et)}.chip.active.x,.chip.done.x{background:var(--xt)}.chip.active.l,.chip.done.l{background:var(--lt)}
.chip.active{animation:wob 1.2s ease-in-out infinite}
.chip.done:after{content:" ✓"}
#sheet{background:var(--paper);color:var(--ink);border-radius:8px;padding:20px 24px 22px 56px;font-family:"Patrick Hand","Comic Sans MS",cursive;font-size:clamp(21px,3.8vw,28px);line-height:2.05;
box-shadow:0 8px 0 #0005;min-height:150px;background-image:linear-gradient(90deg,transparent 40px,#f2a5a5 40px 42px,transparent 42px),repeating-linear-gradient(transparent 0 calc(2.05em - 1px),#cfe3f0 calc(2.05em - 1px) 2.05em);background-position:0 0,0 20px}
#sheet .hdr{display:block;font-family:"Fredoka",sans-serif;font-weight:700;font-size:18px;line-height:1.2;margin-bottom:6px;color:#4a5a66}
.s{border-radius:6px;padding:2px 4px;-webkit-box-decoration-break:clone;box-decoration-break:clone;background-repeat:no-repeat;background-position:0 88%;background-size:100% 62%}
.s.new{animation:sweep .9s ease-out both}
.s.p{background-image:linear-gradient(var(--pt),var(--pt))}.s.e{background-image:linear-gradient(var(--et),var(--et))}.s.x{background-image:linear-gradient(var(--xt),var(--xt))}.s.l{background-image:linear-gradient(var(--lt),var(--lt))}
.lab{font:700 13px/1 "Fredoka",sans-serif;font-style:normal;color:#fff;border-radius:999px;padding:2px 8px;margin-right:6px;vertical-align:middle}
.p .lab{background:var(--p)}.e .lab{background:var(--e)}.x .lab{background:var(--x)}.l .lab{background:var(--l)}
.ph{display:inline-block;border:3px dashed;border-radius:12px;padding:0 14px;font-family:"Fredoka",sans-serif;font-weight:600;font-size:17px;line-height:1.8;animation:pulse 1.2s ease-in-out infinite alternate}
.ph.p{color:var(--p)}.ph.e{color:var(--e)}.ph.x{color:var(--x)}.ph.l{color:var(--l)}
#coach{display:flex;align-items:center;gap:12px;background:#ffffff20;border-radius:18px;padding:10px 14px;min-height:64px}
#reader{font-size:40px;line-height:1;flex:none}
#msg{font-size:clamp(17px,2.8vw,21px);line-height:1.4}
#msg b{color:var(--gold)}
#opts{display:flex;flex-direction:column;gap:12px}
.opt{display:block;width:100%;text-align:left;border:4px solid #fff;border-radius:18px;background:var(--paper);color:var(--ink);cursor:pointer;
font-family:"Patrick Hand","Comic Sans MS",cursive;font-size:clamp(20px,3.5vw,26px);line-height:1.4;padding:12px 18px;box-shadow:0 5px 0 #0005;animation:rise .45s both}
.opt:nth-child(2){animation-delay:.08s}.opt:nth-child(3){animation-delay:.16s}
.opt:hover,.opt:focus-visible{outline:none;border-color:var(--gold);transform:translateY(-2px)}
.opt small{display:block;margin-top:6px;font:600 16px/1.35 "Fredoka",sans-serif;color:#b3261e}
.opt.bad{animation:shake .45s both;background:#e9e9ee;color:#6b6b78;border-color:#c5c5d0;box-shadow:none;pointer-events:none}
.opt.right.p{background:var(--pt);border-color:var(--p)}.opt.right.e{background:var(--et);border-color:var(--e)}.opt.right.x{background:var(--xt);border-color:var(--x)}.opt.right.l{background:var(--lt);border-color:var(--l)}
.opt.right{pointer-events:none}
.opt.gone{animation:fade .45s both;pointer-events:none}
.card{background:#ffffff20;border-radius:18px;padding:14px 18px;text-align:center}
.card p{margin:4px 0 12px;font-size:19px;line-height:1.4}
.btn{border:0;border-radius:999px;font:700 19px/1 "Fredoka",sans-serif;padding:12px 26px;cursor:pointer;margin:4px;background:var(--gold);color:var(--ink);box-shadow:0 4px 0 #b8941f}
.btn.pink{background:var(--pink);color:#fff;box-shadow:0 5px 0 #b03a63}
.btn:hover,.btn:focus-visible{filter:brightness(1.08);outline:none}
#overlay{position:fixed;inset:0;z-index:30;display:flex;align-items:center;justify-content:center;background:#0b3a47f2;padding:14px;overflow:auto}
#overlay[hidden]{display:none}
.panel{background:var(--paper);color:var(--ink);border-radius:24px;padding:22px 26px;max-width:620px;width:100%;text-align:center;margin:auto}
.panel h1{margin:0 0 6px;font-size:clamp(28px,6vw,42px);line-height:1.1}
.panel p{margin:6px 0 12px;font-size:19px;line-height:1.4}
.guide{list-style:none;margin:10px 0 16px;padding:0;text-align:left}
.guide li{margin:8px 0;padding:8px 12px;border-radius:12px;border-left:8px solid;font-size:18px;line-height:1.35}
.guide li.p{background:var(--pt);border-color:var(--p)}.guide li.e{background:var(--et);border-color:var(--e)}.guide li.x{background:var(--xt);border-color:var(--x)}.guide li.l{background:var(--lt);border-color:var(--l)}
.stars{font-size:40px;letter-spacing:4px}
.done-list{text-align:left;margin:8px 0 14px;padding:0;list-style:none;font-size:18px}
.done-list li{margin:8px 0;padding:8px 12px;background:#eef6f7;border-radius:12px}
@keyframes wob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
@keyframes sweep{from{background-size:0% 62%;opacity:.6}to{background-size:100% 62%;opacity:1}}
@keyframes pulse{from{opacity:.55}to{opacity:1}}
@keyframes rise{from{transform:translateY(24px);opacity:0}to{transform:none;opacity:1}}
@keyframes shake{0%,100%{transform:translateX(0)}20%,60%{transform:translateX(-9px)}40%,80%{transform:translateX(9px)}}
@keyframes fade{to{opacity:0;transform:scale(.96)}}
@media (prefers-reduced-motion:reduce){.chip.active,.ph,.opt,.s.new{animation:none}}
</style>
</head>
<body>
<div id="game">
  <div class="hud">
    <div id="topic">PEEL Paragraph Builder</div>
    <div><span id="score">0</span> power<span id="combo"></span> <button class="ib" id="hear" title="Hear the paragraph">🔊</button> <button class="ib" id="mute" title="Sound on or off">🔔</button></div>
  </div>
  <div id="chips"></div>
  <div id="sheet"></div>
  <div id="coach"><div id="reader">😴</div><div id="msg"></div></div>
  <div id="opts"></div>
  <div id="overlay"><div class="panel" id="panel"></div></div>
</div>
<script>/*__PEEL_DATA__*/</script>
<script>
// Talks to Streamlit when the game runs as a custom component (so the app can award XP).
function sendToStreamlit(type,extra){try{window.parent.postMessage(Object.assign({isStreamlitMessage:true,type:'streamlit:'+type},extra),'*')}catch(e){}}
let booted=false;
function boot(){
const $=id=>document.getElementById(id);
const DATA=window.PEEL_DATA||{questions:[],seen:[]};
const R=DATA.rounds||4,SEEN_KEY='peel_builder_seen';
const PARTS=[
 {k:'point',n:'Point',c:'p',L:'P',role:'tells the reader the main idea',weak:'It is too vague. A Point must say the main idea clearly.'},
 {k:'evidence',n:'Evidence',c:'e',L:'E',role:'gives a real fact or example',weak:'That is only an opinion. Evidence needs a real fact or example.'},
 {k:'explanation',n:'Explanation',c:'x',L:'E',role:'explains how the evidence proves the point',weak:'It only repeats the evidence. An Explanation says why the evidence proves the point.'},
 {k:'link',n:'Link',c:'l',L:'L',role:'wraps up and goes back to the main idea',weak:'It starts a new idea. A Link wraps up the paragraph and goes back to the Point.'}];
const ITEMS=(DATA.questions||[]).map(q=>({id:q.item_code||q.point_text,title:q.topic_title||'PEEL paragraph',tip:q.otis_tip||'',
  good:PARTS.map(p=>q[p.k+'_text']),weak:PARTS.map(p=>q[p.k+'_weak']||'')}));
let queue=[],idx=0,score=0,combo=0,cur=null,lock=true,muted=false,actx=null,results=[],totalMiss=0;
const shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}return a};
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
function beep(notes,type='sine',vol=.13){if(muted)return;try{actx=actx||new (window.AudioContext||window.webkitAudioContext)();let t=actx.currentTime;
  notes.forEach(([f,d])=>{const o=actx.createOscillator(),g=actx.createGain();o.type=type;o.frequency.value=f;g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(.001,t+d);o.connect(g);g.connect(actx.destination);o.start(t);o.stop(t+d);t+=d*.85})}catch(e){}}

function loadSeen(){const s=new Set(DATA.seen||[]);try{JSON.parse(localStorage.getItem(SEEN_KEY)||'[]').forEach(x=>s.add(x))}catch(e){}return s}
function markSeen(id){try{const s=loadSeen();s.add(id);localStorage.setItem(SEEN_KEY,JSON.stringify([...s]))}catch(e){}(DATA.seen=DATA.seen||[]).push(id)}
function choose(n){
  const seen=loadSeen(),fresh=shuffle(ITEMS.filter(s=>!seen.has(s.id)));
  if(fresh.length>=n)return fresh.slice(0,n);
  const all=new Set(ITEMS.map(s=>s.id));DATA.seen=(DATA.seen||[]).filter(i=>!all.has(i));
  try{localStorage.setItem(SEEN_KEY,JSON.stringify([...seen].filter(i=>!all.has(i))))}catch(e){}
  return fresh.concat(shuffle(ITEMS.filter(s=>!fresh.includes(s))).slice(0,n-fresh.length));
}

function hud(){$('score').textContent=score;$('combo').textContent=combo>=2?`Combo x${Math.min(combo,3)}`:''}
function reader(e){$('reader').textContent=e}
function renderChips(){$('chips').innerHTML=PARTS.map((p,i)=>`<div class="chip ${p.c} ${i<cur.placed.length?'done':i===cur.placed.length?'active':''}"><b>${p.L}</b>${p.n}</div>`).join('')}
function renderSheet(pop){
  const n=cur.placed.length;
  $('sheet').innerHTML=`<span class="hdr">${esc(cur.it.title)}</span>`+PARTS.map((p,i)=>
    i<n?`<span class="s ${p.c}${pop===i?' new':''}"><i class="lab">${p.n}</i>${esc(cur.placed[i])}</span> `:
    i===n?`<span class="ph ${p.c}">✏️ ${p.n} goes here</span>`:'').join('');
}

/* three choices per stage: the right sentence, a sentence with a different job, and a weak sentence */
function makeOptions(){
  const st=cur.placed.length,it=cur.it,right={t:it.good[st],kind:'right'};
  const later=[];for(let i=st+1;i<4;i++)later.push(i);
  const others=ITEMS.filter(x=>x!==it).map(x=>x.good[st]).filter(Boolean);
  const pool=[];
  if(later.length){const j=later[Math.random()*later.length|0];pool.push({t:it.good[j],kind:'job',part:j})}
  if(it.weak[st])pool.push({t:it.weak[st],kind:'weak'});
  shuffle(others).forEach(t=>pool.push({t,kind:'off'}));
  const opts=[right];
  for(const o of pool){if(opts.length<3&&!opts.some(x=>x.t===o.t))opts.push(o)}
  return shuffle(opts);
}
function showStage(){
  const st=cur.placed.length,p=PARTS[st];
  renderChips();renderSheet();cur.miss=0;
  $('msg').innerHTML=`Step ${st+1} of 4: tap the sentence that is the <b>${p.n}</b>. The ${p.n} ${p.role}.`;
  $('opts').innerHTML='';
  makeOptions().forEach(o=>{
    const b=document.createElement('button');b.className='opt';b.textContent=o.t;b.onclick=()=>pick(b,o);$('opts').appendChild(b);
  });
  lock=false;
}
async function pick(btn,o){
  if(lock)return;
  const st=cur.placed.length,p=PARTS[st];
  if(o.kind!=='right'){
    cur.miss++;cur.mistakes++;totalMiss++;combo=0;hud();reader('🤔');beep([[260,.18],[200,.25]],'triangle',.12);
    const why=o.kind==='job'?`That is the ${PARTS[o.part].n} sentence: it ${PARTS[o.part].role}. We need the ${p.n} here.`:
              o.kind==='weak'?p.weak:'That sentence is about a different topic.';
    btn.classList.add('bad');btn.insertAdjacentHTML('beforeend',`<small>${esc(why)}</small>`);
    return;
  }
  lock=true;let pts;
  if(cur.miss===0){combo++;pts=10*Math.min(combo,3)}else pts=5;
  score+=pts;hud();reader('🙂');beep([[523+st*100,.1],[784+st*100,.16]],'square',.1);
  btn.classList.add('right',p.c);
  document.querySelectorAll('.opt').forEach(x=>{if(x!==btn)x.classList.add('gone')});
  await wait(650);
  cur.placed.push(o.t);renderSheet(st);renderChips();
  $('opts').innerHTML='';
  if(cur.placed.length===4)return finish(pts);
  $('msg').innerHTML=`<b>+${pts}</b> Great ${p.n}! Now the next sentence.`;
  await wait(1100);showStage();
}
async function finish(pts){
  reader('🤩');beep([[523,.1],[659,.1],[784,.1],[1047,.3]],'square',.1);
  let bonus='';if(cur.mistakes===0){score+=20;bonus=' Perfect paragraph, +20!'}hud();
  results.push({id:cur.it.id,title:cur.it.title,text:cur.placed.join(' '),mistakes:cur.mistakes});
  const last=idx>=queue.length-1;
  $('msg').innerHTML=`<b>Your PEEL paragraph is built!</b>${bonus}`;
  $('opts').innerHTML=`<div class="card"><p>✍️ <b>Writer’s tip:</b> ${esc(cur.it.tip)}</p><button class="btn" id="say">🔊 Hear my paragraph</button><button class="btn pink" id="nx">${last?'See my score':'Next paragraph'}</button></div>`;
  $('say').onclick=speak;$('nx').onclick=()=>{idx++;nextRound()};
  $('opts').scrollIntoView({behavior:'smooth',block:'nearest'});
}
function speak(){if(!cur||!('speechSynthesis' in window))return;const u=new SpeechSynthesisUtterance(cur.placed.join(' '));u.lang='en-GB';u.rate=.88;speechSynthesis.cancel();speechSynthesis.speak(u)}

function nextRound(){
  if(idx>=queue.length)return endGame();
  cur={it:queue[idx],placed:[],mistakes:0,miss:0};markSeen(cur.it.id);
  $('topic').textContent=`Paragraph ${idx+1} of ${queue.length}: ${cur.it.title}`;
  reader('😐');hud();showStage();window.scrollTo(0,0);
}
function panel(html){$('panel').innerHTML=html;$('overlay').hidden=false}
function menu(){
  if(!ITEMS.length){panel('<h1>PEEL Paragraph Builder</h1><p>No paragraphs found. Check that peel_paragraphs.csv has rows.</p>');return}
  panel(`<h1>PEEL Paragraph Builder</h1>
   <p>A strong paragraph has four jobs. Build it one sentence at a time and the Reader will tell you how you are doing.</p>
   <ul class="guide">
    <li class="p"><b>Point:</b> says the main idea.</li>
    <li class="e"><b>Evidence:</b> gives a real fact or example.</li>
    <li class="x"><b>Explanation:</b> says why the evidence proves the point.</li>
    <li class="l"><b>Link:</b> wraps up and goes back to the point.</li></ul>
   <button class="btn pink" id="go">Start building</button>`);
  $('go').onclick=start;
}
function start(){queue=choose(Math.min(R,ITEMS.length));idx=0;score=0;combo=0;results=[];totalMiss=0;$('overlay').hidden=true;beep([[523,.08]],'square',.1);nextRound()}
function endGame(){
  const stars=totalMiss===0?3:totalMiss<=queue.length*2?2:1;
  panel(`<h1>${score} power!</h1><div class="stars" aria-label="${stars} stars">${'⭐'.repeat(stars)}</div>
   <p>${stars===3?'A perfect PEEL builder!':stars===2?'Great paragraphs!':'Good work. Play again to build even stronger paragraphs.'}</p>
   <ul class="done-list">${results.map(r=>`<li><b>${esc(r.title)}</b><br>${esc(r.text)}</li>`).join('')}</ul>
   <button class="btn pink" id="again">Play again</button>`);
  $('again').onclick=start;
  try{window.parent.postMessage({type:'peel_result',score,paragraphs:results,mistakes:totalMiss},'*')}catch(e){}
  sendToStreamlit('setComponentValue',{dataType:'json',value:{score,mistakes:totalMiss,total:queue.length,
    ids:results.map(r=>r.id),perfectIds:results.filter(r=>r.mistakes===0).map(r=>r.id),nonce:Date.now()+':'+Math.random()}});
}
$('hear').onclick=speak;
$('mute').onclick=()=>{muted=!muted;$('mute').textContent=muted?'🔕':'🔔'};
hud();menu();
}
if(window.PEEL_DATA||window.parent===window){booted=true;boot()}   // injected data, or opened on its own
else{                                                              // Streamlit component: wait for the data
  window.addEventListener('message',e=>{
    const m=e.data;
    if(!booted&&m&&m.type==='streamlit:render'&&m.args&&m.args.data){
      booted=true;window.PEEL_DATA=m.args.data;
      sendToStreamlit('setFrameHeight',{height:m.args.height||820});
      boot();
    }
  });
  sendToStreamlit('componentReady',{apiVersion:1});
}
</script>
</body>
</html>
'''

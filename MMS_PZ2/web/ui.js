'use strict';
const $=s=>document.getElementById(s);
const click=(id,fn)=>$(id).onclick=fn;
const sample=name=>'/samples/'+name+'.wav';
const sources=['melody','voice','noise'];
const ctx=new AudioContext({sampleRate:48000}), gain=ctx.createGain(), pan=ctx.createStereoPanner();
gain.connect(pan).connect(ctx.destination);
const audio=new Audio();
ctx.createMediaElementSource(audio).connect(gain);
let url, wave, timer, ticket=0;
const seconds=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
function setPan(value) {
  $('pan').value=value;
  pan.pan.setValueAtTime(value/100,ctx.currentTime);
  $('panVal').value=value===0?'Центр':Math.abs(value)+' % '+(value<0?'ліворуч':'праворуч');
}
function stopSweep(){
  clearInterval(timer);
  pan.pan.cancelScheduledValues(ctx.currentTime);
  setPan(+$('pan').value);
}
$('pan').oninput=stopSweep;
$('vol').oninput=()=>{
  gain.gain.value=+$('vol').value/100;
  $('volVal').value=$('vol').value+' %';
};
$('vol').oninput();setPan(0);
async function start(){
  await ctx.resume();
  if(!audio.src)return false;
  try{await audio.play();return true;}
  catch{$('studioNote').textContent='Формат не підтримується. Спробуйте конвертувати запис у WAV.';return false;}
}
click('sweep',async()=>{
  stopSweep();
  if(audio.duration-audio.currentTime<4) audio.currentTime=0;
  if(!await start()) return;
  const t=ctx.currentTime;
  setPan(-100);
  pan.pan.linearRampToValueAtTime(1,t+4);
  timer=setInterval(()=>{
    const v=Math.min(100,Math.round(50*(ctx.currentTime-t)-100));
    $('pan').value=v;
    $('panVal').value=v===0?'Центр':Math.abs(v)+' % '+(v<0?'ліворуч':'праворуч');
    if(v===100)clearInterval(timer);
  },32);
});
[...$('presets').children].forEach((btn,i)=>btn.onclick=()=>{stopSweep();setPan(i*100-100);});
click('play',()=>audio.paused?start():audio.pause());
audio.onplay=()=>$('play').textContent='Ⅱ Пауза';
audio.onpause=()=>{$('play').textContent='▶ Відтворити';stopSweep();};
audio.ontimeupdate=()=>{
  $('clock').textContent=seconds(audio.currentTime);
  $('seek').value=audio.currentTime/(audio.duration||1);
  plot();
};
$('seek').oninput=()=>{if(audio.duration)audio.currentTime=audio.duration*+$('seek').value;};
function plot(){
  const c=$('wave'),g=c.getContext('2d'),w=c.width,h=c.height;
  g.clearRect(0,0,w,h);
  if(!wave)return;
  for(let i=0;i<w/5;i++){
    g.fillStyle=i*5/w<+$('seek').value?'#ffba76':'#77ddc9';
    const y=Math.max(2,wave[i]*.46*h);
    g.fillRect(i*5,h/2-y,3,2*y);
  }
}
async function studio(file,idx=-1){
  const id=++ticket;
  audio.pause();stopSweep();if(url)URL.revokeObjectURL(url);
  wave=null;plot();
  $('info').textContent='Читання…';
  $('track').textContent=file.name;
  $('studioNote').textContent='Зміни діють лише під час прослуховування. Для перевірки панорами скористайтеся стереонавушниками.';
  [...$('tracks').children].forEach((btn,i)=>btn.classList.toggle('active',i===idx));
  try{
    if(file.size>25*1024**2)throw Error();
    const buf=await ctx.decodeAudioData(await file.arrayBuffer());
    if(id!==ticket)return;
    audio.src=url=URL.createObjectURL(file);
    $('end').textContent=seconds(Math.round(buf.duration));
    $('info').textContent=buf.numberOfChannels+' кан.  ·  '+buf.sampleRate+' Гц (відтворення)  ·  '+file.size+' Б';
    const data=buf.getChannelData(0);
    wave=new Float32Array(380);
    for(let i=0;i<data.length;i++){
      const k=Math.floor(i*380/data.length);
      wave[k]=Math.max(wave[k],Math.abs(data[i]));
    }
    const peak=Math.max(.001,...wave);
    wave=wave.map(v=>v/peak); plot();
  }catch{
    audio.removeAttribute('src'); audio.load();$('info').textContent='Запис недоступний';
    $('studioNote').textContent='Виберіть підтримуваний браузером аудіофайл до 25 МіБ, наприклад WAV.';
  }
}
async function fileOf(name){
  const b=await (await fetch(sample(name))).blob();
  return new File([b],name+'.wav',{type:'audio/wav'});
}
[...$('tracks').children].forEach((btn,i)=>btn.onclick=async()=>studio(await fileOf(sources[i]),i));
$('load').onchange=e=>{if(e.target.files[0])studio(e.target.files[0]);};
$('tracks').firstChild.click();

async function api(file,fmt,rate=128){
  if(!file||!file.size||file.size>25*1024**2)throw Error('Потрібен файл до 25 МіБ');
  const result=await fetch('/api?fmt='+fmt+'&rate='+rate,{method:'POST',body:file});
  if(!result.ok){
    if(result.status===422)throw Error(await result.text());
    if(result.status===403)throw Error('Відкрийте локальну адресу з вікна start.bat.');
    throw Error('Помилка сервера HTTP '+result.status);
  }
  return fmt==='txt'?result.text():result.blob();
}
function link(blob,name){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download=name;a.textContent='Зберегти ↓';
  return a;
}
let queue=[];
function list(files){
  queue=files.slice(0,12);
  $('rows').querySelectorAll('a').forEach(a=>URL.revokeObjectURL(a.href));
  $('rows').replaceChildren();
  for(const f of queue){
    const tr=$('rows').insertRow();
    for(const s of [f.name,f.size,'—','—','У черзі','—'])tr.insertCell().textContent=s;
  }
  $('progress').value='У черзі · '+queue.length;
  $('batchNote').textContent=files.length>12?'Додано лише перші 12 файлів.':'Додайте записи та виберіть формат.';
}
$('batch').onchange=e=>{list(queue.concat([...e.target.files]));e.target.value='';};
click('demo',async()=>list(await Promise.all(sources.map(fileOf))));
click('clear',()=>list([]));
function sync(){ $('rate').disabled=['flac','wav'].includes($('fmt').value); }
sync();
$('fmt').onchange=()=>{sync();list(queue);};
$('rate').onchange=()=>list(queue);
click('go',async()=>{
  if(!queue.length){$('batchNote').textContent='Спочатку додайте файли.';return;}
  list(queue);
  const fmt=$('fmt').value,rate=+$('rate').value;
  const locks=['go','batch','fmt','rate','demo','clear'];
  locks.forEach(id=>$(id).disabled=true);
  let next=0,ok=0;
  async function worker(){
    while(next<queue.length){
      const i=next++, f=queue[i], c=$('rows').rows[i].cells;
      c[4].textContent='Кодування…';
      try{
        const blob=await api(f,fmt,rate);
        c[2].textContent=blob.size;c[3].textContent=(f.size/blob.size).toFixed(2);
        c[4].textContent='Готово';
        c[5].replaceChildren(link(blob,f.name.replace(/\.[^.]+$/,'')+'.'+fmt));ok++;
      }catch(e){c[4].textContent=e.message;}
    }
  }
  try{
    await Promise.all([worker(),worker()]);
    $('progress').value='Готово · '+ok+' із '+queue.length;
    $('batchNote').textContent='Коефіцієнт понад 1 означає зменшення розміру. Збережіть файли перед зміною параметрів.';
  }finally{locks.forEach(id=>$(id).disabled=false);sync();}
});

let voiceFile,voiceURL,latest,recognizer;
async function setVoice(file){
  if(voiceURL)URL.revokeObjectURL(voiceURL);
  voiceFile=file;$('voice').src=voiceURL=URL.createObjectURL(file);
  $('transcript').value='';$('asrNote').textContent=file.name+' · PocketSphinx · 16 кГц · моно';
}
$('command').onchange=async()=>setVoice(await fileOf($('command').value));
$('command').onchange();
$('recording').onchange=e=>{if(e.target.files[0]){$('command').selectedIndex=-1;setVoice(e.target.files[0]);}};
click('recognize',async()=>{
  const f=voiceFile;
  $('recognize').disabled=true;$('transcript').value='';$('asrNote').textContent='Розпізнавання…';
  try{
    const text=await api(f,'txt');
    if(f!==voiceFile)return;
    $('transcript').value=text;$('asrNote').textContent=text?f.name+' · Готово':'Мовлення не розпізнано';
  }catch(e){if(f===voiceFile)$('asrNote').textContent=e.message;}
  finally{$('recognize').disabled=false;}
});
click('txt',()=>{
  if(!$('transcript').value)return;
  const a=link(new Blob([$('transcript').value],{type:'text/plain'}),'transcript.txt');
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
});
function bubble(text,me=false){
  const div=document.createElement('div');div.textContent=text;
  if(me)div.className='me';else latest=text;
  $('log').append(div);$('log').scrollTop=$('log').scrollHeight;
}
function say(){
  if(!window.speechSynthesis){$('speechNote').textContent='Синтез мовлення недоступний.';return;}
  speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(latest);u.lang='uk-UA';
  const voice=speechSynthesis.getVoices().find(v=>v.lang.startsWith('uk'));
  if(voice)u.voice=voice;
  u.onerror=e=>{if(!['interrupted','canceled'].includes(e.error))$('speechNote').textContent='Перевірте наявність голосу uk-UA.';};
  speechSynthesis.speak(u);
}
function ask(q,speak=false){
  if(!q.trim())return;
  bubble(q,true);bubble(reply(q));if(speak)say();
}
for(const [label] of menu){
  const btn=document.createElement('button');btn.textContent=label;
  btn.onclick=()=>ask(label[0],true);$('topics').append(btn);
}
click('reset',()=>{
  window.speechSynthesis?.cancel();$('log').replaceChildren();
  bubble('Вітаю! Оберіть тему, введіть номер або поставте запитання про бібліотеку.');
});
$('reset').click();
click('ask',()=>ask($('transcript').value));
$('chat').onsubmit=e=>{e.preventDefault();ask($('query').value);$('query').value='';};
click('say',say);
click('mic',()=>{
  const ASR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!ASR){$('speechNote').textContent='Браузер не підтримує голосове введення. Введіть запит текстом.';return;}
  window.speechSynthesis?.cancel();$('voice').pause();
  recognizer=new ASR();recognizer.lang='uk-UA';
  recognizer.onresult=e=>ask(e.results[0][0].transcript,true);
  recognizer.onerror=()=>{$('speechNote').textContent='Перевірте доступ до мікрофона й мережу. Аудіо може передаватися сервісу браузера.';};
  recognizer.onend=()=>{$('mic').disabled=false;$('mic').textContent='Мікрофон · UA';};
  $('mic').disabled=true;$('mic').textContent='Слухаю…';
  try{recognizer.start();}catch{recognizer.onend();}
});
const tabs=[...document.querySelectorAll('nav button')];
tabs.forEach((b,i)=>b.onclick=()=>{
  audio.pause();$('voice').pause();window.speechSynthesis?.cancel();recognizer?.abort();
  tabs.forEach((btn,j)=>btn.classList.toggle('active',i===j));
  document.querySelectorAll('section').forEach((el,j)=>el.hidden=i!==j);
});

# RAG UI — HTML and JS for RAG + Evaluation tabs
# Extracted from chat_server.py to fix Firefox compatibility

RAG_JS = """
// ─── RAG helpers ───
function showRagResult(html){$('rag-result').innerHTML=html}
function hideRagCompare(){$('rag-compare').innerHTML=''}
function ragExtraHtml(d,mode){
  var h='';
  if(d.rewritten){h+='<div style="margin-top:6px;font-size:12px;color:#888;word-break:break-all"><b>⤵ rewritten:</b> '+esc(d.rewritten)+'</div>'}
  if(d.sources&&d.sources.length){h+='<div style="margin-top:4px;font-size:12px;color:#666;word-break:break-all"><b>📄 Источники:</b><br>'+d.sources.map(function(s){return '<span>'+esc(s)+'</span>'}).join('<br>')+'</div>'}
  return h;
}
async function askRag(){
  var q=$('rag-input').value.trim();
  if(!q){showRagResult('<div class="status err">Введи вопрос</div>');return}
  var m=$('rag-mode').value;
  showRagResult('<div class="loading">Думаю...</div>');hideRagCompare();
  try{
    var r=await fetch('/rag/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q,mode:m})});
    var d=await r.json();
    var h='<div style="background:#f0f0f0;padding:12px;border-radius:8px;margin-top:8px;line-height:1.5">'+escapeHtml(d.response||'Error')+'</div>';
    h+=ragExtraHtml(d,m);
    showRagResult(h);
  }catch(e){showRagResult('<div class="status err">'+e.message+'</div>')}
}
async function compareRag(){
  var q=$('rag-input').value.trim();
  if(!q){showRagResult('<div class="status err">Введи вопрос</div>');return}
  showRagResult('<div class="loading">Сравниваю 4 режима...</div>');hideRagCompare();
  try{
    var modes=['no_rag','with_rag','with_rag_rewrite','with_rag_full'];
    var labels=['📛 Без RAG','📚 RAG','🔄 RAG+Rewrite','🎯 RAG+Full'];
    var colors=['#fff3cd','#d4edda','#cce5ff','#f8d7da'];
    var results={};
    for(var i=0;i<modes.length;i++){
      var r=await fetch('/rag/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q,mode:modes[i]})});
      results[modes[i]]=await r.json();
    }
    var h='<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin-top:8px">';
    for(var i=0;i<modes.length;i++){
      var d=results[modes[i]];
      h+='<div style="background:'+colors[i]+';padding:12px;border-radius:8px;line-height:1.5;overflow-wrap:break-word">';
      h+='<b>'+labels[i]+':</b><br>'+escapeHtml(d.response||'Error');
      h+=ragExtraHtml(d,modes[i]);
      h+='</div>';
    }
    h+='</div>';
    showRagResult('');$('rag-compare').innerHTML=h;
  }catch(e){showRagResult('<div class="status err">'+e.message+'</div>')}
}
function gradeAnswer(answer,expected){
  var a=answer.toLowerCase().trim();
  var e=expected.toLowerCase().trim();
  if(e.length>0&&a.indexOf(e)!==-1){return'✅ exact'}
  var words=e.split(' ');var matching=0;
  for(var w=0;w<words.length;w++){if(words[w].length>2&&a.indexOf(words[w])!==-1){matching++}}
  if(matching>=words.length*0.5){return'🟡 partial'}
  return'❌ miss'
}
async function runSingle(idx,mode){
  try{
    var r=await fetch('/rag/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:window._evalQs[idx].question,mode:mode})});
    var d=await r.json();
    var g=gradeAnswer(d.response||'',window._evalQs[idx].expected);
    $('eq-'+idx).innerHTML+='<br><span style="background:#e8f5e9;padding:2px 6px;border-radius:4px;font-size:12px">🔄 '+g+' '+esc(d.response||'')+'</span>';
    if(d.rewritten){$('eq-'+idx).innerHTML+='<br><span style="font-size:11px;color:#888">⤵ rewritten: '+esc(d.rewritten)+'</span>'}
    if(d.sources&&d.sources.length){$('eq-'+idx).innerHTML+='<br><span style="font-size:11px;color:#666">📄 '+d.sources.map(function(s){return esc(s)}).join(' | ')+'</span>'}
  }catch(e){alert('Ошибка: '+e.message)}
}
async function runEval(){
  var btn=$('eval-btn'),st=$('eval-status'),rl=$('eval-results');
  btn.disabled=true;btn.textContent='⏳ Выполняется...';
  st.innerHTML='<div class="loading">Загружаю вопросы...</div>';rl.innerHTML='';
  var startAll=Date.now();
  try{
    var r=await fetch('/rag/questions');var d=await r.json();var qs=d.questions||[];window._evalQs=qs;
    var h='<div id="eval-progress" style="margin-bottom:12px;font-size:14px"></div><div id="eval-log"></div><div id="eval-summary" style="margin-top:16px"></div>';
    rl.innerHTML=h;var log=$('eval-log'),pr=$('eval-progress');
    var stats={no_rag:{ok:0,part:0,miss:0},with_rag:{ok:0,part:0,miss:0},rewrite:{ok:0,part:0,miss:0},full:{ok:0,part:0,miss:0}};
    for(var i=0;i<qs.length;i++){
      var q=qs[i];var tStart=Date.now();
      var block=document.createElement('div');block.id='eb-'+i;
      block.style.cssText='margin-bottom:16px;padding:12px;border-radius:8px;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.08)';
      block.innerHTML='<b>Вопрос '+(i+1)+':</b> '+esc(q.question)+'<br><span style="color:#666;font-size:13px">Ожидание: '+esc(q.expected)+'</span><div id="eq-'+i+'" style="margin-top:8px"></div>';
      log.appendChild(block);var st2=$('eq-'+i);
      var pct=(i/qs.length*100);
      pr.innerHTML='<div style="display:flex;align-items:center;gap:8px"><div style="flex:1;height:8px;background:#e0e0e0;border-radius:4px"><div style="height:8px;background:#007aff;border-radius:4px;width:'+pct+'%"></div></div><span>'+(i+1)+'/'+qs.length+' ⏳ '+Math.floor((Date.now()-startAll)/1000)+'с</span></div>';
      st2.innerHTML='<span style="color:#999">⏳ Опрашиваю 4 режима... <span id="t-all-'+i+'">0с</span></span>';
      var tAllInt=setInterval(function(){var e=$('t-all-'+i);if(e)e.textContent=Math.floor((Date.now()-tStart)/1000)+'с'},1000);
      var modes=['no_rag','with_rag','with_rag_rewrite','with_rag_full'];
      var labels=['📛 Без RAG','📚 RAG','🔄 RAG+Rewrite','🎯 RAG+Full'];
      var colors=['#fff3cd','#d4edda','#cce5ff','#f8d7da'];
      var results={};
      var ok=true;
      for(var mi=0;mi<modes.length;mi++){
        try{
          var ac=new AbortController();setTimeout(function(){ac.abort()},120000);
          var rr=await fetch('/rag/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q.question,mode:modes[mi]}),signal:ac.signal});
          results[modes[mi]]=await rr.json();
        }catch(e){
          st2.innerHTML='<span style="color:#d32f20">🔴 Ошибка '+labels[mi]+': '+e.message+'</span>';
          ok=false;break;
        }
      }
      clearInterval(tAllInt);
      if(!ok) continue;
      var s='<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:8px">';
      for(var mi=0;mi<modes.length;mi++){
        var d=results[modes[mi]];var resp=d.response||'';
        var g=gradeAnswer(resp,q.expected);
        var sk=stats[modes[mi]==='with_rag_rewrite'?'rewrite':modes[mi]==='with_rag_full'?'full':modes[mi]];
        if(g==='✅ exact')sk.ok++;else if(g==='🟡 partial')sk.part++;else sk.miss++;
        s+='<div style="background:'+colors[mi]+';padding:8px;border-radius:6px;font-size:13px;overflow-wrap:break-word">';
        s+='<b>'+labels[mi]+'</b> '+g+'<br>'+esc(resp);
        if(d.rewritten){s+='<br><span style="font-size:11px;color:#888">⤵ '+esc(d.rewritten)+'</span>'}
        if(d.sources&&d.sources.length){s+='<br><span style="font-size:11px;color:#666">📄 '+d.sources.map(function(s){return esc(s)}).join(' | ')+'</span>'}
        s+='</div>';
      }
      s+='</div>';
      st2.innerHTML=s;
    }
    var totalSec=Math.floor((Date.now()-startAll)/1000);
    var sum='<div style="padding:12px;background:#f0f0f0;border-radius:8px;font-weight:600;font-size:14px">';
    sum+='📛 Без RAG: ✅='+stats.no_rag.ok+' 🟡='+stats.no_rag.part+' ❌='+stats.no_rag.miss+' &nbsp;|&nbsp; ';
    sum+='📚 RAG: ✅='+stats.with_rag.ok+' 🟡='+stats.with_rag.part+' ❌='+stats.with_rag.miss+'<br>';
    sum+='🔄 RAG+Rewrite: ✅='+stats.rewrite.ok+' 🟡='+stats.rewrite.part+' ❌='+stats.rewrite.miss+' &nbsp;|&nbsp; ';
    sum+='🎯 RAG+Full: ✅='+stats.full.ok+' 🟡='+stats.full.part+' ❌='+stats.full.miss+'<br>';
    sum+='⏱ '+(totalSec>60?Math.floor(totalSec/60)+'м '+totalSec%60+'с':totalSec+'с')+'</div>';
    $('eval-summary').innerHTML=sum;
    pr.innerHTML='<div style="display:flex;align-items:center;gap:8px"><div style="flex:1;height:8px;background:#e0e0e0;border-radius:4px"><div style="height:8px;background:#34a853;border-radius:4px;width:100%"></div></div><span>✅ 10/10 ⏱ '+totalSec+'с</span></div>';
    st.innerHTML='<div class="status ok">✅ Проверка завершена ('+totalSec+'с)</div>';
  }catch(e){st.innerHTML='<div class="status err">🔴 Ошибка: '+e.message+'</div>'}
  finally{btn.disabled=false;btn.textContent='🚀 Запустить проверку по 10 вопросам'}
}
"""

RAG_PANELS = """
<div id="panel-rag" class="panel">
  <div class="card">
    <h2>\U0001f4da RAG — проверка качества</h2>
    <label>Режим:</label>
    <select id="rag-mode" style="margin-bottom:12px">
      <option value="no_rag">Без RAG (прямой LLM)</option>
      <option value="with_rag">С RAG (поиск по документам)</option>
    </select>
    <label>Вопрос:</label>
    <input type="text" id="rag-input" placeholder="Напиши вопрос по загруженным документам..." onkeydown="if(event.key=='Enter')askRag()">
    <div class="inline" style="display:flex;gap:8px">
      <button onclick="askRag()">Спросить</button>
      <button class="secondary" onclick="compareRag()" style="background:#6c757d">Сравнить оба режима</button>
    </div>
    <div id="rag-result" class="status" style="margin-top:12px"></div>
    <div id="rag-compare" style="margin-top:12px"></div>
  </div>
</div>
<div id="panel-eval" class="panel">
  <div class="card" style="max-width:100%">
    <h2>\U0001f4ca Оценка RAG — 10 контрольных вопросов</h2>
    <p style="margin-bottom:12px;color:#666">Прогоняет 10 вопросов по "Проект Этногенез" в обоих режимах и показывает таблицу сравнения.</p>
    <button onclick="runEval()" id="eval-btn">\U0001f680 Запустить проверку по 10 вопросам</button>
    <div id="eval-status" style="margin-top:12px"></div>
    <div id="eval-results" style="margin-top:12px;overflow-x:auto"></div>
  </div>
</div>
"""
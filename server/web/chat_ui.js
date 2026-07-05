// Chat Server UI — читаемый код

function requestNotifPerm() {
  if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
  }
}

function playBeep() {
  try {
    var a = new Audio('data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQAAAAA=');
    a.volume = 0.5;
    a.play();
  } catch(e) {}
}

function showNotif(t, d) {
  playBeep();
  if ('Notification' in window && Notification.permission === 'granted') {
    try { new Notification('\ud83d\udd14 ' + t, { body: d || '' }) } catch(e) {}
  }
  var tt = document.createElement('div');
  tt.className = 'toast';
  tt.textContent = '\ud83d\udd14 ' + t;
  document.body.appendChild(tt);
  setTimeout(function() {
    tt.style.opacity = '0';
    setTimeout(function() { tt.remove() }, 400);
  }, 3000);
}

function onFirstClick() {
  document.removeEventListener('click', onFirstClick);
  if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
  }
}

document.addEventListener('click', onFirstClick);

try {
  var es = new EventSource('http://localhost:8082/events');
  es.onmessage = function(e) {
    try {
      var d = JSON.parse(e.data);
      if (d.type == 'reminder_fired' && d.data) {
        showNotif(d.data.title || 'Reminder!', d.data.description || '');
      }
    } catch(x) {}
  };
} catch(x) {}

function switchTab(t) {
  document.querySelectorAll('.panel').forEach(function(e) { e.classList.remove('active') });
  document.querySelectorAll('.tab').forEach(function(e) { e.classList.remove('active') });
  document.getElementById('panel-' + t).classList.add('active');
  event.target.classList.add('active');
}

var msgs = document.getElementById('chat-msgs');
msgs.scrollTop = msgs.scrollHeight;

function sendMessage() {
  var i = document.getElementById('chat-input');
  var t = i.value.trim();
  if (!t) return;
  addMsg('user', t);
  i.value = '';
  var x = new XMLHttpRequest();
  x.open('POST', '/chat', true);
  x.setRequestHeader('Content-Type', 'application/json');
  x.onload = function() {
    try {
      var d = JSON.parse(x.responseText);
      addMsg('bot', d.response || 'Error');
    } catch(e) {
      addMsg('bot', 'Error: ' + e.message);
    }
  };
  x.onerror = function() {
    addMsg('bot', 'Network error');
  };
  x.send(JSON.stringify({ message: t }));
}

function addMsg(r, txt) {
  var d = document.createElement('div');
  d.className = 'msg ' + (r == 'user' ? 'msg-user' : 'msg-bot');
  var c = document.createElement('div');
  c.textContent = txt;
  d.appendChild(c);
  document.getElementById('chat-msgs').appendChild(d);
  d.scrollIntoView({ behavior: 'smooth' });
}

function $(id) {
  return document.getElementById(id);
}

function showRagResult(html) {
  $('rag-result').innerHTML = html;
}

function hideRagCompare() {
  $('rag-compare').innerHTML = '';
}

async function askRag() {
  var q = $('rag-input').value.trim();
  if (!q) { showRagResult('<div class="status err">\u0412\u0432\u0435\u0434\u0438 \u0432\u043e\u043f\u0440\u043e\u0441</div>'); return; }
  var m = $('rag-mode').value;
  showRagResult('<div class="loading">\u0414\u0443\u043c\u0430\u044e...</div>');
  hideRagCompare();
  try {
    var r = await fetch('/rag/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: q, mode: m })
    });
    var d = await r.json();
    var h = '<div style="background:#f0f0f0;padding:12px;border-radius:8px;margin-top:8px;line-height:1.5">' + escapeHtml(d.response || 'Error') + '</div>';
    // rewritten для rewrite/full режимов
    if ((m == 'with_rag_rewrite' || m == 'with_rag_full') && d.rewritten) {
      h += '<div style="margin-top:6px;font-size:13px;color:#888">\u2935 rewritten: ' + esc(d.rewritten) + '</div>';
    }
    // источники для любого RAG-режима
    if (m != 'no_rag' && d.sources && d.sources.length) {
      h += '<div style="margin-top:8px;font-size:13px;color:#666"><b>\u0418\u0441\u0442\u043e\u0447\u043d\u0438\u043a\u0438:</b><br>' +
        d.sources.map(function(s) { return '<span>\ud83d\udcc4 ' + escapeHtml(s) + '</span>' }).join('<br>') + '</div>';
    }
    showRagResult(h);
  } catch(e) {
    showRagResult('<div class="status err">' + e.message + '</div>');
  }
}

async function compareRag() {
  var q = $('rag-input').value.trim();
  if (!q) { showRagResult('<div class="status err">\u0412\u0432\u0435\u0434\u0438 \u0432\u043e\u043f\u0440\u043e\u0441</div>'); return; }
  showRagResult('<div class="loading">\u0421\u0440\u0430\u0432\u043d\u0438\u0432\u0430\u044e 4 \u0440\u0435\u0436\u0438\u043c\u0430...</div>');
  hideRagCompare();
  var modes = [
    { id: 'no_rag', label: '\u0411\u0435\u0437 RAG', bg: '#fff3cd', icon: '\ud83d\udcdb' },
    { id: 'with_rag', label: 'RAG', bg: '#d4edda', icon: '\ud83d\udcda' },
    { id: 'with_rag_rewrite', label: 'RAG+Rewrite', bg: '#cce5ff', icon: '\ud83d\udd04' },
    { id: 'with_rag_full', label: 'RAG+Rewrite+Rerank', bg: '#e8d4fa', icon: '\ud83c\udfaf' },
  ];
  try {
    var results = [];
    for (var mi = 0; mi < modes.length; mi++) {
      var r = await fetch('/rag/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: q, mode: modes[mi].id }) });
      results.push(await r.json());
    }
    var h = '<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:8px">';
    for (var mi = 0; mi < modes.length; mi++) {
      var d = results[mi];
      var mode = modes[mi];
      h += '<div style="background:' + mode.bg + ';padding:12px;border-radius:8px;line-height:1.5">';
      h += '<b>' + mode.icon + ' ' + mode.label + ':</b><br>' + escapeHtml(d.response || 'Error');
      if (d.rewritten) h += '<br><span style="color:#888;font-size:12px">\u2935 rewritten: ' + esc(d.rewritten) + '</span>';
      if (d.sources && d.sources.length) h += '<br><span style="font-size:12px;color:#666">\ud83d\udcc4 ' + d.sources.map(function(s) { return esc(s.split('/').pop()) }).join(', ') + '</span>';
      h += '</div>';
    }
    h += '</div>';
    showRagResult('');
    $('rag-compare').innerHTML = h;
  } catch(e) {
    showRagResult('<div class="status err">' + e.message + '</div>');
  }
}

function escapeHtml(s) {
  return s.replace(/&/g, '&').replace(/</g, '<').replace(/>/g, '>').replace(/"/g, '"');
}

function esc(s) {
  return escapeHtml(String(s));
}

function mdToHtml(s) {
  return String(s)
    .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
    .replace(/\*(.+?)\*/g, '<i>$1</i>')
    .replace(/\n/g, '<br>');
}

function stripMarkdown(s) {
  return String(s).replace(/\*\*(.+?)\*\*/g, '$1').replace(/\*(.+?)\*/g, '$1');
}

async function runSingle(idx, mode) {
  try {
    var r = await fetch('/rag/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: window._evalQs[idx].question, mode: mode }) });
    var d = await r.json();
    var g = await gradeAnswer(d.response || '', window._evalQs[idx].expected);
    $('eq-' + idx).innerHTML += '<br><span style="background:#e8f5e9;padding:2px 6px;border-radius:4px;font-size:12px">\ud83d\udd04 ' + g + ' ' + mdToHtml(esc(d.response || '')) + '</span>';
  } catch(e) {
    alert('\u041e\u0448\u0438\u0431\u043a\u0430: ' + e.message);
  }
}

// Определение активных режимов
function _getActiveEvalModes() {
  var rs = window._ragSettings || {};
  var modes = [
    { id: 'no_rag', icon: '\ud83d\udcdb', label: 'Без RAG' }
  ];
  // with_rag всегда
  modes.push({ id: 'with_rag', icon: '\ud83d\udcda', label: 'RAG' });
  // with_rag_rewrite если включён rewrite
  if (rs.rewrite) {
    modes.push({ id: 'with_rag_rewrite', icon: '\ud83d\udd04', label: 'RAG+Rewrite' });
    // with_rag_full если ещё и rerank включён
    if (rs.rerank) {
      modes.push({ id: 'with_rag_full', icon: '\ud83c\udfaf', label: 'RAG+Rewrite+Rerank' });
    }
  }
  return modes;
}

async function runEval() {
  var btn = $('eval-btn'), st = $('eval-status'), rl = $('eval-results');
  btn.disabled = true;
  btn.textContent = '\u23f3 \u0412\u044b\u043f\u043e\u043b\u043d\u044f\u0435\u0442\u0441\u044f...';
  st.innerHTML = '<div class="loading">\u0417\u0430\u0433\u0440\u0443\u0436\u0430\u044e \u0432\u043e\u043f\u0440\u043e\u0441\u044b...</div>';
  rl.innerHTML = '';
  var startAll = Date.now();
  var globalTimer = setInterval(function() {
    var pr = $('eval-progress');
    if (!pr) return;
    var sec = Math.floor((Date.now() - startAll) / 1000);
    var m = Math.floor(sec / 60), s = sec % 60;
    var t = m > 0 ? m + '\u043c ' + s + '\u0441' : sec + '\u0441';
    var bar = pr.querySelector('.bar');
    if (bar) bar.textContent = '\u23f1 ' + t;
  }, 1000);
  try {
    var r = await fetch('/rag/questions');
    var d = await r.json();
    var qs = d.questions || [];
    window._evalQs = qs;
    // Активные режимы
    var modes = _getActiveEvalModes();
    var nmodes = modes.length;
    // Инициализируем счётчики для каждого режима
    var modeCounters = {};
    for (var mi = 0; mi < nmodes; mi++) {
      modeCounters[modes[mi].id] = { ok: 0, part: 0, miss: 0 };
    }
    var h = '<div id="eval-progress" style="margin-bottom:12px;font-size:14px"></div><div id="eval-log"></div><div id="eval-summary" style="margin-top:16px"></div>';
    rl.innerHTML = h;
    var log = $('eval-log'), pr = $('eval-progress');
    pr.innerHTML = '<div style="display:flex;align-items:center;gap:8px"><div style="flex:1;height:8px;background:#e0e0e0;border-radius:4px"><div id="eval-bar-fill" style="height:8px;background:#007aff;border-radius:4px;width:0%"></div></div><span class="bar">0/' + qs.length + ' \u23f1 0\u0441</span></div>';
    for (var i = 0; i < qs.length; i++) {
      var q = qs[i];
      var fill = $('eval-bar-fill');
      if (fill) fill.style.width = (i / qs.length * 100) + '%';
      var bar = pr.querySelector('.bar');
      if (bar) bar.textContent = (i + 1) + '/' + qs.length + ' \u23f1 ' + Math.floor((Date.now() - startAll) / 1000) + '\u0441';
      // Блок вопроса
      var block = document.createElement('div');
      block.id = 'eb-' + i;
      block.style.cssText = 'margin-bottom:16px;padding:12px;border-radius:8px;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.08)';
      var header = document.createElement('div');
      header.innerHTML = '<b>\u0412\u043e\u043f\u0440\u043e\u0441 ' + (i + 1) + ':</b> ' + esc(q.question) + '<br><span style="color:#666;font-size:13px">\u041e\u0436\u0438\u0434\u0430\u043d\u0438\u0435: ' + esc(q.expected) + '</span>';
      block.appendChild(header);
      var body = document.createElement('div');
      body.id = 'eq-' + i;
      body.style.marginTop = '8px';
      block.appendChild(body);
      log.appendChild(block);
      var bodyEl = $('eq-' + i);
      // Запускаем все режимы последовательно
      bodyEl.innerHTML = '';
      var hasError = false;
      for (var mi = 0; mi < nmodes && !hasError; mi++) {
        var mode = modes[mi];
        var label = mode.icon + ' ' + mode.label;
        var timerSpanId = 'tmr-' + mode.id + '-' + i;
        var resultRowId = 'res-' + mode.id + '-' + i;
        // Строка с таймером
        bodyEl.innerHTML += '<div id="' + resultRowId + '"><span style="color:#999">' + label + '... \u23f3 <span id="' + timerSpanId + '">0\u0441</span></span></div>';
        // Запускаем таймер — обновляем только span
        var tStart = Date.now();
        var modeTimer = setInterval(function(spanId, start) {
          return function() {
            var span = $(spanId);
            if (span) {
              var sec = Math.floor((Date.now() - start) / 1000);
              span.textContent = sec + '\u0441';
            }
          }
        }(timerSpanId, tStart), 1000);
        var respData, respText;
        try {
          var resp = await fetch('/rag/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: q.question, mode: mode.id }) });
          respData = await resp.json();
        } catch(e) {
          clearInterval(modeTimer);
          var errRow = $('res-' + mode.id + '-' + i);
          if (errRow) errRow.innerHTML = '<span style="color:#d32f20">\ud83d\udd34 ' + label + ': ' + e.message + '</span>';
          hasError = true;
          break;
        }
        clearInterval(modeTimer);
        respText = respData.response || '';
        var grade = await gradeAnswer(respText, q.expected);
        var tSec = Math.floor((Date.now() - tStart) / 1000);
        // Обновляем счётчик
        if (grade == '\u2705 \u0412\u0435\u0440\u043d\u043e') modeCounters[mode.id].ok++;
        else if (grade == '\ud83d\udfe1 \u0427\u0430\u0441\u0442\u0438\u0447\u043d\u043e') modeCounters[mode.id].part++;
        else modeCounters[mode.id].miss++;
        // Собираем строку результата
        var resultHtml = '<span style="color:#999">' + label + ':</span> ' + grade + ' <span style="color:#666;font-size:13px">' + mdToHtml(esc(respText)) + '</span> <span style="color:#999;font-size:11px">(' + tSec + '\u0441)</span>';
        // Если режим с rewrite — показываем rewritten
        if ((mode.id == 'with_rag_rewrite' || mode.id == 'with_rag_full') && respData.rewritten) {
          resultHtml += '<br><span style="color:#888;font-size:12px">\u2935\u2003rewritten: ' + esc(respData.rewritten) + '</span>';
        }
        if (mode.id != 'no_rag' && respData.sources && respData.sources.length) {
          resultHtml += '<br><span style="font-size:12px;color:#666">\ud83d\udcc4 ' + respData.sources.map(function(s) { return esc(s.split('/').pop()) }).join(', ') + '</span>';
        }
        // Заменяем содержимое строки
        var resRow = $(resultRowId);
        if (resRow) resRow.innerHTML = resultHtml;
      }
      if (hasError) continue;
    }
    // all done
    clearInterval(globalTimer);
    var totalSec = Math.floor((Date.now() - startAll) / 1000);
    var fill = $('eval-bar-fill');
    if (fill) fill.style.width = '100%';
    var bar = pr.querySelector('.bar');
    if (bar) bar.textContent = '\u2705 ' + qs.length + '/' + qs.length + ' \u23f1 ' + totalSec + '\u0441';
    // Итог — построчно, 1 строка на режим
    var summaryHtml = '';
    for (var mi = 0; mi < nmodes; mi++) {
      var mode = modes[mi];
      var c = modeCounters[mode.id] || { ok: 0, part: 0, miss: 0 };
      summaryHtml += '<div style="padding:8px 12px;background:#f8f9fa;border-radius:6px;margin-bottom:4px;font-size:14px">'
        + mode.icon + ' ' + mode.label + ': \u2705 \u0412\u0435\u0440\u043d\u043e=' + c.ok
        + ' \ud83d\udfe1 \u0427\u0430\u0441\u0442\u0438\u0447\u043d\u043e=' + c.part
        + ' \u274c \u041d\u0435\u0432\u0435\u0440\u043d\u043e=' + c.miss
        + '</div>';
    }
    summaryHtml += '<div style="padding:8px 12px;color:#999;font-size:13px">\u23f1 ' + (totalSec > 60 ? Math.floor(totalSec / 60) + '\u043c ' + totalSec % 60 + '\u0441' : totalSec + '\u0441') + '</div>';
    $('eval-summary').innerHTML = summaryHtml;
    st.innerHTML = '<div class="status ok">\u2705 \u041f\u0440\u043e\u0432\u0435\u0440\u043a\u0430 \u0437\u0430\u0432\u0435\u0440\u0448\u0435\u043d\u0430 (' + totalSec + '\u0441)</div>';
  } catch(e) {
    clearInterval(globalTimer);
    st.innerHTML = '<div class="status err">\ud83d\udd34 \u041e\u0448\u0438\u0431\u043a\u0430: ' + e.message + '</div>';
  } finally {
    btn.disabled = false;
    btn.textContent = '\ud83d\ude80 \u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u044c \u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0443 \u043f\u043e 10 \u0432\u043e\u043f\u0440\u043e\u0441\u0430\u043c';
  }
}

async function gradeAnswer(answer, expected) {
  try {
    var r = await fetch('/rag/grade', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ expected: expected, answer: answer }) });
    var d = await r.json();
    var g = d.grade || 'miss';
    if (g == 'exact') return '\u2705 \u0412\u0435\u0440\u043d\u043e';
    if (g == 'partial') return '\ud83d\udfe1 \u0427\u0430\u0441\u0442\u0438\u0447\u043d\u043e';
    return '\u274c \u041d\u0435\u0432\u0435\u0440\u043d\u043e';
  } catch(e) {
    return '\u274c \u041d\u0435\u0432\u0435\u0440\u043d\u043e';
  }
}

function toggleModelSection(show) { $('model-section').style.display = show ? 'block' : 'none'; }

function onProviderChange() {
  toggleModelSection(false);
  $('model-select').innerHTML = '<option value="">---</option>';
  $('model-status-load').textContent = '';
  applyProvider();
}

async function applyProvider() {
  try {
    var r = await fetch('/api/settings');
    var d = await r.json();
    var p = $('provider-select').value;
    var keys = d.api_keys || {};
    $('api-key-input').value = keys[p.toUpperCase()] || '';
    var hasKey = !!keys[p.toUpperCase()];
    $('key-status').textContent = hasKey ? '\u2705 \u041a\u043b\u044e\u0447 \u0441\u043e\u0445\u0440\u0430\u043d\u0451\u043d' : '';
    toggleModelSection(hasKey);
    if (hasKey) { await refreshModelSelect(d.model || ''); }
  } catch(e) {}
}

async function refreshModelSelect(currentModel) {
  var sel = $('model-select');
  sel.innerHTML = '<option value="">--- \u0432\u044b\u0431\u0435\u0440\u0438 \u043c\u043e\u0434\u0435\u043b\u044c ---</option>';
  try {
    var p = $('provider-select').value;
    var free = $('show-free').checked;
    var r = await fetch('/api/models?provider=' + p + '&free_only=' + free);
    var d = await r.json();
    if (d.models && d.models.length) {
      for (var m of d.models) {
        var o = document.createElement('option');
        o.value = m.id;
        o.textContent = (m.free ? '\ud83c\udd93 ' : '') + m.name;
        if (m.id === currentModel) o.selected = true;
        sel.appendChild(o);
      }
      $('model-status-load').textContent = '\u2705 ' + d.models.length;
      toggleModelSection(true);
    } else {
      $('model-status-load').textContent = '\u274c ' + (d.error || '\u043d\u0435\u0442 \u043c\u043e\u0434\u0435\u043b\u0435\u0439');
    }
  } catch(e) {
    $('model-status-load').textContent = '\u274c ' + e.message;
  }
}

async function loadModels() {
  var p = $('provider-select').value;
  var free = $('show-free').checked;
  $('model-status-load').textContent = '\u23f3...';
  try {
    var r = await fetch('/api/models?provider=' + p + '&free_only=' + free);
    var d = await r.json();
    var sel = $('model-select');
    sel.innerHTML = '<option value="">--- \u0432\u044b\u0431\u0435\u0440\u0438 \u043c\u043e\u0434\u0435\u043b\u044c ---</option>';
    if (d.models && d.models.length) {
      for (var m of d.models) {
        var o = document.createElement('option');
        o.value = m.id;
        o.textContent = (m.free ? '\ud83c\udd93 ' : '') + m.name;
        if (m.id === d.current) o.selected = true;
        sel.appendChild(o);
      }
      $('model-status-load').textContent = '\u2705 ' + d.models.length;
    } else {
      $('model-status-load').textContent = '\u274c ' + (d.error || '\u043d\u0435\u0442 \u043c\u043e\u0434\u0435\u043b\u0435\u0439');
    }
  } catch(e) {
    $('model-status-load').textContent = '\u274c ' + e.message;
  }
}

async function saveKey() {
  var p = $('provider-select').value;
  var k = $('api-key-input').value;
  if (!k) { $('key-status').textContent = '\u274c \u0412\u0432\u0435\u0434\u0438 \u043a\u043b\u044e\u0447'; return; }
  try {
    var old = await (await fetch('/api/settings')).json();
    var keys = old.api_keys || {};
    keys[p.toUpperCase()] = k;
    var r = await fetch('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider: p, api_keys: keys }) });
    var d = await r.json();
    if (d.status === 'saved') {
      $('key-status').textContent = '\u2705 \u041a\u043b\u044e\u0447 \u0441\u043e\u0445\u0440\u0430\u043d\u0451\u043d';
      toggleModelSection(true);
      loadModels();
    } else { $('key-status').textContent = '\u274c Error'; }
  } catch(e) { $('key-status').textContent = '\u274c ' + e.message; }
}

async function saveModel() {
  var m = $('model-select').value;
  var p = $('provider-select').value;
  if (!m) { $('model-status').textContent = '\u274c \u0412\u044b\u0431\u0435\u0440\u0438 \u043c\u043e\u0434\u0435\u043b\u044c'; return; }
  try {
    var r = await fetch('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model: m, provider: p }) });
    var d = await r.json();
    $('model-status').textContent = d.status === 'saved' ? '\u2705 \u041c\u043e\u0434\u0435\u043b\u044c \u0438 \u043f\u0440\u043e\u0432\u0430\u0439\u0434\u0435\u0440 \u0441\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u044b' : '\u274c Error';
  } catch(e) { $('model-status').textContent = '\u274c ' + e.message; }
}

function loadRagSettings() {
  try {
    $('rag-rewrite').checked = window._ragSettings ? window._ragSettings.rewrite : true;
    $('rag-rerank').checked = window._ragSettings ? window._ragSettings.rerank : true;
    $('rag-retrieve-k').value = window._ragSettings ? window._ragSettings.retrieve_k : 20;
    $('rag-rerank-k').value = window._ragSettings ? window._ragSettings.rerank_k : 5;
    $('rag-threshold').value = window._ragSettings ? window._ragSettings.threshold : 0.5;
  } catch(e) {}
}

async function saveRagSettings() {
  var rewrite = $('rag-rewrite').checked;
  var rerank = $('rag-rerank').checked;
  var retrieve_k = parseInt($('rag-retrieve-k').value) || 20;
  var rerank_k = parseInt($('rag-rerank-k').value) || 5;
  var threshold = parseFloat($('rag-threshold').value) || 0.5;
  try {
    var old = await (await fetch('/api/settings')).json();
    old.rag_rewrite = rewrite;
    old.rag_rerank = rerank;
    old.rag_retrieve_k = retrieve_k;
    old.rag_rerank_k = rerank_k;
    old.rag_threshold = threshold;
    var r = await fetch('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(old) });
    var d = await r.json();
    $('rag-settings-status').textContent = d.status === 'saved' ? '\u2705 RAG настройки сохранены' : '\u274c Error';
  } catch(e) {
    $('rag-settings-status').textContent = '\u274c ' + e.message;
  }
}

// Обновляем загрузку настроек, чтобы читать RAG-параметры
async function loadSettings() {
  try {
    var r = await fetch('/api/settings');
    var d = await r.json();
    window._ragSettings = {
      rewrite: d.rag_rewrite !== undefined ? d.rag_rewrite : true,
      rerank: d.rag_rerank !== undefined ? d.rag_rerank : true,
      retrieve_k: d.rag_retrieve_k || 20,
      rerank_k: d.rag_rerank_k || 5,
      threshold: d.rag_threshold || 0.5,
    };
    $('provider-select').value = d.provider || 'deepseek';
    await applyProvider();
    // Заполняем RAG-настройки из загруженных данных
    loadRagSettings();
  } catch(e) {}
}

try { loadSettings() } catch(e) {}
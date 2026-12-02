const DATA_URL = './data/current.json';
let deferredInstallPrompt;
let waitingServiceWorker;
let payload = { meta: {}, matches: [], engines: [] };
const allowedViews = new Set(['predictions','results','engines','live','operations']);
let activeView = allowedViews.has(location.hash.slice(1)) ? location.hash.slice(1) : 'predictions';

const $ = (id) => document.getElementById(id);
const escapeHtml = (value = '') => String(value).replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
const unique = (items) => [...new Set(items.filter(Boolean))].sort();
const formatDate = (value) => value ? new Intl.DateTimeFormat('it-IT',{weekday:'short',day:'2-digit',month:'short'}).format(new Date(`${value}T12:00:00`)) : 'Oggi';
const WORKFLOWS = {
  results: 'https://github.com/giolanni/GioOver25/actions/workflows/manual-results.yml',
  ranking: 'https://github.com/giolanni/GioOver25/actions/workflows/manual-ranking.yml'
};

function localIsoDate() {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}

async function openOperation(type) {
  const selectedDate = $('operationDate').value;
  if (!selectedDate) {
    $('operationStatus').textContent = 'Seleziona prima una data.';
    $('operationStatus').hidden = false;
    $('operationDate').focus();
    return;
  }
  const label = type === 'results' ? 'risultati e Append Results' : 'partite e Rank Matches';
  if (!window.confirm(`Stai per generare ${label} per il ${selectedDate}. Si aprirà GitHub in una nuova scheda per la conferma finale.`)) return;
  const workflowWindow = window.open(WORKFLOWS[type], '_blank');
  if (workflowWindow) workflowWindow.opener = null;
  let copied = false;
  try {
    await navigator.clipboard.writeText(selectedDate);
    copied = true;
  } catch (_) {
    // Il browser può bloccare gli appunti: la data resta visibile nel messaggio.
  }
  $('operationStatus').textContent = copied
    ? `Data ${selectedDate} copiata. Su GitHub incollala nel campo Data e premi Run workflow.`
    : `Su GitHub inserisci ${selectedDate} nel campo Data e premi Run workflow.`;
  $('operationStatus').hidden = false;
  if (!workflowWindow) $('operationStatus').textContent += ' Il browser ha bloccato la nuova scheda: abilita i popup e riprova.';
}

async function loadData() {
  $('statusMessage').hidden = true;
  try {
    const response = await fetch(`${DATA_URL}?v=${Date.now()}`, { cache: 'no-store' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    payload = await response.json();
    payload.matches ??= [];
    payload.engines ??= [];
    hydrateFilters();
    if (activeView === 'live' && !$('engineFilter').value) {
      const options = Array.from($('engineFilter').options, x => x.value);
      $('engineFilter').value = options.includes('v20') ? 'v20' : (options.find(Boolean) || '');
    }
    document.querySelectorAll('.tabs button').forEach(x => x.classList.toggle('active', x.dataset.view === activeView));
    render();
  } catch (error) {
    $('statusMessage').textContent = `Dati non disponibili: ${error.message}. Riprova tra poco.`;
    $('statusMessage').hidden = false;
    payload = { meta: {}, matches: [], engines: [] };
    render();
  }
}

function hydrateFilters() {
  const dates = unique(payload.matches.map(x => x.match_date));
  const selectedDate = $('dateFilter').value || payload.meta.match_date || dates.at(-1) || '';
  $('dateFilter').innerHTML = dates.length ? dates.map(d => `<option value="${escapeHtml(d)}" ${d===selectedDate?'selected':''}>${escapeHtml(formatDate(d))}</option>`).join('') : '<option value="">Oggi</option>';
  const engines = unique([...payload.matches.map(x => x.engine), ...payload.engines.map(x => x.name)]);
  const currentEngine = $('engineFilter').value;
  $('engineFilter').innerHTML = '<option value="">Tutti</option>' + engines.map(e => `<option ${e===currentEngine?'selected':''}>${escapeHtml(e)}</option>`).join('');
}

function filteredMatches() {
  const date = $('dateFilter').value, engine = $('engineFilter').value, band = $('bandFilter').value;
  const matches = payload.matches.filter(x => {
    const bandMatch = !band || x.band === band;
    return (!date || x.match_date === date) && (!engine || x.engine === engine) && bandMatch;
  });
  if (activeView === 'predictions' || band === 'ALTA') {
    matches.sort((a, b) => {
      const scoreA = Number.isFinite(a.score) ? a.score : -Infinity;
      const scoreB = Number.isFinite(b.score) ? b.score : -Infinity;
      return scoreB - scoreA || String(a.start_time || '99:99').localeCompare(String(b.start_time || '99:99'));
    });
  }
  return matches;
}

function liveSummary(rows, onlyHigh = false) {
  const selected = onlyHigh ? rows.filter(x => x.band === 'ALTA') : rows;
  const counts = { OK: 0, KO: 0, PENDING: 0, UNKNOWN: 0 };
  selected.forEach(x => counts[x.live_outcome] = (counts[x.live_outcome] || 0) + 1);
  const finals = selected.filter(x => ['FINAL','FT','FINALE','FINISHED'].includes(x.live_status));
  const ok = finals.filter(x => x.live_outcome === 'OK').length;
  const ko = finals.filter(x => x.live_outcome === 'KO').length;
  const total = ok + ko;
  const rate = total ? `${(ok * 100 / total).toFixed(1)}%` : 'n.d.';
  return `OK ${counts.OK} · KO ${counts.KO} · Attesa ${counts.PENDING} · Senza dati ${counts.UNKNOWN} · Finali ${ok}/${total} (${rate})`;
}

function renderReportLinks() {
  const links = $('reportLinks');
  let available = false;
  for (const link of links.querySelectorAll('a')) {
    const report = payload.reports?.[link.dataset.report];
    link.hidden = !report;
    if (!report) {
      link.removeAttribute('href');
      continue;
    }
    const filename = encodeURIComponent(report.filename);
    link.href = `./data/reports/${filename}?v=${encodeURIComponent(report.version)}`;
    link.download = report.filename;
    const time = link.querySelector('time');
    time.dateTime = report.date;
    time.textContent = formatDate(report.date);
    available = true;
  }
  links.hidden = !available || !['predictions', 'results'].includes(activeView);
}

function render() {
  const rows = filteredMatches();
  const resultRows = rows.filter(x => ['OK','KO'].includes(x.result));
  $('pageTitle').textContent = activeView === 'results' ? 'Risultati' : activeView === 'engines' ? 'Rendimento engine · 30 giorni' : activeView === 'live' ? 'Monitor LIVE' : activeView === 'operations' ? 'Operazioni manuali' : 'Partite di oggi';
  $('kpiSection').hidden = activeView === 'engines' || activeView === 'operations';
  $('filterSection').hidden = activeView === 'engines' || activeView === 'operations';
  $('liveSummary').hidden = activeView !== 'live';
  $('operationsSection').hidden = activeView !== 'operations';
  renderReportLinks();
  $('lastUpdate').textContent = activeView === 'live'
    ? (payload.meta.live_updated_at ? `Snapshot LIVE: ${payload.meta.live_updated_at} · aggiornamento automatico ogni 15 minuti` : 'Snapshot LIVE non ancora disponibile')
    : (payload.meta.updated_at ? `Ultimo aggiornamento: ${payload.meta.updated_at}` : 'In attesa della prima generazione automatica');
  $('matchesKpi').textContent = new Set(rows.map(x => `${x.match_date}|${x.league_id}|${x.home}|${x.away}`)).size;
  $('highKpi').textContent = rows.filter(x => x.band === 'ALTA').length;
  $('okKpi').textContent = resultRows.filter(x => x.result === 'OK').length;
  $('koKpi').textContent = resultRows.filter(x => x.result === 'KO').length;
  if (activeView === 'operations') {
    $('content').innerHTML = '';
    return;
  }
  if (activeView === 'engines') return renderEngines();
  if (activeView === 'live') return renderLive(rows);
  const visible = activeView === 'results' ? resultRows : rows;
  $('content').innerHTML = visible.length ? visible.map(renderMatch).join('') : '<div class="empty">Nessun dato disponibile per i filtri selezionati.</div>';
}

function renderLive(rows) {
  const ordered = [...rows].sort((a,b) => Number(b.score || -Infinity) - Number(a.score || -Infinity));
  $('liveHigh').textContent = liveSummary(ordered, true);
  $('liveTotal').textContent = liveSummary(ordered, false);
  $('content').innerHTML = ordered.length ? ordered.map(renderLiveMatch).join('') : '<div class="empty">Nessun pronostico disponibile per i filtri selezionati.</div>';
}

function renderLiveMatch(m) {
  const bandClass = (m.band || 'BASSA').toLowerCase().replace(/[^a-z]/g,'');
  const hasScore = Number.isFinite(m.live_home_goals) && Number.isFinite(m.live_away_goals);
  const liveScore = hasScore ? `${m.live_home_goals}–${m.live_away_goals}` : '—';
  const minute = m.live_minute || ({FINAL:'Finale',SCHEDULED:'Da iniziare',POSTPONED:'Rinviata'}[m.live_status] || 'Senza dati');
  const outcome = m.live_outcome || 'UNKNOWN';
  const outcomeLabel = {OK:'OK',KO:'KO',PENDING:'IN ATTESA',UNKNOWN:'SENZA DATI'}[outcome] || outcome;
  return `<article class="match-card live-card"><div class="card-top"><span class="league">${escapeHtml(m.league_id)}</span><span class="time">${escapeHtml(m.start_time || '—')}</span></div><div class="teams"><span>${escapeHtml(m.home)}</span><span class="live-score">${escapeHtml(liveScore)}<small>${escapeHtml(minute)}</small></span><span class="away">${escapeHtml(m.away)}</span></div><div class="card-bottom"><div><span class="pill ${bandClass}">${escapeHtml(m.band || '—')}</span> <span class="engine">${escapeHtml(m.engine || '')}</span> <span class="engine">Score ${Number(m.score || 0).toFixed(1)}</span></div><strong class="live-${outcome.toLowerCase()}">${outcomeLabel}</strong></div></article>`;
}

function renderMatch(m) {
  const bandClass = (m.band || 'BASSA').toLowerCase().replace(/[^a-z]/g,'');
  const result = m.result ? `<strong class="status-${m.result.toLowerCase()}">${escapeHtml(m.result)}</strong>` : '<span class="muted">Da giocare</span>';
  const finalScore = Number.isFinite(m.home_goals) && Number.isFinite(m.away_goals) ? `<span class="score">${m.home_goals}–${m.away_goals}</span>` : '';
  const prediction = Number.isFinite(m.score) ? `<span class="engine">Score ${Number(m.score).toFixed(1)}</span>` : '';
  return `<article class="match-card"><div class="card-top"><span class="league">${escapeHtml(m.league_id)}</span><span class="time">${escapeHtml(m.start_time || '—')}</span></div><div class="teams"><span>${escapeHtml(m.home)}</span><span class="versus">VS</span><span class="away">${escapeHtml(m.away)}</span></div><div class="card-bottom"><div><span class="pill ${bandClass}">${escapeHtml(m.band || '—')}</span> <span class="engine">${escapeHtml(m.engine || '')}</span> ${prediction}</div><div>${finalScore} ${result}</div></div></article>`;
}

function renderEngines() {
  const engines = [...payload.engines].sort((a,b) => (b.hit_rate || 0) - (a.hit_rate || 0));
  const scope = `<div class="notice"><strong>Periodo:</strong> ultimi ${payload.meta.stats_days || 30} giorni · <strong>Fascia:</strong> ALTA esatta · solo risultati OK/KO.<br><small>Engine VG: esito BTTS · altri engine: esito Over 2.5.</small></div>`;
  $('content').innerHTML = engines.length ? scope + engines.map(e => `<article class="engine-card"><div><strong>${escapeHtml(e.name)}</strong><br><small>${e.ok || 0} OK · ${e.ko || 0} KO · ${e.total || 0} totali</small></div><strong class="${(e.hit_rate||0)>=80?'ok':''}">${Number(e.hit_rate||0).toFixed(1)}%</strong></article>`).join('') : '<div class="empty">Le statistiche degli engine compariranno dopo il primo aggiornamento.</div>';
}

document.querySelectorAll('.tabs button').forEach(button => button.addEventListener('click', () => {
  document.querySelectorAll('.tabs button').forEach(x => x.classList.remove('active'));
  button.classList.add('active');
  activeView = button.dataset.view;
  history.replaceState(null, '', `#${activeView}`);
  if (activeView === 'live' && !$('engineFilter').value) {
    const options = Array.from($('engineFilter').options, x => x.value);
    $('engineFilter').value = options.includes('v20') ? 'v20' : (options.find(Boolean) || '');
  }
  render();
}));
window.addEventListener('hashchange', () => {
  const requested = location.hash.slice(1);
  if (!allowedViews.has(requested)) return;
  activeView = requested;
  loadData();
});
['dateFilter','engineFilter','bandFilter'].forEach(id => $(id).addEventListener('change', render));
$('refreshButton').addEventListener('click', loadData);
window.addEventListener('beforeinstallprompt', event => { event.preventDefault(); deferredInstallPrompt = event; $('installButton').hidden = false; });
$('installButton').addEventListener('click', async () => { if (!deferredInstallPrompt) return; deferredInstallPrompt.prompt(); await deferredInstallPrompt.userChoice; deferredInstallPrompt = null; $('installButton').hidden = true; });
$('updateButton').addEventListener('click', () => {
  if (!waitingServiceWorker) return;
  $('updateButton').textContent = 'Aggiornamento…';
  $('updateButton').disabled = true;
  waitingServiceWorker.postMessage({ type: 'SKIP_WAITING' });
});
window.addEventListener('appinstalled', () => { $('installButton').hidden = true; });
if ('serviceWorker' in navigator) {
  let refreshing = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (refreshing) return;
    refreshing = true;
    window.location.reload();
  });
  window.addEventListener('load', async () => {
    const registration = await navigator.serviceWorker.register('./sw.js');
    const offerUpdate = worker => {
      waitingServiceWorker = worker;
      $('updateButton').hidden = false;
    };
    if (registration.waiting && navigator.serviceWorker.controller) offerUpdate(registration.waiting);
    registration.addEventListener('updatefound', () => {
      const worker = registration.installing;
      if (!worker) return;
      worker.addEventListener('statechange', () => {
        if (worker.state === 'installed' && navigator.serviceWorker.controller) offerUpdate(worker);
      });
    });
    registration.update().catch(() => {});
  });
}
loadData();
setInterval(() => { if (activeView === 'live') loadData(); }, 60000);
$('operationDate').value = localIsoDate();
$('generateResults').addEventListener('click', () => openOperation('results'));
$('generateRanking').addEventListener('click', () => openOperation('ranking'));

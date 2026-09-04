/* app.js — shared logic for both index and facility pages.
 - Loads data/facilities.json
 - Renders list on index
 - Renders facility view on facility.html?slug=...
 - Registers service worker
*/
const DATA_URL = 'data/facilities.json';

function isoToLocal(isoString){
  try{
    const d = new Date(isoString);
    return d.toLocaleString();
  }catch(e){return isoString}
}

async function loadData(){
  const resp = await fetch(DATA_URL, {cache: 'no-cache'});
  if(!resp.ok) throw new Error('Failed to load data');
  return resp.json();
}

function onIndex(data){
  document.getElementById('last-updated').textContent = 'Last updated: ' + isoToLocal(data.last_updated_utc);
  const list = document.getElementById('facilities-list');
  list.innerHTML = '';
  data.facilities.forEach(f => {
    const a = document.createElement('a');
    a.href = `facility.html?slug=${encodeURIComponent(f.slug)}`;
    a.className = 'card';
    a.setAttribute('aria-labelledby', `title-${f.slug}`);
    a.innerHTML = `<h3 id="title-${f.slug}">${f.name}</h3><p>View historical popular times (All Days Avg + Mon–Sun)</p>`;
    list.appendChild(a);
  });
}

function populateDaySelect(select, charts){
  select.innerHTML = '';
  const keys = Object.keys(charts);
  keys.forEach(k => {
    const opt = document.createElement('option');
    opt.value = k;
    opt.textContent = k.replace(/_/g,' ').replace(/\b(avg)\b/i, 'Avg');
    select.appendChild(opt);
  });
  return keys[0];
}

function onFacility(data){
  const params = new URLSearchParams(location.search);
  const slug = params.get('slug');
  if(!slug){
    location.href = 'index.html';
    return;
  }
  const facility = data.facilities.find(f => f.slug === slug);
  if(!facility){
    document.getElementById('facility-title').textContent = 'Facility not found';
    return;
  }
  document.getElementById('facility-title').textContent = facility.name;

  const daySelect = document.getElementById('day-select');
  const defaultDay = populateDaySelect(daySelect, facility.charts);

  const chartImg = document.getElementById('chart');
  const caption = document.getElementById('chart-caption');

  function updateChart(dayKey){
    const path = facility.charts[dayKey];
    chartImg.src = path;
    chartImg.alt = `${facility.name} — ${dayKey.replace(/_/g,' ')}`;
    caption.textContent = 'Historical, aggregate data only. Last updated: ' + isoToLocal(data.last_updated_utc);
  }

  updateChart(defaultDay);
  daySelect.addEventListener('change', () => updateChart(daySelect.value));
  daySelect.focus();
}

document.addEventListener('DOMContentLoaded', async () => {
  try{
    const data = await loadData();
    if(document.getElementById('facilities-list')){
      onIndex(data);
    }
    if(document.getElementById('day-select')){
      onFacility(data);
    }
  }catch(e){
    console.error('Error loading data:', e);
    const el = document.getElementById('main');
    if(el) el.insertAdjacentHTML('afterbegin', '<p class="muted">Unable to load data. Please try again later.</p>');
  }

  if('serviceWorker' in navigator){
    navigator.serviceWorker.register('service-worker.js')
      .then(reg => console.log('Service Worker registered (scope:', reg.scope, ')'))
      .catch(err => console.warn('Service Worker registration failed:', err));
  }
});
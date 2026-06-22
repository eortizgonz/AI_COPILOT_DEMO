const chat = document.getElementById('chat');
const form = document.getElementById('askForm');
const input = document.getElementById('question');
const rowsBody = document.getElementById('dataRows');
const orderRows = document.getElementById('orderRows');
const simOutput = document.getElementById('simOutput');

function addMessage(text, cls) {
  const div = document.createElement('div');
  div.className = cls;
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

async function ask(q) {
  addMessage(q, 'user');
  input.value = '';
  const res = await fetch('/ask', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({question:q})});
  const data = await res.json();
  addMessage(data.answer, 'bot');
}

form.addEventListener('submit', (e) => {
  e.preventDefault();
  const q = input.value.trim();
  if (q) ask(q);
});

document.querySelectorAll('.examples button').forEach(btn => btn.addEventListener('click', () => ask(btn.textContent)));

(window.PRODUCTION_ROWS || []).forEach(r => {
  const tr = document.createElement('tr');
  tr.innerHTML = `<td>${r.date}</td><td>${r.shift}</td><td>${r.line}</td><td>${r.planned_units}</td><td>${r.actual_units}</td><td>${r.downtime_min}</td><td>${r.scrap_units}</td><td>${Math.round(r.oee*100)}%</td>`;
  rowsBody.appendChild(tr);
});

(window.ME_ORDERS || []).forEach(r => {
  const tr = document.createElement('tr');
  tr.innerHTML = `<td>${r.order_id}</td><td>${r.material}</td><td>${r.line}</td><td>${r.operation}</td><td><span class="status ${r.status.toLowerCase()}">${r.status}</span></td><td>${r.planned_qty}</td><td>${r.completed_qty}</td><td>${r.scrap_qty}</td>`;
  orderRows.appendChild(tr);
});

const miiStatusBtn = document.getElementById('miiStatusBtn');
if (miiStatusBtn) {
  miiStatusBtn.addEventListener('click', async () => {
    const res = await fetch('/mii/status');
    const data = await res.json();
    addMessage(`Estado MII: ${data.mode} - ${data.message}`, 'bot');
  });
}

const simStatusBtn = document.getElementById('simStatusBtn');
if (simStatusBtn) {
  simStatusBtn.addEventListener('click', async () => {
    const res = await fetch('/simulator/status');
    const data = await res.json();
    addMessage(`Simulador: MII ${data.mii}, ME ${data.me}. ${data.message}`, 'bot');
  });
}

const endpoints = {
  miiProduction: '/simulator/mii/production',
  miiTickets: '/simulator/mii/tickets',
  meOrders: '/simulator/me/orders',
  meSfc: '/simulator/me/sfc',
  meNc: '/simulator/me/nonconformances'
};

document.querySelectorAll('[data-sim]').forEach(btn => {
  btn.addEventListener('click', async () => {
    const key = btn.getAttribute('data-sim');
    const res = await fetch(endpoints[key]);
    const data = await res.json();
    simOutput.textContent = JSON.stringify(data, null, 2);
  });
});

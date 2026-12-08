const fallback = {
  n1: {
    count: 21,
    time: '5.153',
    hint: 'lazy load: один запрос на авторов и по одному на книги каждого автора.',
    queries: (() => {
      const q = ['SELECT * FROM authors;'];
      for (let i = 1; i <= 20; i++) q.push('SELECT * FROM books WHERE author_id = ' + i + ';');
      return q;
    })()
  },
  selectin: {
    count: 2,
    time: '2.436',
    hint: 'selectinload: отдельный SELECT книг через WHERE author_id IN (...).',
    queries: ['SELECT * FROM authors;', 'SELECT * FROM books WHERE author_id IN (1..20);']
  },
  joined: {
    count: 1,
    time: '2.611',
    hint: 'joinedload: один JOIN-запрос, но строки родителя дублируются.',
    queries: ['SELECT authors.*, books.* FROM authors LEFT JOIN books ON books.author_id = authors.id;']
  }
};

let current = 'n1';
let timers = [];

function clearTimers() {
  timers.forEach(clearTimeout);
  timers = [];
}

function addLog(text, cls) {
  const log = document.getElementById('queryLog');
  const line = document.createElement('div');
  line.className = 'line' + (cls ? ' ' + cls : '');
  line.innerHTML = '<b>&gt;</b> ' + text;
  log.appendChild(line);
  log.scrollTop = log.scrollHeight;
}

async function fetchSimulation(mode) {
  try {
    const res = await fetch('/api/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode })
    });
    if (!res.ok) throw new Error('api');
    const data = await res.json();
    return {
      count: data.select_count,
      time: Number(data.time_ms).toFixed(3),
      hint: fallback[mode].hint,
      queries: data.queries,
      source: 'api'
    };
  } catch (e) {
    return { ...fallback[mode], source: 'fallback' };
  }
}

async function run(mode) {
  clearTimers();
  current = mode;
  document.querySelectorAll('.mode[data-mode]').forEach(b => {
    b.classList.toggle('active', b.dataset.mode === mode);
  });
  const grid = document.getElementById('queryGrid');
  const log = document.getElementById('queryLog');
  grid.innerHTML = '';
  log.innerHTML = '';
  document.getElementById('queryCount').textContent = '0';
  document.getElementById('timeValue').textContent = '—';

  const data = await fetchSimulation(mode);
  document.getElementById('modeHint').textContent = data.hint;

  const chips = [];
  if (mode === 'n1') {
    chips.push({ text: 'SELECT authors', cls: 'big' });
    for (let i = 1; i < data.count; i++) chips.push({ text: 'books ' + i, cls: 'small' });
  } else if (mode === 'selectin') {
    chips.push({ text: 'SELECT authors', cls: 'big' });
    chips.push({ text: 'SELECT books IN (' + (data.count - 1) + ')', cls: 'medium' });
  } else {
    chips.push({ text: 'SELECT authors JOIN books', cls: 'wide' });
  }

  chips.forEach((chip, i) => {
    timers.push(setTimeout(() => {
      const el = document.createElement('div');
      el.className = 'chip ' + chip.cls;
      el.textContent = chip.text;
      grid.appendChild(el);
      document.getElementById('queryCount').textContent = String(i + 1);
      const sql = data.queries && data.queries[i] ? data.queries[i] : 'SELECT ...';
      addLog(sql.length > 120 ? sql.slice(0, 117) + '...' : sql);
      if (i === chips.length - 1) {
        document.getElementById('timeValue').textContent = data.time;
        addLog('-- ' + data.count + ' SELECT · ' + data.time + ' ms', 'sum');
      }
    }, i * (mode === 'n1' ? 55 : 260)));
  });
}

async function loadBenchmark() {
  try {
    const res = await fetch('/api/benchmark');
    if (!res.ok) return;
    const data = await res.json();
    const rows = document.querySelectorAll('.bench-row');
    const max = Math.max(...data.rows.map(r => r.avg_ms));
    data.rows.forEach((r, i) => {
      const row = rows[i];
      if (!row) return;
      const fill = row.querySelector('.bench-fill');
      const value = row.querySelector('.bench-value');
      const small = row.querySelector('.bench-label small');
      if (fill) fill.dataset.width = String(Math.round((r.avg_ms / max) * 100));
      if (value) value.textContent = Number(r.avg_ms).toFixed(3) + ' ms';
      if (small) small.textContent = r.select_count + ' SELECT';
    });
    const note = document.querySelector('.bench-note');
    if (note) {
      note.textContent = data.method + '. Абсолютные миллисекунды зависят от машины. Главное — асимптотика: N+1 растёт линейно, eager loading держит число запросов почти постоянным.';
    }
    document.querySelectorAll('.bench-fill').forEach(bar => {
      if (bar.closest('.reveal.on')) bar.style.width = bar.dataset.width + '%';
    });
  } catch (e) {}
}

document.querySelectorAll('.mode[data-mode]').forEach(btn => {
  btn.addEventListener('click', () => run(btn.dataset.mode));
});
document.getElementById('rerun').addEventListener('click', () => run(current));

document.querySelectorAll('.copy').forEach(btn => {
  btn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(btn.dataset.copy);
      const old = btn.textContent;
      btn.textContent = 'ok';
      setTimeout(() => { btn.textContent = old; }, 1200);
    } catch (e) {}
  });
});

const io = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.classList.add('on');
      entry.target.querySelectorAll('.bench-fill').forEach(bar => {
        bar.style.width = bar.dataset.width + '%';
      });
    }
  });
}, { threshold: 0.18 });

document.querySelectorAll('.reveal').forEach(el => io.observe(el));


const runTests = document.getElementById('runTests');
if (runTests) {
  runTests.addEventListener('click', async () => {
    const out = document.getElementById('testOutput');
    runTests.disabled = true;
    out.textContent = 'Запускаю pytest...';
    out.className = 'test-output';
    try {
      const res = await fetch('/api/tests', { method: 'POST' });
      const data = await res.json();
      out.textContent = data.output || (data.ok ? 'OK' : 'FAILED');
      out.className = 'test-output ' + (data.ok ? 'ok' : 'fail');
    } catch (e) {
      out.textContent = 'API недоступен. Запусти uvicorn.';
      out.className = 'test-output fail';
    } finally {
      runTests.disabled = false;
    }
  });
}

loadBenchmark();
setTimeout(() => run('n1'), 400);
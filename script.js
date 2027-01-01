const $ = id => document.getElementById(id);

// Storage (falls back to memory if the browser blocks localStorage)
const memory = {};
function save(key, value) {
  memory[key] = value;
  try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {}
}
function load(key, fallback) {
  try {
    const v = localStorage.getItem(key);
    if (v !== null) return JSON.parse(v);
  } catch (e) {}
  return key in memory ? memory[key] : fallback;
}

// Turn the password into a hash so it is not stored as plain text
async function hash(text) {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return Array.from(new Uint8Array(bytes), b => b.toString(16).padStart(2, '0')).join('');
}

// Decide which page to show
function showPage() {
  const users = load('users', {});
  const email = load('session', null);
  const user = users[email];
  const page = location.hash.slice(1);

  if (user && page !== 'home') { location.hash = 'home'; return; }
  if (!user && page === 'home') { location.hash = 'login'; return; }

  $('home').hidden = !user;
  $('auth').hidden = !!user;
  $('registerForm').hidden = page === 'login';
  $('loginForm').hidden = page !== 'login';
  if (user) {
    $('welcome').textContent = 'Welcome, ' + user.name;
    showTasks(email);
    $('notes').value = load('notes:' + email, '');
  }
}

$('registerForm').onsubmit = async e => {
  e.preventDefault();
  const users = load('users', {});
  const email = $('rEmail').value.trim().toLowerCase();
  if ($('rPass').value !== $('rPass2').value) { $('rMsg').textContent = 'The passwords do not match.'; return; }
  if (users[email]) { $('rMsg').textContent = 'This email is already registered. Log in instead.'; return; }

  users[email] = { name: $('rName').value.trim(), password: await hash($('rPass').value) };
  save('users', users);
  save('session', email);      // log the new user in
  e.target.reset();
  $('rMsg').textContent = '';
  location.hash = 'home';      // go to the home page
};

$('loginForm').onsubmit = async e => {
  e.preventDefault();
  const email = $('lEmail').value.trim().toLowerCase();
  const user = load('users', {})[email];
  if (!user || user.password !== await hash($('lPass').value)) {
    $('lMsg').textContent = 'Wrong email or password.';
    return;
  }
  save('session', email);
  e.target.reset();
  $('lMsg').textContent = '';
  location.hash = 'home';
};

$('logout').onclick = () => { save('session', null); location.hash = 'login'; };

function showTasks(email) {
  const tasks = load('tasks:' + email, []);
  const done = tasks.filter(t => t.done).length;
const percent = tasks.length ? Math.round(done / tasks.length * 100) : 0;
$('percent').textContent = percent + '%';
$('bar').value = percent;
$('count').textContent = done + ' of ' + tasks.length + ' tasks done';
  $('list').replaceChildren(...tasks.map(t => {
    const li = document.createElement('li');
    const label = document.createElement('label');
    const box = document.createElement('input');
    const span = document.createElement('span');
    box.type = 'checkbox';
    box.checked = t.done;
    box.onchange = () => { t.done = box.checked; save('tasks:' + email, tasks); showTasks(email); };
    span.textContent = t.text;
    label.append(box, span);
    li.append(label);
    return li;
  }));
}

$('taskForm').onsubmit = e => {
  e.preventDefault();
  const email = load('session', null);
  const tasks = load('tasks:' + email, []);
  tasks.push({ text: $('task').value.trim(), done: false });
  save('tasks:' + email, tasks);
  e.target.reset();
  showTasks(email);
};

$('notes').oninput = () => save('notes:' + load('session', null), $('notes').value);
window.onhashchange = showPage;
showPage();
/* auth.js — shared auth helpers across all pages */

async function logout() {
  await fetch('/api/logout', { method: 'POST', credentials: 'include' });
  location.href = '/';
}

async function requireAuth() {
  try {
    const res = await fetch('/api/me', { credentials: 'include' });
    if (!res.ok) { location.href = '/'; return null; }
    return await res.json();
  } catch {
    location.href = '/';
    return null;
  }
}

function setNavUser(user) {
  const nameEl   = document.getElementById('nav-name');
  const avatarEl = document.getElementById('nav-avatar');
  if (nameEl)   nameEl.textContent     = user.full_name || user.username;
  if (avatarEl) {
    avatarEl.textContent    = (user.full_name || user.username)[0].toUpperCase();
    avatarEl.style.background = user.avatar_color || '#6366f1';
  }
}

function showToast(msg, type = 'success') {
  const t = document.getElementById('toast');
  if (!t) return;
  t.textContent  = msg;
  t.className    = `show ${type}`;
  clearTimeout(t._timer);
  t._timer = setTimeout(() => { t.className = ''; }, 3000);
}

function diffBadge(difficulty) {
  const map = { Beginner: 'badge-beginner', Intermediate: 'badge-intermediate', Advanced: 'badge-advanced' };
  return `<span class="badge ${map[difficulty] || 'badge-category'}">${difficulty}</span>`;
}

function stars(rating) {
  const full  = Math.round(rating);
  return '⭐'.repeat(full) + '☆'.repeat(Math.max(0, 5 - full));
}

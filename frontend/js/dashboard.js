/* dashboard.js — loads stats, recommendations, similar users, popular courses */

(async () => {
  const user = await requireAuth();
  if (!user) return;
  setNavUser(user);

  document.getElementById('greet-name').textContent  = user.full_name.split(' ')[0];
  document.getElementById('rec-username').textContent = user.username;

  await Promise.all([loadStats(), loadHistory(user), loadRecommendations(user), loadSimilarUsers(user), loadPopular(user)]);
})();

/* ── History (Continue Learning) ───────────────────────── */
async function loadHistory(user) {
  const grid = document.getElementById('history-grid');
  try {
    const hist = await fetch(`/api/history/${user.user_id}`, { credentials: 'include' }).then(r => r.json());
    if (!hist || hist.length === 0) {
      grid.innerHTML = '<div class="empty-state" style="grid-column: 1 / -1; padding: 2rem;"><div class="icon">📚</div><p>You haven\'t rated any courses yet. Browse to get started!</p></div>';
      return;
    }
    // Show top 3 most recently rated courses
    const recent = hist.slice(0, 3);
    grid.innerHTML = recent.map(c => courseCard(c, false, true)).join('');
  } catch {
    grid.innerHTML = '<div class="empty-state" style="grid-column: 1 / -1;"><p>⚠️ Could not load history.</p></div>';
  }
}

/* ── Stats ─────────────────────────────────────────────── */
async function loadStats() {
  try {
    const s = await fetch('/api/stats', { credentials: 'include' }).then(r => r.json());
    document.getElementById('s-users').textContent        = s.total_users;
    document.getElementById('s-courses').textContent      = s.total_courses;
    document.getElementById('s-interactions').textContent = s.total_interactions;
    document.getElementById('s-avg').textContent          = (s.avg_rating || 0).toFixed(1) + '★';
  } catch { /* non-critical */ }
}

/* ── Recommendations ────────────────────────────────────── */
async function loadRecommendations(user) {
  const grid = document.getElementById('rec-grid');
  try {
    const recs = await fetch(`/api/recommend/${user.user_id}?top_n=9`, { credentials: 'include' }).then(r => r.json());
    if (!recs.length) {
      grid.innerHTML = '<div class="empty-state"><div class="icon">🤔</div><p>Rate some courses to get personalised recommendations!</p></div>';
      return;
    }
    grid.innerHTML = recs.map(c => courseCard(c, true)).join('');
  } catch {
    grid.innerHTML = '<div class="empty-state"><div class="icon">⚠️</div><p>Could not load recommendations.</p></div>';
  }
}

/* ── Similar Users ──────────────────────────────────────── */
async function loadSimilarUsers(user) {
  const panel = document.getElementById('similar-grid');
  try {
    const users = await fetch(`/api/similar/${user.user_id}?top_k=5`, { credentials: 'include' }).then(r => r.json());
    if (!users.length) {
      panel.innerHTML = '<div class="empty-state"><div class="icon">👥</div><p>No similar users found yet.</p></div>';
      return;
    }
    panel.innerHTML = users.map(u => `
      <div class="similar-user">
        <div class="avatar" style="background:${u.avatar_color||'#6366f1'};width:38px;height:38px;font-size:0.9rem">
          ${u.full_name[0].toUpperCase()}
        </div>
        <div>
          <div style="font-weight:600;font-size:0.9rem">${u.full_name}</div>
          <div style="font-size:0.78rem;color:var(--text-muted)">@${u.username}</div>
        </div>
        <div style="margin-left:auto;text-align:right">
          <div class="sim-score">${(u.similarity * 100).toFixed(0)}%</div>
          <div class="sim-bar-track" style="margin-top:4px">
            <div class="sim-bar-fill" style="width:${Math.max(4, u.similarity * 100)}%"></div>
          </div>
        </div>
      </div>
    `).join('');
  } catch {
    panel.innerHTML = '<div class="empty-state"><p>⚠️ Could not load similar users.</p></div>';
  }
}

/* ── Popular ────────────────────────────────────────────── */
async function loadPopular(user) {
  const grid = document.getElementById('popular-grid');
  try {
    const courses = await fetch('/api/popular?top_n=8', { credentials: 'include' }).then(r => r.json());
    grid.innerHTML = courses.map(c => courseCard(c, false)).join('');
  } catch {
    grid.innerHTML = '<div class="empty-state"><p>⚠️ Could not load popular courses.</p></div>';
  }
}

/* ── Course Card ────────────────────────────────────────── */
function courseCard(c, showPredicted, isHistory = false) {
  const diff = c.difficulty || 'Beginner';
  const diffMap = { Beginner:'badge-beginner', Intermediate:'badge-intermediate', Advanced:'badge-advanced' };
  return `
    <div class="course-card" onclick="location.href='/browse?course_id=${c.id || c.course_id}'">
      ${showPredicted && c.predicted_rating ? `<div class="predicted-score">🎯 Predicted: ${c.predicted_rating}</div>` : ''}
      ${isHistory && c.rating ? `<div class="predicted-score" style="background:var(--success)">✅ You Rated: ${c.rating}★</div>` : ''}
      <span class="course-emoji">${c.emoji || '📘'}</span>
      <div class="course-name">${c.name}</div>
      <div class="course-desc">${c.description || ''}</div>
      <div class="course-meta">
        <span class="badge badge-category">${c.category}</span>
        <span class="badge ${diffMap[diff]||'badge-category'}">${diff}</span>
        <span class="badge" style="background:rgba(255,255,255,0.06);color:var(--text-muted)">⏱ ${c.duration_hours}h</span>
      </div>
      <div class="course-footer">
        <div class="course-rating">
          <span class="star">⭐</span>
          <span>${c.avg_rating || '—'}</span>
          <span style="color:var(--text-muted);font-size:0.75rem">(${c.rating_count||0})</span>
        </div>
        <div class="course-instructor">${c.instructor || ''}</div>
      </div>
    </div>`;
}

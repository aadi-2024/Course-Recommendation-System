/* browse.js — course listing, category filter, search, and rating modal */

let allCourses   = [];
let myRatings    = {};   // { course_id: rating }
let currentCourse = null;
let selectedStar  = 0;
let currentUser   = null;

(async () => {
  currentUser = await requireAuth();
  if (!currentUser) return;
  setNavUser(currentUser);
  await Promise.all([loadCourses(), loadMyRatings()]);
})();

/* ── Data Loading ────────────────────────────────────────── */
async function loadCourses() {
  const [res, recRes] = await Promise.all([
    fetch('/api/courses', { credentials: 'include' }),
    fetch(`/api/recommend/${currentUser.user_id}?top_n=200`, { credentials: 'include' }).catch(() => ({ ok: false }))
  ]);
  
  allCourses = await res.json();
  
  if (recRes.ok) {
    const recs = await recRes.json();
    const recMap = {};
    recs.forEach(r => { recMap[r.course_id] = r.predicted_rating; });
    
    // Inject predicted ratings into allCourses for sorting
    allCourses.forEach(c => {
      c.predicted_rating = recMap[c.id] || 0;
    });
    
    // Sort so highly recommended courses are at the top of the Browse page
    allCourses.sort((a, b) => b.predicted_rating - a.predicted_rating || b.avg_rating - a.avg_rating);
  }

  buildCategoryTabs();
  renderCourses(allCourses);
  document.getElementById('search-input').addEventListener('input', applyFilters);

  // Auto-open modal if course_id is in URL
  const urlParams = new URLSearchParams(window.location.search);
  const courseId = urlParams.get('course_id');
  if (courseId) {
    setTimeout(() => openModal(parseInt(courseId)), 200);
    window.history.replaceState({}, document.title, "/browse");
  }
}

async function loadMyRatings() {
  if (!currentUser) return;
  const hist = await fetch(`/api/history/${currentUser.user_id}`, { credentials: 'include' }).then(r => r.json());
  myRatings  = Object.fromEntries(hist.map(h => [h.course_id, h.rating]));
  renderCourses(allCourses); // re-render with rating badges
}

/* ── Category Tabs ───────────────────────────────────────── */
function buildCategoryTabs() {
  const cats   = ['All', ...new Set(allCourses.map(c => c.category))].sort((a, b) => a === 'All' ? -1 : a.localeCompare(b));
  const tabDiv = document.getElementById('category-tabs');
  tabDiv.innerHTML = cats.map(cat =>
    `<button class="tab-btn ${cat==='All'?'active':''}" data-cat="${cat}" onclick="filterByCategory(this,'${cat}')">${cat}</button>`
  ).join('');
}

let activeCategory = 'All';
function filterByCategory(el, cat) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
  activeCategory = cat;
  applyFilters();
}

function applyFilters() {
  const q = document.getElementById('search-input').value.toLowerCase();
  let filtered = allCourses;
  if (activeCategory !== 'All') filtered = filtered.filter(c => c.category === activeCategory);
  if (q) filtered = filtered.filter(c =>
    c.name.toLowerCase().includes(q) ||
    c.category.toLowerCase().includes(q) ||
    (c.instructor || '').toLowerCase().includes(q)
  );
  renderCourses(filtered);
}

/* ── Render Grid ─────────────────────────────────────────── */
function renderCourses(courses) {
  const grid = document.getElementById('course-grid');
  if (!courses.length) {
    grid.innerHTML = '<div class="empty-state"><div class="icon">🔍</div><p>No courses match your filter.</p></div>';
    return;
  }
  const diffMap = { Beginner:'badge-beginner', Intermediate:'badge-intermediate', Advanced:'badge-advanced' };
  grid.innerHTML = courses.map(c => {
    const rated = myRatings[c.id];
    
    // Determine the badge to show (Rated > Predicted)
    let topBadge = '';
    if (rated) {
       topBadge = `<div class="predicted-score" style="background:var(--success)">✅ Rated ${rated}★</div>`;
    } else if (c.predicted_rating && c.predicted_rating > 0) {
       topBadge = `<div class="predicted-score">🎯 Predicted: ${c.predicted_rating}</div>`;
    }

    return `
      <div class="course-card" onclick="openModal(${c.id})">
        ${topBadge}
        <span class="course-emoji">${c.emoji || '📘'}</span>
        <div class="course-name">${c.name}</div>
        <div class="course-desc">${c.description || ''}</div>
        <div class="course-meta">
          <span class="badge badge-category">${c.category}</span>
          <span class="badge ${diffMap[c.difficulty]||'badge-category'}">${c.difficulty}</span>
          <span class="badge" style="background:rgba(255,255,255,0.06);color:var(--text-muted)">⏱ ${c.duration_hours}h</span>
        </div>
        <div class="course-footer">
          <div class="course-rating">
            <span class="star">⭐</span>
            <span>${c.avg_rating || '—'}</span>
            <span style="color:var(--text-muted);font-size:0.75rem">(${c.rating_count||0})</span>
          </div>
          <div class="course-instructor" style="font-size:0.76rem">${c.instructor || ''}</div>
        </div>
      </div>`;
  }).join('');
}

/* ── Modal ───────────────────────────────────────────────── */
function openModal(courseId) {
  const c = allCourses.find(x => x.id === courseId);
  if (!c) return;
  currentCourse = c;
  selectedStar  = myRatings[c.id] || 0;

  document.getElementById('modal-emoji').textContent       = c.emoji || '📘';
  document.getElementById('modal-title').textContent       = c.name;
  document.getElementById('modal-cat').textContent         = `${c.category} · ${c.difficulty}`;
  document.getElementById('modal-desc').textContent        = c.description || '';
  document.getElementById('modal-instructor').textContent  = c.instructor || '—';
  document.getElementById('modal-duration').textContent    = c.duration_hours;
  document.getElementById('modal-diff').textContent        = c.difficulty;

  // Render external links
  const linksContainer = document.getElementById('modal-links-container');
  let linksHtml = '';
  if (c.youtube_link) {
      linksHtml += `<a href="${c.youtube_link}" target="_blank" class="resource-link">📺 YouTube Tutorials / Reviews ↗</a>`;
  }
  if (c.docs_link) {
      linksHtml += `<a href="${c.docs_link}" target="_blank" class="resource-link">📄 Official Documentation ↗</a>`;
  }
  if (!linksHtml) {
      linksHtml = '<p style="font-size:0.8125rem; color:var(--text-muted)">No external links available.</p>';
  }
  linksContainer.innerHTML = linksHtml;

  const existing = myRatings[c.id];
  document.getElementById('modal-existing').textContent = existing
    ? `You previously rated this course ${existing}★`
    : '';

  buildStars(selectedStar);

  const bd = document.getElementById('modal-backdrop');
  bd.style.display = 'flex';
  setTimeout(() => { bd.style.opacity = 1; }, 10);
}

function closeModal() {
  const bd = document.getElementById('modal-backdrop');
  bd.style.display = 'none';
  currentCourse = null;
  selectedStar  = 0;
}

function buildStars(active) {
  const container = document.getElementById('modal-stars');
  const labels = ['', 'Poor', 'Fair', 'Good', 'Great', 'Excellent'];
  container.innerHTML = [1,2,3,4,5].map(n =>
    `<button class="star-btn ${n <= active ? 'active' : ''}" onclick="selectStar(${n})" aria-label="${n} star">⭐</button>`
  ).join('');
  document.getElementById('modal-rating-label').textContent =
    active ? `${active} — ${labels[active]}` : 'Click a star to rate';
}

function selectStar(n) {
  selectedStar = n;
  buildStars(n);
}

async function submitRating() {
  if (!currentCourse || !selectedStar) {
    showToast('Please select a star rating first.', 'error');
    return;
  }
  const btn = document.getElementById('modal-submit');
  btn.disabled = true; btn.textContent = 'Saving…';

  try {
    const res = await fetch('/api/rate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ course_id: currentCourse.id, rating: selectedStar }),
      credentials: 'include',
    });
    if (res.ok) {
      myRatings[currentCourse.id] = selectedStar;
      showToast(`Rated "${currentCourse.name}" ${selectedStar}★ — recommendations updated!`);
      closeModal();
      renderCourses(allCourses.filter(c => activeCategory === 'All' || c.category === activeCategory));
    } else {
      const d = await res.json();
      showToast(d.error || 'Failed to save rating.', 'error');
    }
  } catch {
    showToast('Network error. Is Flask running?', 'error');
  } finally {
    btn.disabled = false; btn.textContent = 'Submit Rating';
  }
}

// Close modal on backdrop click
document.getElementById('modal-backdrop').addEventListener('click', (e) => {
  if (e.target === document.getElementById('modal-backdrop')) closeModal();
});

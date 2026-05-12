/* profile.js — loads user profile card, personal stats, and rating history */

let userSkills = [];
const availableSkills = [
  "HTML", "CSS", "JavaScript", "React", "Next.js", "Vue.js", "Angular", "TypeScript", 
  "Node.js", "Express", "Python", "Django", "Java", "Spring Boot", "C#", ".NET",
  "SQL", "MongoDB", "Data Analysis", "Machine Learning", "Deep Learning", "Data Engineering",
  "Docker", "Kubernetes", "AWS", "Terraform", "CI/CD",
  "iOS", "Swift", "Android", "Kotlin", "React Native", "Flutter",
  "Cybersecurity", "Ethical Hacking"
];

(async () => {
  const user = await requireAuth();
  if (!user) return;
  setNavUser(user);
  await Promise.all([renderProfileCard(user), loadHistory(user), loadSkills()]);
})();

/* ── Skills & Preferences ────────────────────────────────── */
async function loadSkills() {
  try {
    const res = await fetch('/api/skills', { credentials: 'include' });
    if (res.ok) {
      userSkills = await res.json();
      renderSkills();
    }
  } catch {
    document.getElementById('skills-container').innerHTML = '<p class="text-danger">Failed to load skills.</p>';
  }
}

function renderSkills() {
  const container = document.getElementById('skills-container');
  container.innerHTML = availableSkills.map(skill => {
    const selected = userSkills.includes(skill) ? 'selected' : '';
    return `<div class="skill-tag ${selected}" onclick="toggleSkill('${skill}', this)">${skill}</div>`;
  }).join('');
}

function toggleSkill(skill, element) {
  if (userSkills.includes(skill)) {
    userSkills = userSkills.filter(s => s !== skill);
    element.classList.remove('selected');
  } else {
    userSkills.push(skill);
    element.classList.add('selected');
  }
}

async function saveSkills() {
  const btn = document.getElementById('save-skills-btn');
  btn.disabled = true; btn.textContent = 'Saving...';
  try {
    const res = await fetch('/api/skills', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ skills: userSkills }),
      credentials: 'include'
    });
    if (res.ok) {
      showToast('Skills updated! Recommendations instantly recalculated.');
    } else {
      showToast('Failed to save skills', 'error');
    }
  } catch {
    showToast('Network error', 'error');
  } finally {
    btn.disabled = false; btn.textContent = 'Save Preferences';
  }
}

/* ── Profile Card ────────────────────────────────────────── */
function renderProfileCard(user) {
  document.getElementById('profile-header').innerHTML = `
    <div class="profile-avatar" style="background-color: ${user.avatar_color || '#6366f1'}">
      ${user.full_name[0].toUpperCase()}
    </div>
    <div class="profile-info">
      <h2>${user.full_name}</h2>
      <p>@${user.username} • Joined ${new Date(user.created_at).toLocaleDateString()}</p>
    </div>
  `;
  
  // Populate the edit form
  document.getElementById('edit-fullname').value = user.full_name || '';
  document.getElementById('edit-email').value = user.email || '';
}

document.getElementById('edit-profile-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const btn = document.getElementById('save-profile-btn');
  const fullName = document.getElementById('edit-fullname').value.trim();
  const email = document.getElementById('edit-email').value.trim();

  btn.disabled = true; btn.textContent = 'Saving...';
  try {
    const res = await fetch('/api/update_profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ full_name: fullName, email: email }),
      credentials: 'include'
    });
    if (res.ok) {
      showToast('Profile updated successfully!');
      // Update UI elements
      const updatedUser = await res.json();
      renderProfileCard(updatedUser);
      setNavUser(updatedUser);
    } else {
      const data = await res.json();
      showToast(data.error || 'Failed to update profile.', 'error');
    }
  } catch {
    showToast('Network error', 'error');
  } finally {
    btn.disabled = false; btn.textContent = 'Save Changes';
  }
});

/* ── Rating History ──────────────────────────────────────── */
async function loadHistory(user) {
  const container = document.getElementById('history-container');
  const statsDiv  = document.getElementById('profile-stats');

  try {
    const hist = await fetch(`/api/history/${user.user_id}`, { credentials: 'include' }).then(r => r.json());

    if (!hist.length) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="icon">📚</div>
          <p>You haven't rated any courses yet.<br>
          <a href="/browse" style="color:var(--primary);text-decoration:none;font-weight:600">Browse courses →</a></p>
        </div>`;
      return;
    }

    // Compute stats
    const total    = hist.length;
    const avgRating = (hist.reduce((s, h) => s + h.rating, 0) / total).toFixed(1);
    const categories = [...new Set(hist.map(h => h.category))].length;
    const topCat   = Object.entries(
      hist.reduce((acc, h) => { acc[h.category] = (acc[h.category] || 0) + 1; return acc; }, {})
    ).sort((a, b) => b[1] - a[1])[0];

    statsDiv.innerHTML = `
      <div class="stat-card"><div class="stat-value">${total}</div><div class="stat-label">Courses Rated</div></div>
      <div class="stat-card"><div class="stat-value">${avgRating}★</div><div class="stat-label">Avg Rating</div></div>
      <div class="stat-card"><div class="stat-value">${categories}</div><div class="stat-label">Categories</div></div>
      <div class="stat-card"><div class="stat-value" style="font-size:1rem">${topCat?.[0]||'—'}</div><div class="stat-label">Top Category</div></div>
    `;

    // Difficulty badge colours
    const diffMap = { Beginner:'badge-beginner', Intermediate:'badge-intermediate', Advanced:'badge-advanced' };

    container.innerHTML = `
      <table class="data-table">
        <thead>
          <tr>
            <th>Course</th>
            <th>Category</th>
            <th>Difficulty</th>
            <th>Duration</th>
            <th>Your Rating</th>
            <th>Rated On</th>
          </tr>
        </thead>
        <tbody>
          ${hist.map(h => `
            <tr>
              <td>
                <div style="display:flex;align-items:center;gap:10px">
                  <span style="font-size:1.3rem">${h.emoji||'📘'}</span>
                  <div>
                    <div style="font-weight:600;font-size:0.88rem">${h.name}</div>
                    <div style="font-size:0.75rem;color:var(--text-muted)">${h.instructor||''}</div>
                  </div>
                </div>
              </td>
              <td><span class="badge badge-category">${h.category}</span></td>
              <td><span class="badge ${diffMap[h.difficulty]||'badge-category'}">${h.difficulty}</span></td>
              <td style="color:var(--text-muted)">${h.duration_hours}h</td>
              <td>
                <span style="color:#fbbf24;font-size:0.9rem">${'★'.repeat(Math.round(h.rating))}${'☆'.repeat(5-Math.round(h.rating))}</span>
                <span style="margin-left:4px;font-size:0.8rem;color:var(--text-secondary)">${h.rating}</span>
              </td>
              <td style="color:var(--text-muted);font-size:0.82rem">
                ${new Date(h.timestamp).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})}
              </td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
  } catch {
    container.innerHTML = '<div class="empty-state"><div class="icon">⚠️</div><p>Could not load history.</p></div>';
  }
}

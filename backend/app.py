"""
app.py — Flask application: serves frontend pages + REST API
"""
import os
import sys
from flask import Flask, request, jsonify, session, send_from_directory
try:
    from flask_cors import CORS
except ImportError:
    from flask.ext.cors import CORS

# Ensure backend modules resolve correctly
sys.path.insert(0, os.path.dirname(__file__))

from database  import get_db_connection, hash_password, init_db
from preprocess import get_interaction_stats
from similarity import get_similar_users, invalidate_cache
from recommender import get_recommendations, get_popular_courses

# ── App Setup ────────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.dirname(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, 'frontend')

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
app.secret_key = 'recsys-secret-2024'
CORS(app, supports_credentials=True)

# ── Page Routes ──────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route('/dashboard')
def dashboard():
    return send_from_directory(FRONTEND_DIR, 'dashboard.html')

@app.route('/browse')
def browse():
    return send_from_directory(FRONTEND_DIR, 'browse.html')

@app.route('/profile')
def profile():
    return send_from_directory(FRONTEND_DIR, 'profile.html')

# ── Auth API ─────────────────────────────────────────────────────────────────
@app.route('/api/login', methods=['POST'])
def login():
    data     = request.get_json()
    username = (data.get('username') or '').strip().lower()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Username and password are required.'}), 400

    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ? AND password = ?",
        (username, hash_password(password))
    ).fetchone()
    conn.close()

    if not user:
        return jsonify({'error': 'Invalid credentials.'}), 401

    session['user_id']   = user['id']
    session['username']  = user['username']
    session['full_name'] = user['full_name']

    return jsonify({
        'message':    'Login successful',
        'user_id':    user['id'],
        'username':   user['username'],
        'full_name':  user['full_name'],
        'avatar_color': user['avatar_color'],
    })

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = (data.get('username') or '').strip().lower()
    password = data.get('password', '')
    full_name = data.get('full_name', '').strip()

    if not username or not password or not full_name:
        return jsonify({'error': 'Username, password, and full name are required.'}), 400

    conn = get_db_connection()
    
    # Check if username exists
    existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    if existing:
        conn.close()
        return jsonify({'error': 'Username already exists.'}), 409
        
    import random
    colors = ['#EF4444', '#F59E0B', '#10B981', '#3B82F6', '#6366F1', '#8B5CF6', '#EC4899']
    avatar_color = random.choice(colors)

    cursor = conn.execute(
        "INSERT INTO users (username, password, full_name, email, avatar_color) VALUES (?, ?, ?, ?, ?)",
        (username, hash_password(password), full_name, f"{username}@example.com", avatar_color)
    )
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()

    session['user_id']   = user_id
    session['username']  = username
    session['full_name'] = full_name

    return jsonify({
        'message': 'Registration successful',
        'user_id': user_id,
        'username': username,
        'full_name': full_name,
        'avatar_color': avatar_color
    }), 201


@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out'})


@app.route('/api/me')
def me():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    conn  = get_db_connection()
    user  = conn.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    conn.close()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    import json
    return jsonify({
        'user_id':    user['id'],
        'username':   user['username'],
        'full_name':  user['full_name'],
        'email':      user['email'],
        'avatar_color': user['avatar_color'],
        'skills':     json.loads(user['skills'] or '[]'),
        'created_at': user['created_at'],
    })

@app.route('/api/skills', methods=['GET', 'POST'])
def handle_skills():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    import json
    conn = get_db_connection()
    user_id = session['user_id']

    if request.method == 'GET':
        user = conn.execute("SELECT skills FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return jsonify(json.loads(user['skills'] or '[]'))
    
    # POST
    data = request.get_json()
    skills = data.get('skills', [])
    if not isinstance(skills, list):
        conn.close()
        return jsonify({'error': 'Skills must be a list'}), 400
    
    conn.execute("UPDATE users SET skills = ? WHERE id = ?", (json.dumps(skills), user_id))
    conn.commit()
    conn.close()
    
    # Clear cache because hybrid recommendations will change
    invalidate_cache()
    return jsonify({'message': 'Skills updated successfully'})

@app.route('/api/update_profile', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
        
    data = request.get_json()
    full_name = data.get('full_name', '').strip()
    email = data.get('email', '').strip()
    
    if not full_name or not email:
        return jsonify({'error': 'Full name and email are required'}), 400
        
    user_id = session['user_id']
    conn = get_db_connection()
    conn.execute("UPDATE users SET full_name = ?, email = ? WHERE id = ?", (full_name, email, user_id))
    conn.commit()
    
    # Fetch updated user to return
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    
    # Update session
    session['full_name'] = user['full_name']
    
    import json
    return jsonify({
        'user_id':    user['id'],
        'username':   user['username'],
        'full_name':  user['full_name'],
        'email':      user['email'],
        'avatar_color': user['avatar_color'],
        'skills':     json.loads(user['skills'] or '[]'),
        'created_at': user['created_at'],
    })

# ── Courses API ───────────────────────────────────────────────────────────────
@app.route('/api/courses')
def courses():
    conn  = get_db_connection()
    rows  = conn.execute("SELECT * FROM courses ORDER BY category, name").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/api/courses/<int:course_id>')
def course_detail(course_id):
    conn = get_db_connection()
    row  = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({'error': 'Course not found'}), 404
    return jsonify(dict(row))

# ── Recommendations API ───────────────────────────────────────────────────────
@app.route('/api/recommend/<int:user_id>')
def recommend(user_id):
    top_n = int(request.args.get('top_n', 8))
    top_k = int(request.args.get('top_k', 5))
    recs  = get_recommendations(user_id, top_n=top_n, top_k=top_k)
    return jsonify(recs)


@app.route('/api/popular')
def popular():
    user_id = session.get('user_id')
    top_n   = int(request.args.get('top_n', 8))
    recs    = get_popular_courses(top_n=top_n, exclude_user_id=user_id)
    return jsonify(recs)

# ── Similar Users API ─────────────────────────────────────────────────────────
@app.route('/api/similar/<int:user_id>')
def similar(user_id):
    top_k   = int(request.args.get('top_k', 5))
    neighbours = get_similar_users(user_id, top_k=top_k)
    conn    = get_db_connection()
    result  = []
    for uid, score in neighbours:
        u = conn.execute("SELECT id,username,full_name,avatar_color FROM users WHERE id=?", (uid,)).fetchone()
        if u:
            result.append({**dict(u), 'similarity': score})
    conn.close()
    return jsonify(result)

# ── Ratings API ───────────────────────────────────────────────────────────────
@app.route('/api/rate', methods=['POST'])
def rate():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    data      = request.get_json()
    course_id = data.get('course_id')
    rating    = data.get('rating')

    if course_id is None or rating is None:
        return jsonify({'error': 'course_id and rating are required'}), 400
    if not (1.0 <= float(rating) <= 5.0):
        return jsonify({'error': 'Rating must be between 1 and 5'}), 400

    user_id = session['user_id']
    conn    = get_db_connection()
    conn.execute(
        "INSERT INTO interactions (user_id, course_id, rating) VALUES (?,?,?) "
        "ON CONFLICT(user_id, course_id) DO UPDATE SET rating=excluded.rating, timestamp=CURRENT_TIMESTAMP",
        (user_id, course_id, float(rating))
    )
    # Update course aggregate stats
    conn.execute('''
        UPDATE courses SET
            avg_rating   = (SELECT ROUND(AVG(rating),1) FROM interactions WHERE course_id = ?),
            rating_count = (SELECT COUNT(*)             FROM interactions WHERE course_id = ?)
        WHERE id = ?
    ''', (course_id, course_id, course_id))
    conn.commit()
    conn.close()

    invalidate_cache()   # Force similarity recomputation on next request
    return jsonify({'message': 'Rating saved', 'course_id': course_id, 'rating': rating})


@app.route('/api/history/<int:user_id>')
def history(user_id):
    conn = get_db_connection()
    rows = conn.execute('''
        SELECT i.course_id, i.rating, i.timestamp,
               c.name, c.category, c.difficulty, c.emoji, c.instructor, c.duration_hours,
               c.youtube_link, c.docs_link
        FROM interactions i
        JOIN courses c ON c.id = i.course_id
        WHERE i.user_id = ?
        ORDER BY i.timestamp DESC
    ''', (user_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ── Stats API ─────────────────────────────────────────────────────────────────
@app.route('/api/stats')
def stats():
    return jsonify(get_interaction_stats())


@app.route('/api/matrix')
def matrix():
    """Return user-item matrix as JSON (rows=users, cols=courses)."""
    from preprocess import get_user_item_matrix
    m = get_user_item_matrix()
    return jsonify({
        'users':  m.index.tolist(),
        'courses': m.columns.tolist(),
        'data':   m.values.tolist(),
    })

# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    print("CourseRec server starting on http://localhost:5000")
    app.run(debug=True, port=5000)

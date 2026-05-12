"""
recommender.py — Collaborative Filtering recommendation generator
"""
import json
from similarity import compute_similarity, get_similar_users, invalidate_cache
from database import get_db_connection


def calculate_content_score(course, user_skills):
    """Calculate how well a course matches a user's skills."""
    if not user_skills:
        return 0.0
    
    course_tags = set(json.loads(course['tags'] or '[]'))
    course_cat = course['category']
    score = 0.0
    
    for skill in user_skills:
        # Exact tag match is extremely strong
        if skill in course_tags:
            score += 3.0
        # Category match is strong
        elif skill == course_cat:
            score += 2.0
        # Partial text match in name/description
        elif skill.lower() in course['name'].lower() or (course['description'] and skill.lower() in course['description'].lower()):
            score += 1.0
            
    # Normalize score (cap around 5.0)
    normalized = min(5.0, score * 1.5)
    return normalized


def get_recommendations(user_id, top_n=8, top_k=5):
    """
    Hybrid Collaborative & Content-Based Filtering.
    """
    conn = get_db_connection()
    user_row = conn.execute("SELECT skills FROM users WHERE id = ?", (user_id,)).fetchone()
    user_skills = json.loads(user_row['skills'] or '[]') if user_row else []
    
    # Load all courses for content scoring
    all_courses = conn.execute("SELECT * FROM courses").fetchall()
    conn.close()

    sim_df, matrix = compute_similarity()

    # 1. Calculate Collaborative Filtering Scores
    cf_predictions = {}
    if user_id in sim_df.index:
        user_rated = set(matrix.loc[user_id][matrix.loc[user_id] > 0].index.tolist())
        similar_users = get_similar_users(user_id, top_k=top_k)
        
        if similar_users:
            predictions = {}
            sim_sums = {}
            for neighbour_id, sim_score in similar_users:
                if sim_score <= 0: continue
                neighbour_ratings = matrix.loc[neighbour_id]
                for course_id in matrix.columns:
                    if course_id in user_rated: continue
                    rating = neighbour_ratings[course_id]
                    if rating > 0:
                        predictions[course_id] = predictions.get(course_id, 0.0) + sim_score * rating
                        sim_sums[course_id]    = sim_sums.get(course_id, 0.0)    + abs(sim_score)

            cf_predictions = {
                cid: predictions[cid] / sim_sums[cid]
                for cid in predictions if sim_sums[cid] > 0
            }
    else:
        user_rated = set()

    # 2. Hybrid Blending
    hybrid_scores = {}
    
    for course in all_courses:
        cid = course['id']
        if cid in user_rated:
            continue
            
        # Content-Based Score (0.0 to 5.0)
        cb_score = calculate_content_score(course, user_skills)
        
        # Collaborative Score
        cf_score = cf_predictions.get(cid, 0.0)
        
        # Blend: If user explicitly selected skills, weight Content heavily (75% CB / 25% CF)
        # This guarantees recommendations update when a domain is changed in profile.
        if cf_score > 0 and cb_score > 0:
            final_score = (cf_score * 0.25) + (cb_score * 0.75)
        elif cf_score > 0:
            final_score = cf_score
        elif cb_score > 0:
            final_score = cb_score + 1.0 # Boost standalone CB
        else:
            final_score = (course['avg_rating'] or 0) * 0.4 # Penalty for no relevance
            
        hybrid_scores[cid] = final_score

    # Sort by top hybrid score
    sorted_recs = sorted(hybrid_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

    results = []
    for course_id, pred_rating in sorted_recs:
        course = next((c for c in all_courses if c['id'] == course_id), None)
        if course:
            results.append({
                'course_id':      course_id,
                'name':           course['name'],
                'category':       course['category'],
                'description':    course['description'],
                'difficulty':     course['difficulty'],
                'duration_hours': course['duration_hours'],
                'instructor':     course['instructor'],
                'emoji':          course['emoji'],
                'tags':           json.loads(course['tags'] or '[]'),
                'youtube_link':   course['youtube_link'],
                'docs_link':      course['docs_link'],
                'predicted_rating': round(pred_rating, 2),
                'avg_rating':       round(course['avg_rating'] or 0, 1),
                'rating_count':     course['rating_count'] or 0,
            })
            
    # If completely empty (shouldn't happen with fallback), use popular
    if not results:
         return get_popular_courses(top_n=top_n, exclude_user_id=user_id)
         
    return results


def get_popular_courses(top_n=8, exclude_user_id=None):
    """Fallback for cold-start: return highest-rated courses the user hasn't rated."""
    conn = get_db_connection()
    exclude_ids = []
    if exclude_user_id:
        rows = conn.execute(
            "SELECT course_id FROM interactions WHERE user_id = ?", (exclude_user_id,)
        ).fetchall()
        exclude_ids = [r['course_id'] for r in rows]

    placeholders = ','.join('?' * len(exclude_ids)) if exclude_ids else '0'
    query = f"""
        SELECT * FROM courses
        WHERE id NOT IN ({placeholders})
        AND rating_count > 0
        ORDER BY avg_rating DESC, rating_count DESC
        LIMIT ?
    """
    params = exclude_ids + [top_n]
    rows   = conn.execute(query, params).fetchall()
    conn.close()

    return [{
        'course_id':      r['id'],
        'name':           r['name'],
        'category':       r['category'],
        'description':    r['description'],
        'difficulty':     r['difficulty'],
        'duration_hours': r['duration_hours'],
        'instructor':     r['instructor'],
        'emoji':          r['emoji'],
        'predicted_rating': round(r['avg_rating'] or 0, 1),
        'avg_rating':       round(r['avg_rating'] or 0, 1),
        'rating_count':     r['rating_count'] or 0,
    } for r in rows]

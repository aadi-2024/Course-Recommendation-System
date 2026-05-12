"""
preprocess.py — Build and normalize the User-Item matrix from SQLite interactions
"""
import numpy as np
import pandas as pd
from database import get_db_connection


def _query(conn, sql):
    """Execute a SQL query and return a DataFrame (pandas-version-agnostic)."""
    cursor = conn.execute(sql)
    cols = [d[0] for d in cursor.description]
    return pd.DataFrame(cursor.fetchall(), columns=cols)


def get_user_item_matrix():
    """Load interactions → pivot into User-Item Matrix (users × courses)."""
    conn = get_db_connection()
    interactions = _query(conn, "SELECT user_id, course_id, rating FROM interactions")
    all_users    = _query(conn, "SELECT id FROM users")['id'].tolist()
    all_courses  = _query(conn, "SELECT id FROM courses")['id'].tolist()
    conn.close()

    if interactions.empty:
        return pd.DataFrame(0, index=all_users, columns=all_courses)

    matrix = interactions.pivot_table(
        index='user_id', columns='course_id', values='rating', fill_value=0
    )
    # Guarantee all users and courses appear (fill unseen with 0)
    matrix = matrix.reindex(index=all_users, columns=all_courses, fill_value=0)
    return matrix


def normalize_matrix(matrix):
    """Mean-centre each user's ratings (ignoring unrated/zero entries)."""
    normalized = matrix.copy().astype(float)
    for uid in normalized.index:
        row = normalized.loc[uid]
        rated = row != 0
        if rated.sum() > 0:
            normalized.loc[uid, rated] -= row[rated].mean()
    return normalized


def get_interaction_stats():
    """Return high-level stats about the dataset."""
    conn = get_db_connection()
    stats = {
        'total_interactions': int(_query(conn, "SELECT COUNT(*) AS n FROM interactions")['n'][0]),
        'total_users':        int(_query(conn, "SELECT COUNT(*) AS n FROM users")['n'][0]),
        'total_courses':      int(_query(conn, "SELECT COUNT(*) AS n FROM courses")['n'][0]),
        'avg_rating':   round(float(_query(conn, "SELECT AVG(rating) AS a FROM interactions")['a'][0] or 0), 2),
    }
    conn.close()
    return stats


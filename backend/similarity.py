"""
similarity.py — Cosine similarity engine with in-memory caching
"""
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from preprocess import get_user_item_matrix, normalize_matrix

_sim_cache   = None
_matrix_cache = None


def compute_similarity(force_refresh=False):
    """Return (similarity_df, raw_matrix). Results are cached in memory."""
    global _sim_cache, _matrix_cache
    if _sim_cache is not None and not force_refresh:
        return _sim_cache, _matrix_cache

    matrix     = get_user_item_matrix()
    normalized = normalize_matrix(matrix)

    sim_array = cosine_similarity(normalized)
    sim_df    = pd.DataFrame(sim_array, index=matrix.index, columns=matrix.index)

    _sim_cache    = sim_df
    _matrix_cache = matrix
    return sim_df, matrix


def get_similar_users(user_id, top_k=5):
    """Return list of (user_id, similarity_score) for the top-K neighbours."""
    sim_df, _ = compute_similarity()
    if user_id not in sim_df.index:
        return []
    scores = sim_df[user_id].drop(user_id).sort_values(ascending=False).head(top_k)
    return [(int(uid), round(float(score), 4)) for uid, score in scores.items()]


def invalidate_cache():
    """Call this after a new rating is submitted to force recomputation."""
    global _sim_cache, _matrix_cache
    _sim_cache    = None
    _matrix_cache = None

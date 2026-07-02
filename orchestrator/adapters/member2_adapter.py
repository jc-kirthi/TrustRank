from __future__ import annotations
"""
Member 2: Sentence Transformer Ranker with Embeddings Caching.
This is a CPU-only offline ranker. It loads all-MiniLM-L6-v2 as a cached singleton
and caches candidate profile embeddings in memory.
"""
import logging
from typing import Dict, List, Any
import numpy as np
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

# Singletons for model and embedding cache
_model: SentenceTransformer | None = None
_embedding_cache: Dict[str, np.ndarray] = {}

def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        logger.info("Loading SentenceTransformer model 'all-MiniLM-L6-v2' on CPU...")
        # Load lightweight CPU-optimized MiniLM model
        _model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
    return _model

def _cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    dot_product = np.dot(vec1, vec2)
    norm_a = np.linalg.norm(vec1)
    norm_b = np.linalg.norm(vec2)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot_product / (norm_a * norm_b))

def _build_candidate_profile_text(candidate: Dict[str, Any]) -> str:
    title = candidate.get("title", "")
    summary = candidate.get("summary", "")
    skills = ", ".join(candidate.get("skills", []))
    
    # Extract details from experience descriptions
    raw = candidate.get("raw_record", {})
    history = raw.get("career_history", [])
    exp_descs = []
    for job in history:
        if isinstance(job, dict) and "description" in job:
            exp_descs.append(str(job["description"]))
    exp_text = " ".join(exp_descs)
    
    return f"Title: {title}. Summary: {summary}. Skills: {skills}. Experience: {exp_text}"

def _build_jd_profile_text(jd: Dict[str, Any]) -> str:
    title = jd.get("title", "")
    desc = jd.get("description", "")
    skills = ", ".join(jd.get("required_skills", []))
    return f"Role: {title}. Description: {desc}. Required Skills: {skills}"

def _get_candidate_embedding(candidate_id: str, profile_text: str, model: SentenceTransformer) -> np.ndarray:
    if candidate_id not in _embedding_cache:
        # Generate and cache embedding
        _embedding_cache[candidate_id] = model.encode(profile_text)
    return _embedding_cache[candidate_id]

# --- Existing Heuristic Helper Scores to Maintain Rank Score Compatibility ---

def _title_match_score(candidate_title: str, jd_title: str) -> float:
    """Boost candidates whose current title aligns with the target role."""
    title_lower = candidate_title.lower()
    jd_lower = jd_title.lower()
    ai_ml_tokens = {"ai", "ml", "machine learning", "data scientist", "data engineer",
                    "nlp", "deep learning", "search", "retrieval", "ranking", "llm", "research"}
    target_tokens = set(jd_lower.split())
    if any(tok in title_lower for tok in ai_ml_tokens & target_tokens):
        return 1.0
    if any(tok in title_lower for tok in ai_ml_tokens):
        return 0.6
    if any(tok in title_lower for tok in ("software engineer", "backend", "developer")):
        return 0.3
    return 0.1

def _skill_score(candidate_skills: list[str], required_skills: list[str],
                 raw_record: dict) -> float:
    required_set = set(required_skills)
    if not required_set:
        return 0.5

    candidate_skill_set = set(candidate_skills)
    overlap_count = len(required_set & candidate_skill_set)
    base_score = overlap_count / len(required_set)

    depth_bonus = 0.0
    raw_skills = raw_record.get("skills", [])
    proficiency_weights = {"expert": 0.04, "advanced": 0.02, "intermediate": 0.01, "beginner": 0.0}
    for skill_entry in raw_skills:
        if not isinstance(skill_entry, dict):
            continue
        skill_name = str(skill_entry.get("name", "")).lower()
        if skill_name in required_set:
            prof = skill_entry.get("proficiency", "beginner")
            endorsements = min(int(skill_entry.get("endorsements", 0)), 20)
            depth_bonus += proficiency_weights.get(prof, 0.0) + endorsements * 0.001
    depth_bonus = min(depth_bonus, 0.15)
    return min(base_score + depth_bonus, 1.0)

def _engagement_score(raw_record: dict) -> float:
    signals = raw_record.get("redrob_signals", {})
    score = 0.0

    if signals.get("open_to_work_flag", False):
        score += 0.3
    score += float(signals.get("recruiter_response_rate", 0.0)) * 0.2
    
    github = float(signals.get("github_activity_score", -1))
    if github >= 0:
        score += (github / 100.0) * 0.15
        
    completeness = float(signals.get("profile_completeness_score", 0.0))
    score += (completeness / 100.0) * 0.1
    
    saved = min(int(signals.get("saved_by_recruiters_30d", 0)), 10)
    score += saved * 0.01
    
    score += float(signals.get("interview_completion_rate", 0.0)) * 0.1

    return min(score, 1.0)

def _experience_score(experience_years: float, min_experience: int) -> float:
    if min_experience <= 0:
        return 0.8
    ratio = experience_years / min_experience
    if ratio < 0.5:
        return 0.1
    if ratio < 1.0:
        return 0.5 + ratio * 0.4
    if ratio <= 2.5:
        return 1.0
    return max(1.0 - (ratio - 2.5) * 0.05, 0.6)

def rank_candidates(
    jd: dict[str, object],
    candidates: list[dict[str, object]],
    top_k: int
) -> list[dict[str, object]]:
    """
    Sentence Transformer similarity search and heuristic ranking.
    Uses a two-stage pipeline to rank 100k candidates under the 5-minute CPU budget:
    Stage 1: Fast heuristic filter to select top 500 candidates.
    Stage 2: Real SentenceTransformer semantic encoding & cosine similarity on top 500.
    """
    required_skills: list[str] = list(jd.get("required_skills", []))
    min_experience: int = int(jd.get("min_experience_years", 0))
    jd_title: str = str(jd.get("title", ""))

    prefiltered_candidates = []
    for candidate in candidates:
        raw = candidate.get("raw_record", {})
        
        # Fast heuristic scores
        skill_sc = _skill_score(candidate.get("skills", []), required_skills, raw)
        exp_sc = _experience_score(float(candidate.get("experience_years", 0)), min_experience)
        title_sc = _title_match_score(str(candidate.get("title", "")), jd_title)
        engagement_sc = _engagement_score(raw)
        
        # Simple heuristic combination for pre-filtering
        fast_score = skill_sc * 0.45 + exp_sc * 0.20 + title_sc * 0.20 + engagement_sc * 0.15
        
        enriched = dict(candidate)
        enriched["fast_score"] = fast_score
        enriched["skill_sc"] = skill_sc
        enriched["exp_sc"] = exp_sc
        enriched["title_sc"] = title_sc
        enriched["engagement_sc"] = engagement_sc
        prefiltered_candidates.append(enriched)
        
    # Sort and take top 500
    prefiltered_candidates.sort(key=lambda c: c["fast_score"], reverse=True)
    top_subset = prefiltered_candidates[:500]

    model = _get_model()
    jd_text = _build_jd_profile_text(jd)
    jd_embedding = model.encode(jd_text)

    scored: list[dict[str, object]] = []
    for candidate in top_subset:
        candidate_id = candidate.get("candidate_id", "UNKNOWN")
        cand_text = _build_candidate_profile_text(candidate)
        cand_embedding = _get_candidate_embedding(candidate_id, cand_text, model)
        
        # Real cosine semantic similarity score
        semantic_score = round(_cosine_similarity(jd_embedding, cand_embedding), 4)

        # Standard rank_score (same components as original Member 2)
        rank_score = round(
            candidate["skill_sc"] * 0.45 + candidate["exp_sc"] * 0.20 + candidate["title_sc"] * 0.20 + candidate["engagement_sc"] * 0.15, 4
        )

        enriched = dict(candidate)
        enriched["semantic_score"] = semantic_score
        enriched["rank_score"] = rank_score
        scored.append(enriched)

    # Sort descending by rank_score first, then semantic_score
    return sorted(
        scored,
        key=lambda c: (c["rank_score"], c["semantic_score"], c["experience_years"], c["candidate_id"]),
        reverse=True,
    )[:top_k]

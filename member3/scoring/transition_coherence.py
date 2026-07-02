"""
Transition Coherence Scorer.
Evaluates career transition risks and path coherence.
Detects job-hopping or "cliff jumping" (quitting before 1 year) and computes career continuity
using semantic similarity of consecutive job roles.
"""
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

from member3.config import TRANSITION_COHERENCE_CONFIG
from member3.utils import parse_date, compute_similarity

logger = logging.getLogger(__name__)

class TransitionCoherenceScorer:
    """
    Computes a score from 0 to 100 based on job transition patterns and role stability.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or TRANSITION_COHERENCE_CONFIG
        self.max_cliff_jumps = self.config.get("max_cliff_jumps", 2)
        self.cliff_penalty = self.config.get("cliff_jump_penalty", 15)
        self.similarity_threshold = self.config.get("semantic_similarity_threshold", 0.25)

    def calculate_score(self, candidate: Dict[str, Any], evaluation_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Calculates the career transition coherence and stability score.
        Returns:
            Dict containing:
                "transition_coherence_score": float
                "cliff_jumps_count": int
                "average_transition_similarity": float
                "stability_notes": List[str]
        """
        if evaluation_date is None:
            evaluation_date = datetime.now()

        experiences: List[Dict[str, Any]] = candidate.get("experience", [])
        if not experiences or len(experiences) <= 1:
            return {
                "transition_coherence_score": 100.0,
                "cliff_jumps_count": 0,
                "average_transition_similarity": 1.0,
                "stability_notes": ["Insufficient transition history to evaluate."]
            }

        # Parse jobs chronologically
        parsed_jobs = []
        for job in experiences:
            start_raw = job.get("start_date")
            end_raw = job.get("end_date")
            start_dt = parse_date(start_raw, default_present=evaluation_date)
            end_dt = parse_date(end_raw, default_present=evaluation_date)
            
            if start_dt and end_dt:
                duration_days = (end_dt - start_dt).days
                parsed_jobs.append({
                    "company": job.get("company", "Unknown"),
                    "title": job.get("title", "Developer"),
                    "desc": job.get("description", ""),
                    "duration_days": duration_days,
                    "is_intern": "intern" in job.get("title", "").lower()
                })

        parsed_jobs.sort(key=lambda x: x["duration_days"])  # Sort or keep chronological? Chronological is better!
        
        # Chronological sort
        parsed_jobs = []
        for job in experiences:
            start_raw = job.get("start_date")
            end_raw = job.get("end_date")
            start_dt = parse_date(start_raw, default_present=evaluation_date)
            end_dt = parse_date(end_raw, default_present=evaluation_date)
            if start_dt and end_dt:
                parsed_jobs.append({
                    "company": job.get("company", "Unknown"),
                    "title": job.get("title", "Developer"),
                    "desc": job.get("description", ""),
                    "start": start_dt,
                    "duration_days": (end_dt - start_dt).days,
                    "is_intern": "intern" in job.get("title", "").lower()
                })
        parsed_jobs.sort(key=lambda x: x["start"])

        # 1. Detect Cliff Jumps (duration < 365 days, excluding internships)
        cliff_jumps = 0
        cliff_job_details = []
        for job in parsed_jobs:
            if not job["is_intern"] and job["duration_days"] < 365:
                cliff_jumps += 1
                cliff_job_details.append(job["company"])

        # 2. Check Transition Coherence (similarity between consecutive role descriptions/titles)
        transition_similarities = []
        for i in range(len(parsed_jobs) - 1):
            title1 = parsed_jobs[i]["title"]
            title2 = parsed_jobs[i+1]["title"]
            desc1 = parsed_jobs[i]["desc"]
            desc2 = parsed_jobs[i+1]["desc"]
            
            # Compute similarity on combined title and description
            text1 = f"{title1} {desc1}"
            text2 = f"{title2} {desc2}"
            sim = compute_similarity(text1, text2)
            transition_similarities.append(sim)

        avg_similarity = sum(transition_similarities) / len(transition_similarities) if transition_similarities else 1.0

        # Calculate scores
        # Start with 100
        coherence_score = 100.0
        stability_notes = []

        # Cliff jump penalty
        if cliff_jumps > self.max_cliff_jumps:
            excess = cliff_jumps - self.max_cliff_jumps
            coherence_score -= excess * self.cliff_penalty
            stability_notes.append(f"Flagged for job hopping: left {cliff_jumps} jobs before completing 1 year.")
        elif cliff_jumps > 0:
            stability_notes.append(f"Minor stability notice: left {cliff_jumps} job(s) in less than a year.")

        # Coherence score modifier
        # If average semantic similarity is very low, it indicates highly disconnected career paths (e.g. chef -> coder)
        if avg_similarity < self.similarity_threshold:
            # Deduct points for low coherence
            coherence_score -= 15.0
            stability_notes.append(f"Low role continuity (average similarity: {avg_similarity:.1%}); career path shows highly divergent pivots.")
        else:
            stability_notes.append("Good career path coherence; transitions maintain standard domain boundaries.")

        final_score = round(max(0.0, min(100.0, coherence_score)), 1)

        return {
            "transition_coherence_score": final_score,
            "cliff_jumps_count": cliff_jumps,
            "average_transition_similarity": round(avg_similarity, 3),
            "stability_notes": stability_notes
        }

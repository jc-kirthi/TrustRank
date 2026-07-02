"""
Skill Decay and Recency Scorer.
Evaluates the recency of candidate skills by calculating the elapsed time since they were
last used in projects or work experience. Penalizes decayed skills that haven't been used in years.
"""
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

from member3.utils import parse_date

logger = logging.getLogger(__name__)

class SkillRecencyScorer:
    """
    Computes a score from 0 to 100 representing how fresh and actively maintained the candidate's skills are.
    """
    def __init__(self):
        pass

    def calculate_score(self, candidate: Dict[str, Any], evaluation_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Calculates the skill recency score.
        Returns:
            Dict containing:
                "skill_recency_score": float
                "recent_skills": List[str]
                "decayed_skills": List[str]
        """
        if evaluation_date is None:
            evaluation_date = datetime.now()

        skills: List[str] = candidate.get("skills", [])
        if not skills:
            return {
                "skill_recency_score": 0.0,
                "recent_skills": [],
                "decayed_skills": []
            }

        experiences: List[Dict[str, Any]] = candidate.get("experience", [])
        projects: List[Dict[str, Any]] = candidate.get("projects", [])

        recent_skills = []
        decayed_skills = []
        total_recency_factor_sum = 0.0

        for skill in skills:
            skill_lower = skill.lower()
            last_used_date = None

            # Check experiences for matches
            for exp in experiences:
                desc = exp.get("description", "").lower()
                title = exp.get("title", "").lower()
                
                if skill_lower in desc or skill_lower in title:
                    end_raw = exp.get("end_date")
                    end_dt = parse_date(end_raw, default_present=evaluation_date)
                    if end_dt:
                        if last_used_date is None or end_dt > last_used_date:
                            last_used_date = end_dt

            # Check projects for matches
            for proj in projects:
                desc = proj.get("description", "").lower()
                title = proj.get("title", "").lower()
                techs = [t.lower() for t in proj.get("technologies", [])]
                
                if skill_lower in desc or skill_lower in title or skill_lower in techs:
                    # Projects are usually current or recent; we can look at experience dates if linked,
                    # or assume project was completed at experience end date or evaluation date if no date.
                    # If project has a date, parse it.
                    proj_date = proj.get("start_date") or proj.get("end_date")
                    proj_dt = parse_date(proj_date, default_present=evaluation_date) if proj_date else evaluation_date
                    if proj_dt:
                        if last_used_date is None or proj_dt > last_used_date:
                            last_used_date = proj_dt

            # Calculate recency factor
            if last_used_date is None:
                # Skill has no evidence -> decayed/unreferenced
                recency_factor = 0.3  # Penalized baseline
                decayed_skills.append(skill)
            else:
                elapsed_years = (evaluation_date - last_used_date).days / 365.25
                if elapsed_years <= 1.0:
                    recency_factor = 1.0
                    recent_skills.append(skill)
                elif elapsed_years <= 3.0:
                    # Moderate decay: scale from 1.0 to 0.7
                    recency_factor = 1.0 - (elapsed_years - 1.0) * 0.15
                else:
                    # High decay: scale from 0.7 down to 0.4
                    recency_factor = max(0.4, 0.7 - (elapsed_years - 3.0) * 0.1)
                    decayed_skills.append(skill)

            total_recency_factor_sum += recency_factor

        avg_recency = (total_recency_factor_sum / len(skills)) * 100.0

        return {
            "skill_recency_score": round(max(0.0, min(100.0, avg_recency)), 1),
            "recent_skills": recent_skills,
            "decayed_skills": decayed_skills
        }

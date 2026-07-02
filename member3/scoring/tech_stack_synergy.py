"""
Tech Stack Synergy Scorer.
Evaluates the coherence and synergy of a candidate's technological skills.
Awards points for matching standard industry paradigms (e.g., MERN stack, ML stack, DevOps)
and penalizes disjointed, padded tech lists that lack cohesion.
"""
from typing import Dict, List, Any, Set
import logging

from member3.config import TECH_STACK_SYNERGY_CONFIG

logger = logging.getLogger(__name__)

class TechStackSynergyScorer:
    """
    Computes a score from 0 to 100 reflecting how synergetic and modern the candidate's tech stack is.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or TECH_STACK_SYNERGY_CONFIG
        self.synergies = self.config.get("synergies", [])
        self.bonus_points = self.config.get("synergy_bonus", 15)
        self.max_score = self.config.get("max_synergy_score", 100)

    def calculate_score(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates the tech stack synergy score.
        Returns:
            Dict containing:
                "tech_stack_synergy_score": float
                "matched_synergies": List[List[str]]
                "synergy_bonus_applied": float
                "is_fragmented": bool
        """
        skills: List[str] = candidate.get("skills", [])
        if not skills:
            return {
                "tech_stack_synergy_score": 0.0,
                "matched_synergies": [],
                "synergy_bonus_applied": 0.0,
                "is_fragmented": False
            }

        skills_set = {s.lower() for s in skills}
        matched_synergy_groups = []
        bonus = 0.0

        for group in self.synergies:
            overlap = group.intersection(skills_set)
            # If at least 3 elements overlap, or all elements if the group has < 3 elements
            min_overlap = min(3, len(group))
            if len(overlap) >= min_overlap:
                matched_synergy_groups.append(list(overlap))
                bonus += self.bonus_points

        # Baseline score: starts at 60 (standard)
        # Add synergy bonuses
        base_score = 60.0
        score_with_bonus = base_score + bonus

        # Check for fragmentation (claims many skills but none synergize)
        # e.g., > 15 skills but 0 matched synergy groups
        is_fragmented = False
        if len(skills) > 15 and len(matched_synergy_groups) == 0:
            is_fragmented = True
            score_with_bonus -= 20.0  # Fragmentation penalty

        final_score = max(0.0, min(self.max_score, score_with_bonus))

        return {
            "tech_stack_synergy_score": round(final_score, 1),
            "matched_synergies": matched_synergy_groups,
            "synergy_bonus_applied": round(bonus, 1),
            "is_fragmented": is_fragmented
        }

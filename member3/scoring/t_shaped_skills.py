"""
T-Shaped Skills Scorer.
Evaluates if a candidate has a T-shaped profile: a broad general knowledge across domains (breadth)
and a deep expertise in at least one specific area (depth).
"""
from typing import Dict, List, Any
import logging

from member3.config import T_SHAPED_SKILLS_CONFIG

logger = logging.getLogger(__name__)

class TShapedSkillsScorer:
    """
    Computes a score from 0 to 100 based on the breadth and depth of a candidate's skill set.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or T_SHAPED_SKILLS_CONFIG
        self.domains = self.config.get("skill_domains", {})
        self.breadth_weight = self.config.get("breadth_weight", 0.4)
        self.depth_weight = self.config.get("depth_weight", 0.6)

    def calculate_score(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates the T-Shaped Skill score.
        Returns:
            Dict containing:
                "t_shaped_score": float
                "breadth_score": float
                "depth_score": float
                "primary_domain": str
                "domain_distribution": Dict[str, int]
        """
        skills: List[str] = candidate.get("skills", [])
        if not skills:
            return {
                "t_shaped_score": 0.0,
                "breadth_score": 0.0,
                "depth_score": 0.0,
                "primary_domain": "None",
                "domain_distribution": {}
            }

        # Initialize count dictionary
        domain_counts = {domain: 0 for domain in self.domains}
        unclassified_count = 0

        # Classify each skill
        for skill in skills:
            skill_lower = skill.lower()
            classified = False
            for domain_name, keywords in self.domains.items():
                if any(kw == skill_lower or kw in skill_lower for kw in keywords):
                    domain_counts[domain_name] += 1
                    classified = True
            if not classified:
                unclassified_count += 1

        # Breadth: Number of domains with at least 1 skill
        active_domains = sum(1 for count in domain_counts.values() if count > 0)
        total_domains = len(self.domains)
        breadth_score = (active_domains / total_domains) * 100.0 if total_domains > 0 else 0.0

        # Depth: Max skills in a single domain normalized
        # A depth of 4 or more skills in a single domain is considered highly expert (100% depth)
        max_depth_count = max(domain_counts.values()) if domain_counts else 0
        depth_target = 4
        depth_score = min(100.0, (max_depth_count / depth_target) * 100.0)

        # Primary Domain identification
        primary_domain = "None"
        if max_depth_count > 0:
            primary_domain = max(domain_counts, key=domain_counts.get)

        # Weighted calculation
        t_shaped_score = (breadth_score * self.breadth_weight) + (depth_score * self.depth_weight)

        return {
            "t_shaped_score": round(t_shaped_score, 1),
            "breadth_score": round(breadth_score, 1),
            "depth_score": round(depth_score, 1),
            "primary_domain": primary_domain,
            "domain_distribution": domain_counts,
            "unclassified_skills_count": unclassified_count
        }

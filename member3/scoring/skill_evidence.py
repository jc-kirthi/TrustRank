"""
Skill Evidence Scorer.
Evaluates and verifies evidence for each claimed skill across various sources:
Projects, Experience, Certifications, Achievements, Publications, Hackathons, GitHub, and Open Source.
"""
from typing import Dict, List, Any, Set
import logging

from member3.config import SKILL_EVIDENCE_CONFIG

logger = logging.getLogger(__name__)

class SkillEvidenceScorer:
    """
    Evaluates evidence for each claimed skill and calculates a cumulative evidence score from 0 to 100.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or SKILL_EVIDENCE_CONFIG
        self.weights = self.config.get("source_weights", {})
        self.min_mentions = self.config.get("min_mentions_for_depth", 2)

    def calculate_score(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates the overall skill evidence score and compiles detailed evidence breakdowns.
        Returns:
            Dict containing:
                "skill_evidence_score": float
                "evidenced_skills": List[str]  (Skills with high evidence)
                "weak_skills": List[str]       (Skills with little/no evidence)
                "details": Dict[str, Dict]     (Per-skill evidence breakdown)
        """
        claimed_skills: List[str] = candidate.get("skills", [])
        if not claimed_skills:
            return {
                "skill_evidence_score": 0.0,
                "evidenced_skills": [],
                "weak_skills": [],
                "details": {}
            }

        # Gather texts from different sources to check for evidence
        experience: List[Dict[str, Any]] = candidate.get("experience", [])
        projects: List[Dict[str, Any]] = candidate.get("projects", [])
        certifications: List[Any] = candidate.get("certifications", [])
        achievements: List[Any] = candidate.get("achievements", [])
        publications: List[Any] = candidate.get("publications", [])
        hackathons: List[Any] = candidate.get("hackathons", [])
        github: List[Any] = candidate.get("github", [])
        open_source: List[Any] = candidate.get("open_source", [])

        # Helpers to stringify sources
        exp_texts = [
            f"{e.get('title', '')} {e.get('company', '')} {e.get('description', '')}".lower()
            for e in experience
        ]
        proj_texts = [
            f"{p.get('title', '')} {p.get('description', '')}".lower()
            for p in projects
        ]
        cert_texts = [str(c).lower() for c in certifications]
        ach_texts = [str(a).lower() for a in achievements]
        pub_texts = [str(p).lower() for p in publications]
        hack_texts = [str(h).lower() for h in hackathons]
        git_texts = [str(g).lower() for g in github]
        os_texts = [str(o).lower() for o in open_source]

        skill_details = {}
        total_evidenced_score_sum = 0.0

        for skill in claimed_skills:
            skill_lower = skill.lower()
            skill_score = 0.0
            sources_found = []

            # 1. Experience Check
            exp_matches = sum(1 for text in exp_texts if skill_lower in text)
            if exp_matches > 0:
                # Reward multiple jobs using the skill sub-linearly
                weight = self.weights.get("experience", 0.8)
                skill_score += weight * (1.0 + (exp_matches - 1) * 0.3)
                sources_found.append("experience")

            # 2. Projects Check
            proj_matches = sum(1 for text in proj_texts if skill_lower in text)
            if proj_matches > 0:
                weight = self.weights.get("projects", 0.6)
                skill_score += weight * (1.0 + (proj_matches - 1) * 0.3)
                sources_found.append("projects")

            # 3. GitHub Check
            git_matches = sum(1 for text in git_texts if skill_lower in text)
            if git_matches > 0:
                skill_score += self.weights.get("github", 1.0)
                sources_found.append("github")

            # 4. Open Source Check
            os_matches = sum(1 for text in os_texts if skill_lower in text)
            if os_matches > 0:
                skill_score += self.weights.get("open_source", 1.0)
                sources_found.append("open_source")

            # 5. Certifications Check
            cert_matches = sum(1 for text in cert_texts if skill_lower in text)
            if cert_matches > 0:
                skill_score += self.weights.get("certifications", 0.4)
                sources_found.append("certifications")

            # 6. Achievements Check
            ach_matches = sum(1 for text in ach_texts if skill_lower in text)
            if ach_matches > 0:
                skill_score += self.weights.get("achievements", 0.4)
                sources_found.append("achievements")

            # 7. Publications Check
            pub_matches = sum(1 for text in pub_texts if skill_lower in text)
            if pub_matches > 0:
                skill_score += self.weights.get("publications", 0.9)
                sources_found.append("publications")

            # 8. Hackathons Check
            hack_matches = sum(1 for text in hack_texts if skill_lower in text)
            if hack_matches > 0:
                skill_score += self.weights.get("hackathons", 0.7)
                sources_found.append("hackathons")

            # Normalization per skill:
            # Let's say a target score of 2.0 represents a fully evidenced skill (100%)
            # This makes the evaluation rigorous but achievable.
            norm_factor = 2.0
            normalized_skill_score = min(100.0, (skill_score / norm_factor) * 100.0)
            total_evidenced_score_sum += normalized_skill_score

            skill_details[skill] = {
                "score": round(normalized_skill_score, 1),
                "raw_score": round(skill_score, 2),
                "sources_found": sources_found
            }

        # Average over all claimed skills
        overall_score = total_evidenced_score_sum / len(claimed_skills)

        # Classify skills for explanations
        evidenced_skills = [
            skill for skill, det in skill_details.items() if det["score"] >= 70.0
        ]
        weak_skills = [
            skill for skill, det in skill_details.items() if det["score"] < 40.0
        ]

        return {
            "skill_evidence_score": round(overall_score, 1),
            "evidenced_skills": evidenced_skills,
            "weak_skills": weak_skills,
            "details": skill_details
        }

"""
Resume Authenticity Engine.
Evaluates resumes for skill inflation, buzzword stuffing, repeated project and experience descriptions,
impossible technology experience based on release timelines, and fake resume patterns.
"""
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Any, Optional, Set
import logging

from member3.config import AUTHENTICITY_CONFIG
from member3.utils import parse_date, compute_similarity, count_words

logger = logging.getLogger(__name__)

@dataclass
class AuthenticityFlag:
    type: str          # e.g., "skill_inflation", "buzzword_stuffing", "duplicate_project", "impossible_experience", "repeated_description", "suspicious_profile"
    description: str   # Details for human reviewer
    severity: str      # "high", "medium", "low"
    details: Dict[str, Any]

class AuthenticityChecker:
    """
    Checks the authenticity and reliability of a resume.
    Provides a score from 0 to 100 representing resume trustworthiness.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or AUTHENTICITY_CONFIG
        self.penalties = self.config.get("penalties", {})
        self.max_skills = self.config.get("max_skills_count", 30)
        self.buzzword_threshold = self.config.get("buzzword_ratio_threshold", 0.15)
        self.tech_release_years = self.config.get("tech_release_years", {})
        self.buzzwords = {b.lower() for b in self.config.get("buzzwords", set())}
        self.min_similarity = self.config.get("min_project_similarity_threshold", 0.85)

    def check(self, candidate: Dict[str, Any], evaluation_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Analyzes the candidate resume for authenticity signals.
        Returns:
            Dict containing:
                "authenticity_score": float
                "flags": List[Dict]
        """
        if evaluation_date is None:
            evaluation_date = datetime.now()

        flags: List[AuthenticityFlag] = []

        # 1. Skill Inflation Check
        skills: List[str] = candidate.get("skills", [])
        if len(skills) > self.max_skills:
            flags.append(AuthenticityFlag(
                type="skill_inflation",
                description=f"Candidate claims {len(skills)} skills, which exceeds the standard recommendation of {self.max_skills}.",
                severity="medium",
                details={"claimed_count": len(skills), "max_allowed": self.max_skills}
            ))

        # Compile all descriptive text blocks to analyze vocabulary and repetitions
        experiences: List[Dict[str, Any]] = candidate.get("experience", [])
        projects: List[Dict[str, Any]] = candidate.get("projects", [])
        
        all_descriptions: List[str] = []
        for exp in experiences:
            desc = exp.get("description", "")
            if desc:
                all_descriptions.append(desc)
        for proj in projects:
            desc = proj.get("description", "")
            if desc:
                all_descriptions.append(desc)

        combined_text = " ".join(all_descriptions).lower()
        total_words = count_words(combined_text)

        # 2. Buzzword Stuffing Check
        if total_words > 50:  # Only evaluate if there's enough text
            buzzword_matches = [w for w in combined_text.split() if w.strip(".,;:!?()\"'") in self.buzzwords]
            buzzword_ratio = len(buzzword_matches) / total_words
            if buzzword_ratio > self.buzzword_threshold:
                flags.append(AuthenticityFlag(
                    type="buzzword_stuffing",
                    description=f"Resume contains an excessively high ratio of buzzwords ({buzzword_ratio:.1%}).",
                    severity="medium",
                    details={"buzzword_count": len(buzzword_matches), "total_words": total_words, "ratio": buzzword_ratio}
                ))

        # 3. Duplicate Projects & Repeated Descriptions Check
        # Compare project descriptions with each other
        for i in range(len(projects)):
            desc_i = projects[i].get("description", "")
            title_i = projects[i].get("title", "")
            if not desc_i:
                continue
            for j in range(i + 1, len(projects)):
                desc_j = projects[j].get("description", "")
                title_j = projects[j].get("title", "")
                if not desc_j:
                    continue
                
                similarity = compute_similarity(desc_i, desc_j)
                if similarity > self.min_similarity:
                    flags.append(AuthenticityFlag(
                        type="duplicate_project",
                        description=f"Highly similar description found between project '{title_i}' and '{title_j}' ({similarity:.1%}).",
                        severity="high",
                        details={"project_a": title_i, "project_b": title_j, "similarity": similarity}
                    ))

        # Compare experience descriptions with each other (detecting copied experience blocks)
        for i in range(len(experiences)):
            desc_i = experiences[i].get("description", "")
            comp_i = experiences[i].get("company", "")
            if not desc_i:
                continue
            for j in range(i + 1, len(experiences)):
                desc_j = experiences[j].get("description", "")
                comp_j = experiences[j].get("company", "")
                if not desc_j:
                    continue

                similarity = compute_similarity(desc_i, desc_j)
                if similarity > self.min_similarity:
                    flags.append(AuthenticityFlag(
                        type="repeated_description",
                        description=f"Copied or highly repetitive descriptions found between jobs at '{comp_i}' and '{comp_j}' ({similarity:.1%}).",
                        severity="high",
                        details={"company_a": comp_i, "company_b": comp_j, "similarity": similarity}
                    ))

        # 4. Impossible Experience Check (Technology release date violations)
        # Check in both experience and projects
        for idx, exp in enumerate(experiences):
            comp = exp.get("company", "Company")
            desc = exp.get("description", "").lower()
            start_raw = exp.get("start_date")
            start_dt = parse_date(start_raw, default_present=evaluation_date)

            if start_dt:
                start_year = start_dt.year
                for tech, release_year in self.tech_release_years.items():
                    if tech in desc or tech in exp.get("title", "").lower():
                        if start_year < release_year:
                            flags.append(AuthenticityFlag(
                                type="impossible_experience",
                                description=f"Claimed use of {tech.capitalize()} in job at {comp} in {start_year} is impossible ({tech.capitalize()} was released in {release_year}).",
                                severity="high",
                                details={"company": comp, "technology": tech, "claimed_start_year": start_year, "release_year": release_year}
                            ))

        for idx, proj in enumerate(projects):
            title = proj.get("title", "Project")
            desc = proj.get("description", "").lower()
            start_raw = proj.get("start_date")
            # If project doesn't have start_date, we look at overall experiences or ignore
            if start_raw:
                start_dt = parse_date(start_raw, default_present=evaluation_date)
                if start_dt:
                    start_year = start_dt.year
                    for tech, release_year in self.tech_release_years.items():
                        if tech in desc or tech in title.lower():
                            if start_year < release_year:
                                flags.append(AuthenticityFlag(
                                    type="impossible_experience",
                                    description=f"Claimed use of {tech.capitalize()} in project '{title}' in {start_year} is impossible ({tech.capitalize()} was released in {release_year}).",
                                    severity="high",
                                    details={"project": title, "technology": tech, "claimed_start_year": start_year, "release_year": release_year}
                                ))

        # 5. Fake-looking Resume Patterns (missing contact fields)
        contact = candidate.get("contact", {})
        if not contact:
            flags.append(AuthenticityFlag(
                type="suspicious_profile",
                description="Resume lacks contact details entirely.",
                severity="medium",
                details={}
            ))
        else:
            email = contact.get("email")
            phone = contact.get("phone")
            if not email or not phone:
                flags.append(AuthenticityFlag(
                    type="suspicious_profile",
                    description="Resume is missing critical contact information (email or phone).",
                    severity="low",
                    details={"has_email": bool(email), "has_phone": bool(phone)}
                ))

        # 6. Calculate authenticity score
        score = 100.0
        applied_penalties: Set[str] = set()

        for flag in flags:
            penalty_type = None
            if flag.type == "skill_inflation":
                penalty_type = "skill_inflation"
            elif flag.type == "buzzword_stuffing":
                penalty_type = "buzzword_stuffing"
            elif flag.type == "duplicate_project":
                penalty_type = "duplicate_projects"
            elif flag.type == "impossible_experience":
                penalty_type = "impossible_experience"
            elif flag.type == "repeated_description":
                penalty_type = "repeated_descriptions"
            elif flag.type == "suspicious_profile":
                penalty_type = "missing_contact_info"

            if penalty_type and penalty_type not in applied_penalties:
                # Deduct only once per issue type to avoid negative score spikes,
                # but impossible_experience can accumulate if we want, or flat deduction.
                # Let's do flat deduction once per category for cleanliness,
                # except for impossible experience which we deduct per occurrence (capped).
                if penalty_type == "impossible_experience":
                    score -= self.penalties.get("impossible_experience", 25)
                else:
                    score -= self.penalties.get(penalty_type, 10)
                    applied_penalties.add(penalty_type)

        final_score = max(0.0, min(100.0, score))

        return {
            "authenticity_score": round(final_score, 1),
            "flags": [asdict(f) for f in flags]
        }

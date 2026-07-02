"""
Academic-Professional Alignment Scorer.
Evaluates the correlation between a candidate's educational credentials and their professional skills.
Checks for credentials consistency (e.g., verifying if research claims align with advanced degrees).
"""
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)

class AcademicAlignmentScorer:
    """
    Computes a score from 0 to 100 representing educational alignment with technical roles and skills.
    """
    def __init__(self):
        # Mappings of majors to technology keyword domains
        self.stem_majors = {
            "computer science", "software engineering", "information technology",
            "computer engineering", "data science", "mathematics", "statistics",
            "physics", "electrical engineering"
        }

    def calculate_score(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates the academic-professional alignment score.
        Returns:
            Dict containing:
                "academic_alignment_score": float
                "highest_degree": str
                "alignment_level": str
        """
        education: List[Dict[str, Any]] = candidate.get("education", [])
        skills: List[str] = candidate.get("skills", [])
        publications: List[Any] = candidate.get("publications", [])

        if not education:
            return {
                "academic_alignment_score": 70.0,  # Neutral default for no education details
                "highest_degree": "None",
                "alignment_level": "medium"
            }

        # 1. Determine highest degree and check STEM majors
        has_stem_major = False
        highest_degree_rank = 0
        highest_degree_name = "None"
        
        for edu in education:
            degree = str(edu.get("degree", "")).lower()
            major = str(edu.get("major", "")).lower()
            
            # Match major
            if any(m in major for m in self.stem_majors):
                has_stem_major = True
                
            # Track highest degree
            rank = 1
            if "phd" in degree or "doctor" in degree:
                rank = 4
            elif "master" in degree or "ms" in degree or "mtech" in degree or "mba" in degree:
                rank = 3
            elif "bachelor" in degree or "bs" in degree or "btech" in degree:
                rank = 2
                
            if rank > highest_degree_rank:
                highest_degree_rank = rank
                highest_degree_name = edu.get("degree", "Unknown")

        # 2. Alignment Logic
        base_score = 75.0
        
        # STEM major bonus for technical roles
        if has_stem_major:
            base_score += 15.0
            
        # 3. Credentials Consistency Check (Unique Heuristic)
        # If candidate claims a Ph.D. or Doctorate, we expect some academic/publications research footprint
        # If they have rank 4 but 0 publications, it suggests potential credentials inflate or lack of evidence
        penalty = 0.0
        if highest_degree_rank == 4 and not publications:
            penalty = 20.0
            base_score -= penalty
            
        final_score = max(0.0, min(100.0, base_score))
        
        alignment_level = "medium"
        if final_score >= 85.0:
            alignment_level = "high"
        elif final_score < 60.0:
            alignment_level = "low"

        return {
            "academic_alignment_score": round(final_score, 1),
            "highest_degree": highest_degree_name,
            "alignment_level": alignment_level,
            "has_stem_major": has_stem_major,
            "publications_count": len(publications),
            "credibility_penalty_applied": penalty > 0
        }

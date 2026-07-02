"""
Confidence Score Generator.
Aggregates timeline, authenticity, skill evidence, career growth, and project complexity scores
into a final confidence metric representing resume reliability, applying non-linear penalties.
"""
from typing import Dict, List, Any, Optional
import logging

from member3.config import CONFIDENCE_SCORE_CONFIG

logger = logging.getLogger(__name__)

class ConfidenceScoreGenerator:
    """
    Generates a meta confidence score from 0 to 100 representing resume trustworthiness.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or CONFIDENCE_SCORE_CONFIG
        self.weights = self.config.get("weights", {})
        self.authenticity_penalties = self.config.get("authenticity_penalties", [])

    def calculate(
        self,
        timeline_score: float,
        authenticity_score: float,
        skill_evidence_score: float,
        career_growth_score: float,
        project_complexity_score: float,
        optional_scores: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Computes the final reliability confidence score.
        Accepts optional scores from innovative modules as minor modifiers.
        """
        # 1. Base Weighted Score
        base_score = (
            timeline_score * self.weights.get("timeline_score", 0.20) +
            authenticity_score * self.weights.get("authenticity_score", 0.30) +
            skill_evidence_score * self.weights.get("skill_evidence_score", 0.20) +
            career_growth_score * self.weights.get("career_growth_score", 0.15) +
            project_complexity_score * self.weights.get("project_complexity_score", 0.15)
        )

        confidence_notes = []

        # 2. Apply Non-Linear Authenticity Penalties
        multiplier = 1.0
        # Sort penalties by threshold descending (e.g. 80, 60, 40)
        sorted_penalties = sorted(self.authenticity_penalties, key=lambda x: x["threshold"], reverse=True)
        for penalty in sorted_penalties:
            if authenticity_score < penalty["threshold"]:
                multiplier = penalty["multiplier"]
                # Keep looping to find the lowest/strictest multiplier

        if multiplier < 1.0:
            confidence_notes.append(
                f"Confidence penalized (multiplier: {multiplier}) due to low resume authenticity score ({authenticity_score})."
            )

        # 3. Apply Timeline Penalty (e.g., negative duration or multiple overlaps)
        timeline_multiplier = 1.0
        if timeline_score < 50.0:
            timeline_multiplier = 0.8
            confidence_notes.append(
                f"Confidence penalized (multiplier: 0.8) due to severe timeline inconsistencies ({timeline_score})."
            )
        elif timeline_score < 75.0:
            timeline_multiplier = 0.95

        adjusted_score = base_score * multiplier * timeline_multiplier

        # 4. Integrate Optional Innovative Scores if provided
        # We treat optional scores as subtle modifiers (+/- 5 points max)
        optional_adjustments = 0.0
        if optional_scores:
            mod_count = 0
            total_mod_diff = 0.0
            
            for key, val in optional_scores.items():
                # Compare to a baseline neutral score of 70
                diff = val - 70.0
                total_mod_diff += diff
                mod_count += 1
                
            if mod_count > 0:
                # Average deviation normalized to max +/- 5 scale
                avg_diff = total_mod_diff / mod_count
                optional_adjustments = (avg_diff / 30.0) * 5.0
                # Cap adjustments to [-5.0, 5.0]
                optional_adjustments = max(-5.0, min(5.0, optional_adjustments))
                
                if abs(optional_adjustments) > 1.0:
                    dir_str = "boosted" if optional_adjustments > 0 else "reduced"
                    confidence_notes.append(
                        f"Confidence score {dir_str} by {abs(optional_adjustments):.1f} points based on innovative evaluation parameters."
                    )

        final_score = adjusted_score + optional_adjustments
        final_score = max(0.0, min(100.0, final_score))

        return {
            "confidence_score": round(final_score, 1),
            "base_score": round(base_score, 1),
            "authenticity_multiplier": multiplier,
            "timeline_multiplier": timeline_multiplier,
            "optional_adjustment": round(optional_adjustments, 2),
            "confidence_notes": confidence_notes
        }

"""
Impact Density Scorer.
Measures the outcome-oriented writing style of a resume.
Looks for quantitative metrics (percentages, numbers, savings) and strong action verbs
to differentiate impact-focused descriptions from passive duty listings.
"""
from typing import Dict, List, Any
import re
import logging

from member3.config import IMPACT_DENSITY_CONFIG
from member3.utils import extract_numbers_and_metrics, count_words

logger = logging.getLogger(__name__)

class ImpactDensityScorer:
    """
    Computes a score from 0 to 100 based on the presence of outcome-driven statements in resumes.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or IMPACT_DENSITY_CONFIG
        self.verbs = {v.lower() for v in self.config.get("action_verbs", set())}
        self.metric_regex = self.config.get("numeric_regex", r"\b\d+%\b")
        self.weights = self.config.get("weights", {})

    def calculate_score(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates the impact density score.
        Returns:
            Dict containing:
                "impact_density_score": float
                "metrics_found": List[str]
                "action_verbs_matched": List[str]
                "word_count": int
        """
        experiences: List[Dict[str, Any]] = candidate.get("experience", [])
        projects: List[Dict[str, Any]] = candidate.get("projects", [])

        # Gather all text descriptions
        texts = []
        for exp in experiences:
            desc = exp.get("description", "")
            if desc:
                texts.append(desc)
        for proj in projects:
            desc = proj.get("description", "")
            if desc:
                texts.append(desc)

        combined_text = " ".join(texts)
        total_words = count_words(combined_text)

        if total_words < 15:
            # Insufficient text to measure impact
            return {
                "impact_density_score": 40.0,
                "metrics_found": [],
                "action_verbs_matched": [],
                "word_count": total_words
            }

        # 1. Action Verbs Check
        # Check how many unique action verbs are matched
        words_cleaned = [w.strip(".,;:!?()\"'").lower() for w in combined_text.split()]
        matched_verbs = set()
        for w in words_cleaned:
            # Check direct match or suffix matches (e.g. designed, design, designs, designing)
            for v in self.verbs:
                if w == v or w.startswith(v) or (v.endswith('e') and w.startswith(v[:-1])):
                    matched_verbs.add(v)

        # Target: Match at least 5 different types of action verbs for a perfect verb score
        verb_target = 5
        verb_score = min(100.0, (len(matched_verbs) / verb_target) * 100.0)

        # 2. Metric / Numeric Outcomes Check
        # Extract metrics (percentages, dollars, counts) using regex
        metrics = extract_numbers_and_metrics(combined_text, self.metric_regex)
        
        # Target: Match at least 3 distinct quantitative metrics for a perfect metric score
        metric_target = 3
        metric_score = min(100.0, (len(metrics) / metric_target) * 100.0)

        # Weighted score
        w = self.weights
        final_score = (verb_score * w.get("verb_presence", 0.4)) + (metric_score * w.get("metric_presence", 0.6))

        return {
            "impact_density_score": round(max(0.0, min(100.0, final_score)), 1),
            "metrics_found": list(metrics),
            "action_verbs_matched": list(matched_verbs),
            "word_count": total_words
        }

"""
Career Growth Scorer.
Evaluates candidate career progression including title advancement, promotion speed,
responsibility scaling, job stability (tenure), and leadership emergence.
"""
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

from member3.config import CAREER_GROWTH_CONFIG
from member3.utils import parse_date, count_words

logger = logging.getLogger(__name__)

class CareerGrowthScorer:
    """
    Analyzes career progression and stability.
    Calculates a progression score from 0 to 100.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or CAREER_GROWTH_CONFIG
        self.hierarchy = self.config.get("role_hierarchy", {})
        self.weights = self.config.get("weights", {})
        self.target_tenure = self.config.get("target_average_tenure_years", 2.0)

    def _get_role_level(self, title: str) -> int:
        """
        Maps a job title to a numeric career level based on hierarchy.
        """
        if not title:
            return 2  # Default to mid level if missing
        
        title_lower = title.lower()
        matched_levels = [3]  # Default to mid-level
        for keyword, level in self.hierarchy.items():
            if keyword in title_lower:
                matched_levels.append(level)
                
        return max(matched_levels)

    def calculate_score(self, candidate: Dict[str, Any], evaluation_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Calculates the career growth score.
        Returns:
            Dict containing:
                "career_growth_score": float
                "average_tenure_years": float
                "total_experience_years": float
                "progression_notes": List[str]
        """
        if evaluation_date is None:
            evaluation_date = datetime.now()

        experiences: List[Dict[str, Any]] = candidate.get("experience", [])
        if not experiences:
            return {
                "career_growth_score": 0.0,
                "average_tenure_years": 0.0,
                "total_experience_years": 0.0,
                "progression_notes": ["No work experience provided."]
            }

        # 1. Parse dates and calculate durations
        parsed_jobs = []
        total_days = 0.0
        
        for job in experiences:
            start_raw = job.get("start_date")
            end_raw = job.get("end_date")
            
            start_dt = parse_date(start_raw, default_present=evaluation_date)
            end_dt = parse_date(end_raw, default_present=evaluation_date)
            
            if start_dt and end_dt and start_dt <= end_dt:
                duration_days = (end_dt - start_dt).days
                total_days += duration_days
                parsed_jobs.append({
                    "company": job.get("company", "Unknown"),
                    "title": job.get("title", "Developer"),
                    "desc": job.get("description", ""),
                    "start": start_dt,
                    "end": end_dt,
                    "duration_days": duration_days,
                    "level": self._get_role_level(job.get("title", ""))
                })

        # Sort jobs chronologically (oldest first)
        parsed_jobs.sort(key=lambda x: x["start"])

        total_years = total_days / 365.25
        num_jobs = len(parsed_jobs)
        avg_tenure = (total_years / num_jobs) if num_jobs > 0 else 0.0

        progression_notes = []
        
        # Sub-score 1: Tenure Stability (Weight: 20%)
        tenure_score = 100.0
        if num_jobs == 1:
            if avg_tenure >= 1.0:
                tenure_score = 100.0
            else:
                tenure_score = 60.0  # short tenure for single job
        else:
            if avg_tenure >= self.target_tenure:
                tenure_score = 100.0
            else:
                # Scale down linearly: e.g. 1.0 years tenure gets 50, 0.5 years gets 25
                tenure_score = max(20.0, (avg_tenure / self.target_tenure) * 100.0)
        
        if avg_tenure < 1.2:
            progression_notes.append(f"Short average tenure of {avg_tenure:.1f} years indicates potential job stability risk.")
        else:
            progression_notes.append(f"Healthy average tenure of {avg_tenure:.1f} years shows job stability.")

        # Sub-score 2: Title Progression (Weight: 35%)
        progression_score = 70.0  # Default value
        if num_jobs > 1:
            levels = [job["level"] for job in parsed_jobs]
            # Check how many times the level increased vs decreased
            increases = 0
            decreases = 0
            for i in range(len(levels) - 1):
                if levels[i+1] > levels[i]:
                    increases += 1
                elif levels[i+1] < levels[i]:
                    decreases += 1

            if increases > 0 and decreases == 0:
                progression_score = min(100.0, 70.0 + (increases * 15.0))
                progression_notes.append("Clear upward title progression detected across successive roles.")
            elif increases > 0 and decreases > 0:
                progression_score = 75.0
                progression_notes.append("Upward title progression is offset by role demotions or career shifts.")
            elif increases == 0 and decreases > 0:
                progression_score = max(30.0, 70.0 - (decreases * 20.0))
                progression_notes.append("Negative title progression detected; recent roles represent level reductions.")
            else:
                # Level remains flat. If it's a senior level already, that's fine
                latest_level = levels[-1]
                if latest_level >= 4:
                    progression_score = 90.0
                    progression_notes.append("Stable career at senior/lead levels.")
                else:
                    progression_score = 75.0
                    progression_notes.append("Career level has remained horizontal at a junior/mid tier.")
        else:
            latest_level = parsed_jobs[0]["level"] if parsed_jobs else 3
            if latest_level >= 4:
                progression_score = 85.0
            else:
                progression_score = 70.0
            progression_notes.append("Single job on record makes title progression analysis limited.")

        # Sub-score 3: Promotion Frequency (Weight: 25%)
        promo_score = 70.0
        if num_jobs > 1:
            levels = [job["level"] for job in parsed_jobs]
            max_level = max(levels)
            min_level = min(levels)
            level_diff = max_level - min_level
            
            if level_diff > 0 and total_years > 0:
                years_per_promo = total_years / level_diff
                if years_per_promo <= 1.5:
                    promo_score = 100.0  # Very fast growth
                    progression_notes.append(f"High promotion velocity: advanced one level every {years_per_promo:.1f} years on average.")
                elif years_per_promo <= 3.0:
                    promo_score = 85.0   # Healthy standard growth
                else:
                    promo_score = 60.0   # Slow promotion velocity
                    progression_notes.append(f"Slower promotional pace: average of {years_per_promo:.1f} years to advance levels.")
            else:
                # Flat career. If candidate is senior, give them a good promotion frequency score (stable senior)
                if max_level >= 4:
                    promo_score = 85.0
                else:
                    promo_score = 70.0

        # Sub-score 4: Leadership Roles & Responsibilities (Weight: 20%)
        # Check description text for leadership terms and density of action/lead words
        leadership_terms = {"lead", "manage", "mentor", "architect", "head", "director", "principal", "founding", "coordinate", "supervise"}
        leadership_hits = 0
        total_desc_words = 0
        
        for job in parsed_jobs:
            desc_lower = job["desc"].lower()
            words = desc_lower.split()
            total_desc_words += len(words)
            for w in words:
                cleaned_w = w.strip(".,;:!?()\"'")
                if cleaned_w in leadership_terms:
                    leadership_hits += 1

        leadership_score = 50.0
        # If candidate has senior title or lead title, award bonus
        latest_job = parsed_jobs[-1] if parsed_jobs else None
        has_lead_title = latest_job and latest_job["level"] >= 4
        
        if total_desc_words > 0:
            hits_ratio = leadership_hits / total_desc_words
            # Scale hits ratio: e.g. 2% or more of words being leadership words is a very strong signal
            ratio_score = min(100.0, (hits_ratio / 0.02) * 100.0)
            leadership_score = ratio_score
        
        if has_lead_title:
            leadership_score = max(leadership_score, 80.0)
            leadership_score = min(100.0, leadership_score + 10.0)

        if leadership_score >= 75.0:
            progression_notes.append("Demonstrates strong leadership and team-building markers in descriptions.")

        # Compute weighted average
        w = self.weights
        final_score = (
            tenure_score * w.get("tenure_stability", 0.20) +
            progression_score * w.get("title_progression", 0.35) +
            promo_score * w.get("promotion_frequency", 0.25) +
            leadership_score * w.get("leadership_roles", 0.20)
        )

        return {
            "career_growth_score": round(max(0.0, min(100.0, final_score)), 1),
            "average_tenure_years": round(avg_tenure, 2),
            "total_experience_years": round(total_years, 2),
            "progression_notes": progression_notes
        }

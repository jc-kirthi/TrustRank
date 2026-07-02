"""
Career Velocity / Acceleration Scorer.
Evaluates the rate at which a candidate advances in role level per year of experience.
Identifies high-potential candidates who climb the professional hierarchy rapidly.
"""
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

from member3.config import CAREER_GROWTH_CONFIG
from member3.utils import parse_date

logger = logging.getLogger(__name__)

class CareerAccelerationScorer:
    """
    Computes a score from 0 to 100 based on the progression rate (role level increase per year).
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or CAREER_GROWTH_CONFIG
        self.hierarchy = self.config.get("role_hierarchy", {})

    def _get_role_level(self, title: str) -> int:
        if not title:
            return 2
        title_lower = title.lower()
        matched_levels = [3]
        for keyword, level in self.hierarchy.items():
            if keyword in title_lower:
                matched_levels.append(level)
        return max(matched_levels)

    def calculate_score(self, candidate: Dict[str, Any], evaluation_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Calculates the career acceleration score.
        Returns:
            Dict containing:
                "career_acceleration_score": float
                "levels_climbed": int
                "years_taken": float
                "velocity_ratio": float  (levels climbed per year)
        """
        if evaluation_date is None:
            evaluation_date = datetime.now()

        experiences: List[Dict[str, Any]] = candidate.get("experience", [])
        if not experiences or len(experiences) <= 1:
            # Baseline score for single job depends on current level
            latest_title = experiences[0].get("title", "") if experiences else ""
            level = self._get_role_level(latest_title)
            # Level 3 = 70, Level 4 = 80, Level 5+ = 90
            baseline = 60.0 + (level * 5.0)
            return {
                "career_acceleration_score": min(100.0, baseline),
                "levels_climbed": 0,
                "years_taken": 0.0,
                "velocity_ratio": 0.0
            }

        # Parse jobs chronologically
        parsed_jobs = []
        for job in experiences:
            start_raw = job.get("start_date")
            end_raw = job.get("end_date")
            start_dt = parse_date(start_raw, default_present=evaluation_date)
            end_dt = parse_date(end_raw, default_present=evaluation_date)
            
            if start_dt and end_dt:
                parsed_jobs.append({
                    "start": start_dt,
                    "end": end_dt,
                    "level": self._get_role_level(job.get("title", ""))
                })

        parsed_jobs.sort(key=lambda x: x["start"])

        first_job = parsed_jobs[0]
        latest_job = parsed_jobs[-1]

        levels_climbed = latest_job["level"] - first_job["level"]
        
        # Calculate total years from first job start to latest job end
        total_days = (latest_job["end"] - first_job["start"]).days
        years_taken = max(0.5, total_days / 365.25)  # Avoid division by zero

        # Velocity ratio: levels climbed per year
        velocity_ratio = levels_climbed / years_taken

        # Scoring logic:
        # A velocity ratio of 0.4 levels per year (e.g. rising 2 levels in 5 years) is strong (80).
        # A velocity ratio of 0.6 levels per year or higher is exceptional (100).
        # Flat or negative velocity is scored at a baseline of 60.0, adjusted by current level.
        if velocity_ratio <= 0:
            current_level = latest_job["level"]
            score = 60.0 + (current_level * 3.0)  # Reward holding a higher senior position
        else:
            # Scale from 65 to 100 based on velocity
            # velocity = 0.6 -> score = 100; velocity = 0.1 -> score = 68
            score = 65.0 + (velocity_ratio / 0.6) * 35.0

        final_score = round(max(0.0, min(100.0, score)), 1)

        return {
            "career_acceleration_score": final_score,
            "levels_climbed": levels_climbed,
            "years_taken": round(years_taken, 2),
            "velocity_ratio": round(velocity_ratio, 3)
        }

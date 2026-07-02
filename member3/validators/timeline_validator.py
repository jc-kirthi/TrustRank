"""
Timeline validation engine. Checks candidate experience timelines for consistency, 
overlaps, gaps, negative durations, future dates, and unrealistic internships.
"""
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import logging

from member3.config import TIMELINE_CONFIG
from member3.utils import parse_date

logger = logging.getLogger(__name__)

@dataclass
class TimelineIssue:
    type: str          # e.g., "invalid_date", "negative_duration", "overlap", "gap", "unrealistic_internship"
    description: str   # Human-readable message
    severity: str      # "high", "medium", "low"
    details: Dict[str, Any] # Structured details for programmatic debugging

class TimelineValidator:
    """
    Validates the work experience timeline of a candidate.
    Calculates a consistency score from 0 to 100 based on chronological inconsistencies.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or TIMELINE_CONFIG
        self.penalties = self.config.get("penalties", {})
        self.max_gap_days = self.config.get("max_allowed_gap_days", 180)
        self.max_intern_days = self.config.get("max_internship_duration_days", 365)
        self.allow_overlaps = self.config.get("allow_overlapping_jobs", False)

    def validate(self, experiences: List[Dict[str, Any]], evaluation_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Validates the list of experience records.
        Returns:
            Dict containing:
                "timeline_score": float
                "issues": List[Dict]
        """
        if evaluation_date is None:
            evaluation_date = datetime.now()

        issues: List[TimelineIssue] = []
        parsed_intervals: List[Tuple[datetime, datetime, Dict[str, Any]]] = []
        
        # 1. Parse and validate individual intervals
        for idx, exp in enumerate(experiences):
            comp = exp.get("company", "Unknown Company")
            title = exp.get("title", "Unknown Title")
            start_raw = exp.get("start_date")
            end_raw = exp.get("end_date")

            start_dt = parse_date(start_raw, default_present=evaluation_date)
            end_dt = parse_date(end_raw, default_present=evaluation_date)

            # Check invalid dates
            if not start_dt:
                issues.append(TimelineIssue(
                    type="invalid_date",
                    description=f"Could not parse start date '{start_raw}' for job at {comp}.",
                    severity="high",
                    details={"index": idx, "company": comp, "raw_date": start_raw}
                ))
                continue
            
            # Check future dates
            if start_dt > evaluation_date:
                issues.append(TimelineIssue(
                    type="future_date",
                    description=f"Start date '{start_raw}' for job at {comp} is in the future.",
                    severity="medium",
                    details={"index": idx, "company": comp, "start_date": start_dt.isoformat()}
                ))
            
            if end_raw and end_dt and end_dt > evaluation_date:
                # If explicit end date is in the future (not "Present")
                cleaned_end = str(end_raw).strip().lower()
                if cleaned_end not in {"present", "current", "now", "ongoing", "active", "today", ""}:
                    issues.append(TimelineIssue(
                        type="future_date",
                        description=f"End date '{end_raw}' for job at {comp} is in the future.",
                        severity="medium",
                        details={"index": idx, "company": comp, "end_date": end_dt.isoformat()}
                    ))

            # Check negative duration
            if end_dt and start_dt > end_dt:
                issues.append(TimelineIssue(
                    type="negative_duration",
                    description=f"Job at {comp} has start date after end date.",
                    severity="high",
                    details={"index": idx, "company": comp, "start_date": start_dt.isoformat(), "end_date": end_dt.isoformat()}
                ))
                # Swap to avoid crashing subsequent overlap checks, or skip
                start_dt, end_dt = end_dt, start_dt

            # Check unrealistic internship duration
            is_intern = "intern" in title.lower()
            if is_intern and end_dt and start_dt:
                duration_days = (end_dt - start_dt).days
                if duration_days > self.max_intern_days:
                    issues.append(TimelineIssue(
                        type="unrealistic_internship",
                        description=f"Internship at {comp} lasted {duration_days} days, which is unusually long.",
                        severity="medium",
                        details={"index": idx, "company": comp, "duration_days": duration_days}
                    ))

            parsed_intervals.append((start_dt, end_dt, exp))

        # Sort intervals by start date for chronological analysis
        parsed_intervals.sort(key=lambda x: x[0])

        # 2. Check overlaps and gaps
        # Track total overlap issues and gap issues to apply penalties
        overlap_count_significant = 0
        overlap_count_minor = 0
        gap_count = 0

        for i in range(len(parsed_intervals) - 1):
            start1, end1, exp1 = parsed_intervals[i]
            start2, end2, exp2 = parsed_intervals[i+1]
            comp1 = exp1.get("company", "Company A")
            comp2 = exp2.get("company", "Company B")

            # Check Overlap
            if end1 and start2 < end1:
                # Calculate overlap days
                overlap_days = (min(end1, end2) - start2).days
                if overlap_days > 0:
                    if overlap_days > 30:
                        overlap_count_significant += 1
                        severity = "high"
                    else:
                        overlap_count_minor += 1
                        severity = "low"

                    issues.append(TimelineIssue(
                        type="overlap",
                        description=f"Timeline overlap detected between {comp1} and {comp2} ({overlap_days} days).",
                        severity=severity,
                        details={
                            "company_1": comp1,
                            "company_2": comp2,
                            "overlap_days": overlap_days,
                            "start_2": start2.isoformat(),
                            "end_1": end1.isoformat()
                        }
                    ))

            # Check Gap (only if there is no overlap)
            elif end1 and start2 > end1:
                gap_days = (start2 - end1).days
                if gap_days > self.max_gap_days:
                    gap_count += 1
                    issues.append(TimelineIssue(
                        type="gap",
                        description=f"Unexplained employment gap of {gap_days} days between {comp1} and {comp2}.",
                        severity="medium",
                        details={
                            "company_1": comp1,
                            "company_2": comp2,
                            "gap_days": gap_days,
                            "gap_start": end1.isoformat(),
                            "gap_end": start2.isoformat()
                        }
                    ))

        # 3. Calculate timeline score
        score = 100.0
        
        # Count individual issues by type for penalty subtraction
        invalid_dates_count = sum(1 for iss in issues if iss.type == "invalid_date")
        future_dates_count = sum(1 for iss in issues if iss.type == "future_date")
        negative_durations_count = sum(1 for iss in issues if iss.type == "negative_duration")
        unrealistic_intern_count = sum(1 for iss in issues if iss.type == "unrealistic_internship")

        # Deduct penalties
        score -= invalid_dates_count * self.penalties.get("invalid_date", 15)
        score -= future_dates_count * self.penalties.get("future_date", 10)
        score -= negative_durations_count * self.penalties.get("negative_duration", 25)
        score -= unrealistic_intern_count * self.penalties.get("unrealistic_internship", 15)

        if not self.allow_overlaps:
            score -= overlap_count_significant * self.penalties.get("overlap_significant", 20)
            score -= overlap_count_minor * self.penalties.get("overlap_minor", 5)

        # Gap penalty capped to avoid bottoming out score purely on gaps
        gap_penalty = gap_count * self.penalties.get("employment_gap", 8)
        gap_penalty_cap = 24  # Max 3 gap penalties
        score -= min(gap_penalty, gap_penalty_cap)

        # Bound score between 0 and 100
        final_score = max(0.0, min(100.0, score))

        return {
            "timeline_score": round(final_score, 1),
            "issues": [asdict(iss) for iss in issues]
        }

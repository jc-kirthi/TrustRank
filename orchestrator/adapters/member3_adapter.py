from __future__ import annotations
"""
Member 3: Integration Adapter using the robust validation and scoring pipeline.
Maps Redrob schema structures to the validators, runs standard & innovative metrics,
and enriches the candidate objects.
"""
from datetime import datetime
from typing import Dict, Any, List

from member3.pipeline import CandidateRankingPipeline

# Instantiate the pipeline once
pipeline = CandidateRankingPipeline()

def validate_and_explain(
    jd: dict[str, object],
    ranked_candidates: list[dict[str, object]]
) -> list[dict[str, object]]:
    """
    Orchestrates validation, scoring, and explanation generation for ranked candidates.
    Maps Redrob nested objects (career_history, education) to pipeline structures.
    """
    required_skills = set(jd.get("required_skills", []))
    min_experience = int(jd.get("min_experience_years", 0))
    validated: list[dict[str, object]] = []

    # Use a fixed evaluation date to ensure consistency or current time
    evaluation_date = datetime.now()

    for candidate in ranked_candidates:
        raw = candidate.get("raw_record", {})
        
        # 1. Normalize skills (extract names from dict lists or strings)
        raw_skills = raw.get("skills", [])
        skills_normalized = []
        for s in raw_skills:
            if isinstance(s, dict) and "name" in s:
                skills_normalized.append(str(s["name"]).strip())
            elif isinstance(s, str):
                skills_normalized.append(s.strip())

        # 2. Normalize career history
        raw_history = raw.get("career_history", [])
        experience_mapped = []
        for job in raw_history:
            experience_mapped.append({
                "company": job.get("company", "Unknown Company"),
                "title": job.get("title", "Developer"),
                "start_date": job.get("start_date"),
                "end_date": job.get("end_date"),
                "description": job.get("description", ""),
                "location": job.get("location", "Unknown Location")
            })

        # 3. Normalize education
        raw_edu = raw.get("education", [])
        education_mapped = []
        for edu in raw_edu:
            education_mapped.append({
                "school": edu.get("institution", "Unknown School"),
                "degree": edu.get("degree", "Unknown Degree"),
                "major": edu.get("field_of_study", "Computer Science"),
                "end_date": str(edu.get("end_year", ""))
            })

        # 4. Normalize certifications
        raw_certs = [c.get("name", "") for c in raw.get("certifications", []) if isinstance(c, dict)]

        # Prepare unified candidate record
        normalized_record = {
            "contact": {
                "email": raw.get("redrob_signals", {}).get("verified_email", ""),
                "phone": raw.get("redrob_signals", {}).get("verified_phone", ""),
                "github": "github.com/" + candidate.get("candidate_name", "").lower().replace(" ", "")
            },
            "skills": skills_normalized,
            "experience": experience_mapped,
            "projects": [], # Scorer falls back to experience descriptions if empty
            "education": education_mapped,
            "certifications": raw_certs,
            "publications": [],
            "achievements": [],
            "hackathons": [],
            "github": [],
            "open_source": []
        }

        # Run pipeline
        res = pipeline.process_candidate(normalized_record, evaluation_date=evaluation_date)

        # Scale scores to [0.0, 1.0] for compatibility with Member 4's expected validation and final range
        validation_score = round(res["confidence_score"] / 100.0, 4)
        
        # Calculate direct skill match fraction (required skills candidate has)
        overlap = sorted(required_skills & set(skills_normalized))
        skill_match = (len(overlap) / len(required_skills)) if required_skills else 1.0

        from member3.config import FINAL_SCORE_WEIGHTS
        
        final_score = round(
            candidate["semantic_score"] * FINAL_SCORE_WEIGHTS["semantic_score"]
            + skill_match * FINAL_SCORE_WEIGHTS["skill_match"]
            + res["skill_evidence_score"] * FINAL_SCORE_WEIGHTS["skill_evidence"] / 100.0
            + res["career_growth_score"] * FINAL_SCORE_WEIGHTS["career_growth"] / 100.0
            + res["timeline_score"] * FINAL_SCORE_WEIGHTS["timeline"] / 100.0
            + res["authenticity_score"] * FINAL_SCORE_WEIGHTS["authenticity"] / 100.0
            + res["project_complexity_score"] * FINAL_SCORE_WEIGHTS["project_complexity"] / 100.0
            + res["confidence_score"] * FINAL_SCORE_WEIGHTS["confidence"] / 100.0,
            4,
        )
        final_score = max(0.0, min(1.0, final_score))

        # Join reasoning explanations into a consolidated summary
        reason = "; ".join(res["reasoning"][:4]) + "."

        # Signals
        signals = raw.get("redrob_signals", {})
        is_honeypot = res["authenticity_score"] < 70
        overlap = sorted(required_skills & set(skills_normalized))
        
        flags = {
            "timeline_ok": res["timeline_score"] >= 80,
            "open_to_work": bool(signals.get("open_to_work_flag", False)),
            "notice_period_days": int(signals.get("notice_period_days", 0)),
            "honeypot_suspected": is_honeypot,
            "authenticity_risk": "high" if is_honeypot else ("medium" if len(overlap) == 0 else "low"),
        }

        # Enrich candidate dictionary with new keys
        enriched = dict(candidate)
        enriched["validation_score"] = validation_score
        enriched["final_score"] = final_score
        enriched["reason"] = reason
        enriched["flags"] = flags
        
        # New Member 3 properties
        enriched["timeline_score"] = res["timeline_score"]
        enriched["authenticity_score"] = res["authenticity_score"]
        enriched["skill_evidence_score"] = res["skill_evidence_score"]
        enriched["career_growth_score"] = res["career_growth_score"]
        enriched["project_complexity_score"] = res["project_complexity_score"]
        enriched["confidence_score"] = res["confidence_score"]
        enriched["timeline_issues"] = res.get("timeline_issues", res.get("issues", []))
        enriched["authenticity_flags"] = res.get("authenticity_flags", res.get("flags", []))
        enriched["reasoning"] = res["reasoning"]

        validated.append(enriched)

    return sorted(validated, key=lambda c: (-c["final_score"], c["candidate_id"]))

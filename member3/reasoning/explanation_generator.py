"""
AI Reasoning and Explanation Generator.
Generates dynamic, recruiter-friendly summaries and insights based on the evaluation results
without hardcoded generic strings.
"""
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)

class ExplanationGenerator:
    """
    Generates dynamic explanations of candidate ranking scores.
    """
    def __init__(self):
        pass

    def generate_explanations(self, results: Dict[str, Any], candidate: Dict[str, Any]) -> List[str]:
        """
        Compiles dynamic explanations from candidate scoring results.
        Returns:
            List[str]: Recruiter-friendly bullet-point explanations.
        """
        explanations: List[str] = []

        # Extract scores
        timeline_score = results.get("timeline_score", 100)
        authenticity_score = results.get("authenticity_score", 100)
        skill_evidence_score = results.get("skill_evidence_score", 100)
        career_growth_score = results.get("career_growth_score", 100)
        project_complexity_score = results.get("project_complexity_score", 100)
        
        # 1. Timeline Explanation
        timeline_issues = results.get("timeline_issues", [])
        if timeline_score >= 90:
            explanations.append("Timeline verified; no significant employment gaps or overlapping jobs.")
        else:
            # Describe specific issues
            issue_types = {iss.get("type") for iss in timeline_issues}
            if "negative_duration" in issue_types:
                explanations.append("Timeline warning: Job history contains negative durations (start date after end date).")
            if "overlap" in issue_types:
                overlaps = [iss for iss in timeline_issues if iss.get("type") == "overlap"]
                if overlaps:
                    overlap_detail = overlaps[0].get("details", {})
                    explanations.append(f"Timeline overlap detected between {overlap_detail.get('company_1')} and {overlap_detail.get('company_2')}.")
            if "gap" in issue_types:
                gaps = [iss for iss in timeline_issues if iss.get("type") == "gap"]
                if gaps:
                    gap_detail = gaps[0].get("details", {})
                    explanations.append(f"Unexplained employment gap of {gap_detail.get('gap_days')} days detected.")
            if "unrealistic_internship" in issue_types:
                explanations.append("Timeline flags: Some internship durations appear unrealistically long.")

        # 2. Authenticity Explanation
        authenticity_flags = results.get("authenticity_flags", [])
        if authenticity_score >= 90:
            explanations.append("High confidence in resume authenticity; text patterns match expected professional profiles.")
        else:
            flag_types = {flag.get("type") for flag in authenticity_flags}
            if "impossible_experience" in flag_types:
                impossibles = [f for f in authenticity_flags if f.get("type") == "impossible_experience"]
                if impossibles:
                    imp_det = impossibles[0].get("details", {})
                    explanations.append(f"Authenticity warning: claimed {imp_det.get('technology')} experience prior to its official release year ({imp_det.get('release_year')}).")
            if "skill_inflation" in flag_types:
                explanations.append(f"Potential skill inflation flagged (candidate claimed {len(candidate.get('skills', []))} skills).")
            if "duplicate_project" in flag_types or "repeated_description" in flag_types:
                explanations.append("Duplicate project titles or copied description blocks detected within the resume.")
            if "buzzword_stuffing" in flag_types:
                explanations.append("High density of generic buzzwords detected, suggesting resume padding.")

        # 3. Skill Evidence Explanation
        evidenced_skills = results.get("evidenced_skills", [])
        weak_skills = results.get("weak_skills", [])
        
        if skill_evidence_score >= 80:
            top_skills = evidenced_skills[:3]
            skills_str = ", ".join(top_skills) if top_skills else "core tech stack"
            explanations.append(f"Excellent {skills_str} evidence verified across projects, experience, and open source.")
        elif skill_evidence_score >= 50:
            if evidenced_skills:
                explanations.append(f"Solid evidence verified for {', '.join(evidenced_skills[:2])}, but weaker in other areas.")
            else:
                explanations.append("Moderate skill evidence overall; skills are listed but lack detailed project descriptions.")
        else:
            explanations.append("Low overall skill evidence; claimed technical skills are not backed by experience or projects.")
            
        if weak_skills:
            explanations.append(f"Limited evidence found for claimed skills: {', '.join(weak_skills[:3])}.")

        # 4. Career Growth Explanation
        total_exp = results.get("total_experience_years", 0.0)
        avg_tenure = results.get("average_tenure_years", 0.0)
        if career_growth_score >= 80:
            explanations.append(f"Consistent career growth and progression pace over {total_exp:.1f} years.")
        else:
            if avg_tenure > 0 and avg_tenure < 1.5:
                explanations.append(f"Short average tenure of {avg_tenure:.1f} years suggests job stability or retention risk.")
            elif total_exp > 0:
                explanations.append(f"Career levels have remained static over {total_exp:.1f} years of experience.")

        # 5. Project Complexity Explanation
        project_complexity_details = results.get("project_complexity_details", [])
        if project_complexity_score >= 70:
            # Extract common complex categories
            complex_cats = set()
            for p in project_complexity_details:
                for cat in p.get("matched_categories", []):
                    if cat in {"backend", "cloud", "machine_learning", "docker"}:
                        complex_cats.add(cat)
            cats_str = " and ".join(list(complex_cats)[:2]) if complex_cats else "backend/cloud architecture"
            explanations.append(f"Strong project complexity demonstrating hands-on experience with {cats_str}.")
        elif project_complexity_score >= 40:
            explanations.append("Projects cover standard web or frontend tasks with moderate technical breadth.")
        else:
            explanations.append("Projects appear simple, short, or lack technical complexity markers (APIs, Cloud, Databases).")

        # 6. Optional Metrics Additions
        if "t_shaped_score" in results:
            t_score = results["t_shaped_score"]
            primary_dom = results.get("primary_domain", "None")
            if t_score >= 75 and primary_dom != "None":
                explanations.append(f"Strong T-shaped skill distribution with specialization in {primary_dom.capitalize()}.")
        
        if "impact_density_score" in results:
            impact_score = results["impact_density_score"]
            if impact_score >= 75:
                explanations.append("Resume descriptions are highly impact-driven and focus on quantifiable achievements.")

        if "tech_stack_synergy_score" in results:
            synergy_score = results["tech_stack_synergy_score"]
            if synergy_score >= 80:
                explanations.append("Technologies mentioned form cohesive, industry-standard modern tech stack synergy.")

        if "academic_alignment_score" in results:
            academic_score = results["academic_alignment_score"]
            highest_deg = results.get("highest_degree", "None")
            if academic_score >= 85 and highest_deg != "None":
                explanations.append(f"Strong academic-professional alignment; credentials ({highest_deg}) correspond well with technology domain.")
            elif academic_score < 60:
                explanations.append("Notice: Academic background does not align strongly with the technical roles claimed, or advanced credentials lack supporting research evidence.")

        if "skill_recency_score" in results:
            recency_score = results["skill_recency_score"]
            if recency_score >= 80:
                explanations.append("Skills are highly active and demonstrate regular recency in recent years.")
            elif recency_score < 50:
                explanations.append("Warning: High skill decay rate; primary skills have not been actively used in recent projects or roles.")

        # Fallback if no bullet points generated
        if not explanations:
            explanations.append("Resume parsed successfully; scores suggest standard candidate profile with average indicators.")

        return explanations

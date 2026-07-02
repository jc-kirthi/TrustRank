"""
Main Orchestration Pipeline.
Integrates all validators and scorers to process parsed candidate profiles
and generate candidate scores, confidence scores, and reasoning explanations.
"""
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List

from member3.validators.timeline_validator import TimelineValidator
from member3.validators.authenticity_checker import AuthenticityChecker
from member3.scoring.skill_evidence import SkillEvidenceScorer
from member3.scoring.career_growth import CareerGrowthScorer
from member3.scoring.project_complexity import ProjectComplexityScorer
from member3.scoring.confidence_score import ConfidenceScoreGenerator
from member3.reasoning.explanation_generator import ExplanationGenerator

# Import optional innovative modules
from member3.scoring.t_shaped_skills import TShapedSkillsScorer
from member3.scoring.career_acceleration import CareerAccelerationScorer
from member3.scoring.tech_stack_synergy import TechStackSynergyScorer
from member3.scoring.impact_density import ImpactDensityScorer
from member3.scoring.transition_coherence import TransitionCoherenceScorer
from member3.scoring.academic_alignment import AcademicAlignmentScorer
from member3.scoring.skill_recency import SkillRecencyScorer

logger = logging.getLogger(__name__)

class CandidateRankingPipeline:
    """
    Main evaluation pipeline that parses a candidate JSON and generates standard and confidence scores.
    """
    def __init__(self):
        self.timeline_val = TimelineValidator()
        self.authenticity_chk = AuthenticityChecker()
        self.skill_scorer = SkillEvidenceScorer()
        self.growth_scorer = CareerGrowthScorer()
        self.complexity_scorer = ProjectComplexityScorer()
        self.confidence_gen = ConfidenceScoreGenerator()
        self.explanation_gen = ExplanationGenerator()

        # Optional Innovative Scorers
        self.t_shaped_scorer = TShapedSkillsScorer()
        self.acceleration_scorer = CareerAccelerationScorer()
        self.synergy_scorer = TechStackSynergyScorer()
        self.impact_scorer = ImpactDensityScorer()
        self.transition_scorer = TransitionCoherenceScorer()
        self.academic_scorer = AcademicAlignmentScorer()
        self.recency_scorer = SkillRecencyScorer()

    def process_candidate(self, candidate_json: Dict[str, Any], evaluation_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Orchestrates candidate scoring and verification.
        Returns:
            Dict matching output specifications:
            {
                "timeline_score": float,
                "authenticity_score": float,
                "skill_evidence_score": float,
                "career_growth_score": float,
                "project_complexity_score": float,
                "confidence_score": float,
                "reasoning": List[str]
            }
        """
        if evaluation_date is None:
            evaluation_date = datetime.now()

        # Enforce defaults for missing sections to prevent crashes
        candidate = {
            "contact": candidate_json.get("contact", {}),
            "skills": candidate_json.get("skills", []),
            "experience": candidate_json.get("experience", []),
            "projects": candidate_json.get("projects", []),
            "education": candidate_json.get("education", []),
            "certifications": candidate_json.get("certifications", []),
            "achievements": candidate_json.get("achievements", []),
            "publications": candidate_json.get("publications", []),
            "hackathons": candidate_json.get("hackathons", []),
            "github": candidate_json.get("github", []),
            "open_source": candidate_json.get("open_source", [])
        }

        # 1. Timeline Validation
        timeline_res = self.timeline_val.validate(candidate["experience"], evaluation_date)
        timeline_score = timeline_res["timeline_score"]

        # 2. Authenticity Verification
        authenticity_res = self.authenticity_chk.check(candidate, evaluation_date)
        authenticity_score = authenticity_res["authenticity_score"]

        # 3. Skill Evidence Scorer
        evidence_res = self.skill_scorer.calculate_score(candidate)
        skill_evidence_score = evidence_res["skill_evidence_score"]

        # 4. Career Growth Scorer
        growth_res = self.growth_scorer.calculate_score(candidate, evaluation_date)
        career_growth_score = growth_res["career_growth_score"]

        # 5. Project Complexity Scorer
        complexity_res = self.complexity_scorer.calculate_score(candidate)
        project_complexity_score = complexity_res["project_complexity_score"]

        # 6. Optional Scoring Metrics Calculation
        t_shaped_res = self.t_shaped_scorer.calculate_score(candidate)
        acceleration_res = self.acceleration_scorer.calculate_score(candidate, evaluation_date)
        synergy_res = self.synergy_scorer.calculate_score(candidate)
        impact_res = self.impact_scorer.calculate_score(candidate)
        transition_res = self.transition_scorer.calculate_score(candidate, evaluation_date)
        academic_res = self.academic_scorer.calculate_score(candidate)
        recency_res = self.recency_scorer.calculate_score(candidate, evaluation_date)

        optional_scores = {
            "t_shaped_score": t_shaped_res["t_shaped_score"],
            "career_acceleration_score": acceleration_res["career_acceleration_score"],
            "tech_stack_synergy_score": synergy_res["tech_stack_synergy_score"],
            "impact_density_score": impact_res["impact_density_score"],
            "transition_coherence_score": transition_res["transition_coherence_score"],
            "academic_alignment_score": academic_res["academic_alignment_score"],
            "skill_recency_score": recency_res["skill_recency_score"]
        }

        # 7. Confidence Score Aggregator (Includes non-linear penalties and optional score adjustments)
        confidence_res = self.confidence_gen.calculate(
            timeline_score=timeline_score,
            authenticity_score=authenticity_score,
            skill_evidence_score=skill_evidence_score,
            career_growth_score=career_growth_score,
            project_complexity_score=project_complexity_score,
            optional_scores=optional_scores
        )
        confidence_score = confidence_res["confidence_score"]

        # Gather context mapping for reasoning generation
        all_results = {
            "timeline_score": timeline_score,
            "timeline_issues": timeline_res["issues"],
            
            "authenticity_score": authenticity_score,
            "authenticity_flags": authenticity_res["flags"],
            
            "skill_evidence_score": skill_evidence_score,
            "evidenced_skills": evidence_res["evidenced_skills"],
            "weak_skills": evidence_res["weak_skills"],
            
            "career_growth_score": career_growth_score,
            "average_tenure_years": growth_res["average_tenure_years"],
            "total_experience_years": growth_res["total_experience_years"],
            
            "project_complexity_score": project_complexity_score,
            "project_complexity_details": complexity_res["project_details"],
            
            "confidence_score": confidence_score,
            
            # Optional metrics data
            "t_shaped_score": t_shaped_res["t_shaped_score"],
            "primary_domain": t_shaped_res["primary_domain"],
            "impact_density_score": impact_res["impact_density_score"],
            "tech_stack_synergy_score": synergy_res["tech_stack_synergy_score"],
            "transition_coherence_score": transition_res["transition_coherence_score"],
            "academic_alignment_score": academic_res["academic_alignment_score"],
            "skill_recency_score": recency_res["skill_recency_score"]
        }

        # 8. AI Explanations Generator
        reasoning = self.explanation_gen.generate_explanations(all_results, candidate)

        # Build output structure
        return {
            "timeline_score": timeline_score,
            "authenticity_score": authenticity_score,
            "skill_evidence_score": skill_evidence_score,
            "career_growth_score": career_growth_score,
            "project_complexity_score": project_complexity_score,
            "confidence_score": confidence_score,
            "reasoning": reasoning
        }

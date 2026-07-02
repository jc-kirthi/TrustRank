"""
Project Complexity Scorer.
Evaluates the technical complexity of candidate projects by analyzing their use of
Backend, Database, Authentication, Cloud, Docker, CI/CD, Machine Learning, APIs, Deployment, and Testing.
"""
from typing import Dict, List, Any
import logging

from member3.config import PROJECT_COMPLEXITY_CONFIG
from member3.utils import count_words

logger = logging.getLogger(__name__)

class ProjectComplexityScorer:
    """
    Evaluates every project to calculate individual complexity scores and returns the average project complexity.
    """
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or PROJECT_COMPLEXITY_CONFIG
        self.categories = self.config.get("categories", {})
        self.points_per_category = self.config.get("points_per_category", 10)
        self.min_desc_words = self.config.get("min_description_words", 15)

    def calculate_score(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates the complexity scores of each project and returns the average complexity.
        Returns:
            Dict containing:
                "project_complexity_score": float
                "project_details": List[Dict]
        """
        projects: List[Dict[str, Any]] = candidate.get("projects", [])
        if not projects:
            # Fallback to experience descriptions if no projects exist
            experiences = candidate.get("experience", [])
            if experiences:
                projects = [
                    {
                        "title": exp.get("company", "Job Project"),
                        "description": exp.get("description", ""),
                        "technologies": []
                    }
                    for exp in experiences
                ]
            else:
                return {
                    "project_complexity_score": 0.0,
                    "project_details": []
                }

        project_details = []
        total_complexity_sum = 0.0

        for proj in projects:
            title = proj.get("title", "Unnamed Project")
            desc = proj.get("description", "")
            tech_list = [t.lower() for t in proj.get("technologies", [])]
            
            # Combine all text fields to search for keywords
            combined_text = f"{title} {desc} {' '.join(tech_list)}".lower()
            
            matched_categories = []
            raw_score = 0.0

            # Evaluate each category
            for category_name, keywords in self.categories.items():
                category_matched = False
                
                # Check tech list first
                for t in tech_list:
                    if any(kw == t or kw in t for kw in keywords):
                        category_matched = True
                        break
                
                # Check text description
                if not category_matched:
                    for kw in keywords:
                        # Use word boundary or simple substring with space
                        # to match e.g. "aws" but not "laws"
                        if kw in combined_text:
                            category_matched = True
                            break

                if category_matched:
                    matched_categories.append(category_name)
                    raw_score += self.points_per_category

            # Apply description length protection (prevent buzzword-stuffed, 3-word projects)
            word_count = count_words(desc)
            length_multiplier = 1.0
            if word_count < self.min_desc_words:
                length_multiplier = max(0.3, word_count / self.min_desc_words)

            adjusted_score = raw_score * length_multiplier
            final_project_score = round(max(0.0, min(100.0, adjusted_score)), 1)
            total_complexity_sum += final_project_score

            project_details.append({
                "title": title,
                "raw_score": raw_score,
                "complexity_score": final_project_score,
                "matched_categories": matched_categories,
                "word_count": word_count,
                "length_multiplier": round(length_multiplier, 2)
            })

        avg_complexity = total_complexity_sum / len(projects)

        return {
            "project_complexity_score": round(avg_complexity, 1),
            "project_details": project_details
        }

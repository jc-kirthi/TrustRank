"""
Unit and Integration Tests for the Candidate Ranking Pipeline.
Verifies the scores, authenticity checks, timeline validators, and optional innovative scoring metrics.
"""
import unittest
from datetime import datetime
from member3.pipeline import CandidateRankingPipeline

class TestCandidateRankingPipeline(unittest.TestCase):
    def setUp(self):
        self.pipeline = CandidateRankingPipeline()
        # Set a fixed evaluation date to make date computations deterministic
        self.eval_date = datetime(2026, 7, 2)

    def test_empty_candidate(self):
        """
        Verifies that an empty candidate profile does not crash the pipeline
        and returns reasonable baseline/zeroed scores.
        """
        candidate = {}
        res = self.pipeline.process_candidate(candidate, evaluation_date=self.eval_date)
        
        self.assertEqual(res["timeline_score"], 100.0)
        self.assertEqual(res["authenticity_score"], 90.0)  # Lacks contact details only (-10)
        self.assertEqual(res["skill_evidence_score"], 0.0)
        self.assertEqual(res["career_growth_score"], 0.0)
        self.assertEqual(res["project_complexity_score"], 0.0)
        self.assertGreater(len(res["reasoning"]), 0)
        self.assertIn("timeline_score", res)
        self.assertIn("confidence_score", res)

    def test_healthy_candidate(self):
        """
        Verifies scoring for a high-quality candidate with clear growth,
        evidenced skills, authentic projects, and consistent timelines.
        """
        candidate = {
            "contact": {
                "email": "jane.doe@example.com",
                "phone": "+1234567890",
                "github": "github.com/janedoe"
            },
            "skills": ["Python", "FastAPI", "Docker", "PostgreSQL", "React"],
            "experience": [
                {
                    "company": "Tech Corp",
                    "title": "Software Engineer",
                    "start_date": "June 2021",
                    "end_date": "June 2023",
                    "description": "Developed backend microservices using Python and FastAPI. Managed databases with PostgreSQL. Integrated frontend features with React.",
                    "location": "Remote"
                },
                {
                    "company": "Innovate LLC",
                    "title": "Senior Software Engineer",
                    "start_date": "July 2023",
                    "end_date": "Present",
                    "description": "Led team of 5 building cloud platforms. Orchestrated containerization using Docker. Saved 20% in AWS costs.",
                    "location": "New York"
                }
            ],
            "projects": [
                {
                    "title": "E-Commerce Microservices",
                    "description": "Architected Python backend API using FastAPI and PostgreSQL, containerized with Docker. Designed for high scalability and secure operations.",
                    "technologies": ["Python", "FastAPI", "Docker", "PostgreSQL"]
                }
            ],
            "education": [
                {
                    "school": "State University",
                    "degree": "Bachelor of Science",
                    "major": "Computer Science",
                    "end_date": "May 2021"
                }
            ],
            "github": ["Python microservices repo", "FastAPI contribution"],
            "certifications": ["AWS Certified Developer"]
        }

        res = self.pipeline.process_candidate(candidate, evaluation_date=self.eval_date)
        
        self.assertEqual(res["timeline_score"], 100.0)  # Clean chronological timeline
        self.assertEqual(res["authenticity_score"], 100.0)  # Authentic stack and contact info
        self.assertGreaterEqual(res["skill_evidence_score"], 70.0)  # Multi-source evidence
        self.assertGreaterEqual(res["career_growth_score"], 80.0)  # Mid -> Senior growth
        self.assertGreaterEqual(res["project_complexity_score"], 30.0)  # Has backend, db, docker, APIs
        self.assertGreaterEqual(res["confidence_score"], 80.0)
        self.assertTrue(any("timeline verified" in r.lower() or "no significant" in r.lower() for r in res["reasoning"]))

    def test_invalid_timeline_candidate(self):
        """
        Tests timeline validator warnings for overlaps, future dates, and negative durations.
        """
        candidate = {
            "contact": {"email": "tim@example.com", "phone": "1234"},
            "skills": ["Python"],
            "experience": [
                {
                    "company": "Company A",
                    "title": "Intern",
                    "start_date": "Jan 2022",
                    "end_date": "Dec 2022",
                    "description": "Wrote scripts."
                },
                # Overlap with Company A (starts July 2022, before Dec 2022)
                {
                    "company": "Company B",
                    "title": "Developer",
                    "start_date": "July 2022",
                    "end_date": "June 2023",
                    "description": "Developed features."
                },
                # Negative duration job
                {
                    "company": "Company C",
                    "title": "Developer",
                    "start_date": "Dec 2025",
                    "end_date": "Jan 2024",
                    "description": "Time traveling."
                }
            ],
            "projects": []
        }

        res = self.pipeline.process_candidate(candidate, evaluation_date=self.eval_date)
        self.assertLess(res["timeline_score"], 70.0)  # Penalty for overlap and negative duration

    def test_authenticity_issues_candidate(self):
        """
        Tests authenticity check flags for impossible technology experience,
        skill inflation, and duplicate project descriptions.
        """
        candidate = {
            "contact": {},  # Missing contact details (-10)
            # Skill inflation (> 30 skills) (-15)
            "skills": [f"Skill_{i}" for i in range(35)],
            "experience": [
                {
                    "company": "Ancient Corp",
                    "title": "Developer",
                    "start_date": "June 2010",
                    "end_date": "June 2012",
                    # Claiming FastAPI (released in 2018) in 2010 (-25)
                    "description": "Built backend systems using FastAPI and Python."
                }
            ],
            "projects": [
                {
                    "title": "Duplicate A",
                    "description": "This is a duplicate description block for testing duplicated projects.",
                    "technologies": []
                },
                {
                    "title": "Duplicate B",
                    # Identical description to Duplicate A (-20)
                    "description": "This is a duplicate description block for testing duplicated projects.",
                    "technologies": []
                }
            ]
        }

        res = self.pipeline.process_candidate(candidate, evaluation_date=self.eval_date)
        
        self.assertLessEqual(res["authenticity_score"], 40.0)
        # Verify non-linear penalty is applied to confidence score
        self.assertLessEqual(res["confidence_score"], 50.0)

if __name__ == "__main__":
    unittest.main()

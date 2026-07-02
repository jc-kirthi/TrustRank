"""
Configuration settings, weights, and thresholds for the candidate ranking pipeline.
"""
from typing import Dict, List, Set, Any

# NLP Configuration
SPACY_MODEL: str = "en_core_web_sm"

# Timeline Validator Settings
TIMELINE_CONFIG: Dict[str, Any] = {
    "max_allowed_gap_days": 180,      # Gaps longer than 180 days are penalized
    "max_internship_duration_days": 365,  # Internships > 1 year are flagged as unrealistic
    "allow_overlapping_jobs": False,
    "penalties": {
        "invalid_date": 15,
        "future_date": 10,
        "negative_duration": 25,
        "overlap_significant": 20,     # Significant overlap (> 30 days)
        "overlap_minor": 5,           # Minor overlap (<= 30 days)
        "employment_gap": 8,           # Penalty per long gap (max 24)
        "unrealistic_internship": 15,
    }
}

# Authenticity Checker Settings
AUTHENTICITY_CONFIG: Dict[str, Any] = {
    "max_skills_count": 30,           # More than 30 skills is considered inflated
    "buzzword_ratio_threshold": 0.15, # Max proportion of buzzwords to total words
    "min_project_similarity_threshold": 0.85,
    "min_description_similarity_threshold": 0.85,
    # Hard bounds for impossible years of experience (tech release dates)
    "tech_release_years": {
        "fastapi": 2018,
        "kubernetes": 2014,
        "docker": 2013,
        "react": 2013,
        "pytorch": 2016,
        "tensorflow": 2015,
        "rust": 2015,
        "go": 2009,
        "flutter": 2017,
        "nextjs": 2016,
        "tailwind": 2017,
        "transformers": 2019,
    },
    "buzzwords": {
        "synergy", "disrupt", "leverage", "cutting-edge", "revolutionary", 
        "blockchain", "next-gen", "paradigm shift", "world-class", "guru", 
        "ninja", "rockstar", "hyper-growth", "game-changer", 
        "transformational", "strategic alignment", "pioneered", "optimized"
    },
    "penalties": {
        "skill_inflation": 15,
        "buzzword_stuffing": 15,
        "duplicate_projects": 20,
        "impossible_experience": 25,
        "repeated_descriptions": 20,
        "missing_contact_info": 10
    }
}

# Skill Evidence Settings
SKILL_EVIDENCE_CONFIG: Dict[str, Any] = {
    # Weights for different sections when verifying a skill
    "source_weights": {
        "github": 1.0,
        "open_source": 1.0,
        "publications": 0.9,
        "experience": 0.8,
        "hackathons": 0.7,
        "projects": 0.6,
        "certifications": 0.4,
        "achievements": 0.4
    },
    "min_mentions_for_depth": 2, # Number of mentions across sources to be considered "deep"
}

# Career Growth Settings
ROLE_HIERARCHY: Dict[str, int] = {
    "intern": 1,
    "junior": 2,
    "associate": 2,
    "mid": 3,
    "software engineer": 3,
    "developer": 3,
    "senior": 4,
    "lead": 5,
    "principal": 6,
    "manager": 6,
    "director": 7,
    "vp": 8,
    "cto": 8,
    "cio": 8
}

CAREER_GROWTH_CONFIG: Dict[str, Any] = {
    "target_average_tenure_years": 2.0,  # Below 1.0 year average tenure gets penalized
    "role_hierarchy": ROLE_HIERARCHY,
    "weights": {
        "title_progression": 0.35,
        "promotion_frequency": 0.25,
        "tenure_stability": 0.20,
        "leadership_roles": 0.20
    }
}

# Project Complexity Settings
PROJECT_COMPLEXITY_CONFIG: Dict[str, Any] = {
    "categories": {
        "backend": ["django", "flask", "fastapi", "spring boot", "express", "nest.js", "node.js", "go", "gunicorn", "celery"],
        "database": ["postgresql", "postgres", "mysql", "mongodb", "redis", "cassandra", "sqlite", "dynamodb", "elasticsearch", "neo4j"],
        "authentication": ["jwt", "oauth", "auth0", "firebase auth", "bcrypt", "passport", "keycloak", "ldap"],
        "cloud": ["aws", "azure", "gcp", "lambda", "s3", "ec2", "rds", "cloudrun", "ecs", "eks"],
        "docker": ["docker", "docker-compose", "kubernetes", "k8s", "helm", "podman"],
        "cicd": ["github actions", "gitlab ci", "jenkins", "circleci", "travis", "argo cd"],
        "machine_learning": ["pytorch", "tensorflow", "keras", "scikit-learn", "sklearn", "huggingface", "transformers", "openai", "llm", "langchain", "pandas", "numpy"],
        "apis": ["rest", "graphql", "grpc", "websockets", "soap", "fastapi"],
        "deployment": ["vercel", "heroku", "netlify", "terraform", "ansible", "nginx", "apache"],
        "testing": ["pytest", "unittest", "jest", "cypress", "selenium", "mocha", "playwright"]
    },
    "points_per_category": 10,  # Max 100 if all 10 categories are checked
    "min_description_words": 15
}

# Confidence Score Settings
CONFIDENCE_SCORE_CONFIG: Dict[str, Any] = {
    "weights": {
        "timeline_score": 0.20,
        "authenticity_score": 0.30,
        "skill_evidence_score": 0.20,
        "career_growth_score": 0.15,
        "project_complexity_score": 0.15
    },
    # If authenticity falls below these thresholds, apply non-linear multiplier penalty to confidence
    "authenticity_penalties": [
        {"threshold": 80, "multiplier": 0.9},
        {"threshold": 60, "multiplier": 0.7},
        {"threshold": 40, "multiplier": 0.4}
    ]
}

# Innovative Metric: T-Shaped Skills
T_SHAPED_SKILLS_CONFIG: Dict[str, Any] = {
    "skill_domains": {
        "frontend": ["react", "vue", "angular", "html", "css", "javascript", "typescript", "tailwind", "next.js", "nuxt", "svelte"],
        "backend": ["python", "django", "flask", "fastapi", "node.js", "express", "go", "java", "spring", "c#", "net", "ruby", "rails", "php"],
        "devops_cloud": ["aws", "azure", "gcp", "docker", "kubernetes", "jenkins", "terraform", "ansible", "github actions", "ci/cd"],
        "data_ml": ["pytorch", "tensorflow", "pandas", "numpy", "scikit-learn", "sql", "spark", "hadoop", "bi", "tableau", "keras", "opencv", "nltk", "spacy"],
        "mobile": ["react native", "flutter", "swift", "kotlin", "android", "ios", "objective-c"]
    },
    "breadth_weight": 0.4,
    "depth_weight": 0.6
}

# Innovative Metric: Tech Stack Synergy
TECH_STACK_SYNERGIES: List[Set[str]] = [
    {"react", "node.js", "mongodb", "express"},  # MERN
    {"fastapi", "postgresql", "react", "docker"}, # Modern Fullstack Python/JS
    {"django", "postgresql", "celery", "redis"},  # Python heavy backend
    {"pytorch", "transformers", "numpy", "pandas"}, # AI/ML
    {"kubernetes", "docker", "terraform", "github actions"}, # DevOps
    {"java", "spring boot", "mysql", "docker"}, # Enterprise Java
]

TECH_STACK_SYNERGY_CONFIG: Dict[str, Any] = {
    "synergies": TECH_STACK_SYNERGIES,
    "synergy_bonus": 15,  # Points added per matching stack synergy group
    "max_synergy_score": 100
}

# Innovative Metric: Impact Density
IMPACT_DENSITY_CONFIG: Dict[str, Any] = {
    "action_verbs": {
        "design", "build", "optimize", "reduce", "increase", "lead", "manage", 
        "implement", "develop", "streamline", "scale", "automate", "architect",
        "save", "create", "drive", "orchestrate", "launch", "deliver"
    },
    "numeric_regex": r"\b(?:\d+%|\$\d+(?:\s*[kKmMbB])?|\d+\s*(?:x|X|percent|users|customers|servers|jobs|requests|seconds|ms))\b",
    "weights": {
        "verb_presence": 0.4,
        "metric_presence": 0.6
    }
}

# Innovative Metric: Transition Coherence
TRANSITION_COHERENCE_CONFIG: Dict[str, Any] = {
    "max_cliff_jumps": 2, # Maximum number of jobs under 1 year allowed before penalty
    "cliff_jump_penalty": 15,
    "semantic_similarity_threshold": 0.25
}

# Member 3 + Member 4 consolidated ranking weights
FINAL_SCORE_WEIGHTS: Dict[str, float] = {
    "semantic_score": 0.40,
    "skill_match": 0.20,
    "skill_evidence": 0.10,
    "career_growth": 0.10,
    "timeline": 0.05,
    "authenticity": 0.05,
    "project_complexity": 0.05,
    "confidence": 0.05
}

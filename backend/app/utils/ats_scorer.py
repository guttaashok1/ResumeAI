import re
from typing import List


# Common ATS keywords by role category
ROLE_KEYWORDS: dict[str, List[str]] = {
    "software engineer": [
        "python", "java", "javascript", "typescript", "react", "node.js", "sql",
        "git", "api", "rest", "microservices", "docker", "kubernetes", "ci/cd",
        "agile", "scrum", "unit testing", "code review", "algorithms", "data structures",
    ],
    "data scientist": [
        "python", "machine learning", "deep learning", "tensorflow", "pytorch",
        "pandas", "numpy", "scikit-learn", "sql", "statistics", "data analysis",
        "visualization", "jupyter", "r", "nlp", "computer vision", "a/b testing",
    ],
    "product manager": [
        "roadmap", "stakeholders", "agile", "scrum", "user stories", "kpis",
        "analytics", "a/b testing", "go-to-market", "requirements", "backlog",
        "cross-functional", "launch", "okrs", "market research", "prioritization",
    ],
    "marketing manager": [
        "seo", "sem", "google ads", "facebook ads", "content marketing", "email marketing",
        "analytics", "conversion", "ctr", "roi", "brand", "social media", "campaigns",
        "copywriting", "crm", "hubspot", "salesforce", "lead generation",
    ],
    "sdet": [
        "selenium", "cypress", "playwright", "appium", "pytest", "junit", "testng",
        "test automation", "automation framework", "test framework", "test strategy",
        "api testing", "performance testing", "load testing", "regression testing",
        "integration testing", "end-to-end testing", "bdd", "tdd",
        "java", "python", "javascript", "ci/cd", "jenkins", "github actions",
        "agile", "scrum", "quality assurance", "test planning", "test design",
        "defect tracking", "jira", "bug reporting", "test coverage",
        "rest assured", "postman", "docker", "kubernetes",
    ],
    "qa engineer": [
        "selenium", "cypress", "playwright", "pytest", "junit",
        "test automation", "manual testing", "regression testing",
        "api testing", "performance testing", "load testing",
        "java", "python", "javascript", "ci/cd", "jenkins",
        "agile", "scrum", "quality assurance", "test planning",
        "defect tracking", "jira", "bug reporting", "test coverage",
        "postman", "rest assured", "bdd", "tdd",
    ],
    "default": [
        "leadership", "communication", "teamwork", "problem solving", "analytical",
        "project management", "stakeholder", "results", "growth", "strategy",
    ],
}


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s/.]", " ", text.lower())


def _extract_keywords_from_text(text: str) -> set[str]:
    normalized = _normalize(text)
    words = set(normalized.split())
    # also extract 2-word phrases
    tokens = normalized.split()
    phrases = {f"{tokens[i]} {tokens[i+1]}" for i in range(len(tokens) - 1)}
    return words | phrases


def _get_role_keywords(target_roles: List[str]) -> List[str]:
    keywords: set[str] = set()
    for role in target_roles:
        role_lower = role.lower()
        matched = False
        for key, kws in ROLE_KEYWORDS.items():
            if key in role_lower or role_lower in key:
                keywords.update(kws)
                matched = True
        if not matched:
            keywords.update(ROLE_KEYWORDS["default"])
    return list(keywords)


def calculate_ats_score(resume_text: str, target_roles: List[str]) -> float:
    if not resume_text.strip():
        return 0.0

    keywords = _get_role_keywords(target_roles)
    if not keywords:
        return 0.0

    resume_phrases = _extract_keywords_from_text(resume_text)
    matched = sum(1 for kw in keywords if kw.lower() in resume_phrases)
    score = (matched / len(keywords)) * 100
    return round(min(score, 100.0), 1)


def calculate_ats_score_from_keywords(resume_text: str, keywords: List[str]) -> float:
    if not resume_text.strip() or not keywords:
        return 0.0
    resume_phrases = _extract_keywords_from_text(resume_text)
    matched = sum(1 for kw in keywords if kw.lower() in resume_phrases)
    score = (matched / len(keywords)) * 100
    return round(min(score, 100.0), 1)

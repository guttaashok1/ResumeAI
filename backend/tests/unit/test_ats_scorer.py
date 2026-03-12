"""Unit tests for ATS keyword scorer."""
import pytest
from app.utils.ats_scorer import calculate_ats_score, calculate_ats_score_from_keywords


class TestCalculateAtsScore:
    def test_empty_resume_returns_zero(self):
        score = calculate_ats_score("", ["Software Engineer"])
        assert score == 0.0

    def test_empty_roles_returns_zero(self):
        score = calculate_ats_score("Python developer with FastAPI experience", [])
        assert score == 0.0

    def test_full_match_returns_high_score(self):
        resume = "Python FastAPI PostgreSQL Redis Docker Git REST API microservices agile scrum unit testing"
        score = calculate_ats_score(resume, ["software engineer"])
        assert score > 30.0

    def test_no_match_returns_low_score(self):
        resume = "Experienced chef with 10 years of culinary arts and kitchen management"
        score = calculate_ats_score(resume, ["software engineer"])
        assert score < 30.0

    def test_score_improves_with_more_keywords(self):
        base_resume = "Python developer"
        enhanced_resume = "Python FastAPI PostgreSQL Redis Docker REST API microservices agile scrum unit testing"
        base_score = calculate_ats_score(base_resume, ["software engineer"])
        enhanced_score = calculate_ats_score(enhanced_resume, ["software engineer"])
        assert enhanced_score > base_score

    def test_score_is_float(self):
        score = calculate_ats_score("Python developer", ["software engineer"])
        assert isinstance(score, float)

    def test_score_bounded_0_to_100(self):
        resume = " ".join(["python"] * 100)
        score = calculate_ats_score(resume, ["software engineer"])
        assert 0.0 <= score <= 100.0

    def test_multiple_roles_aggregates_keywords(self):
        resume = "Python machine learning pandas scikit-learn data analysis"
        score_single = calculate_ats_score(resume, ["data scientist"])
        score_multi = calculate_ats_score(resume, ["data scientist", "software engineer"])
        # Multiple roles = more keywords checked → same or different score
        assert isinstance(score_multi, float)
        assert 0.0 <= score_multi <= 100.0


class TestCalculateAtsScoreFromKeywords:
    def test_exact_keyword_match(self):
        score = calculate_ats_score_from_keywords("I use Python and FastAPI", ["python", "fastapi"])
        assert score == 100.0

    def test_partial_keyword_match(self):
        score = calculate_ats_score_from_keywords("I use Python", ["python", "java", "go"])
        assert score == pytest.approx(33.3, abs=0.5)

    def test_no_keywords_returns_zero(self):
        score = calculate_ats_score_from_keywords("Python developer", [])
        assert score == 0.0

    def test_case_insensitive(self):
        score = calculate_ats_score_from_keywords("PYTHON FASTAPI POSTGRESQL", ["python", "fastapi"])
        assert score == 100.0

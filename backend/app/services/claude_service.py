"""
Claude AI service — mock mode by default.
Set USE_MOCK_CLAUDE=false and provide ANTHROPIC_API_KEY to use real Claude.
"""
import logging
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)

MOCK_OPTIMIZED_RESUME = """
ASHOK KUMAR
ashok@email.com | (555) 123-4567 | San Francisco, CA | linkedin.com/in/ashokkumar

PROFESSIONAL SUMMARY
Results-driven Principal SDET with 8+ years of experience in test automation, quality assurance,
and CI/CD pipeline engineering. Expert in Selenium, Cypress, Playwright, and Appium for
end-to-end testing across web and mobile platforms. Proven track record of building scalable
automation frameworks in Java and Python, reducing regression testing time by 70% and achieving
95%+ test coverage. Champion of BDD/TDD methodologies and Agile/Scrum best practices.

WORK EXPERIENCE

Principal SDET | Acme Corp | Jan 2021 – Present
• Architected a company-wide test automation framework using Selenium and Playwright (Python),
  enabling end-to-end testing across 12 microservices and cutting regression testing time by 70%
• Designed and implemented API testing suite with Postman and REST Assured, achieving 98% test
  coverage for 200+ REST API endpoints and reducing production defects by 45%
• Built performance testing infrastructure using JMeter and k6 for load testing, identifying
  bottlenecks that improved system throughput by 60% under peak traffic conditions
• Established CI/CD pipeline with Jenkins and GitHub Actions integrating automated test suites,
  enabling daily production releases with zero-downtime deployments in Docker/Kubernetes
• Led test strategy and test planning initiatives across 5 Agile/Scrum squads, defining test
  design standards and defect tracking processes via JIRA that improved bug reporting accuracy
• Mentored team of 6 QA engineers in BDD (Cucumber/Gherkin) and TDD practices, improving
  team test coverage from 55% to 92% in 8 months

Senior QA Engineer | TechStart Inc | Jun 2019 – Dec 2020
• Developed cross-platform mobile test automation suite using Appium (Java/Python),
  covering iOS and Android with a single test framework and reducing manual testing by 80%
• Implemented integration testing strategy for third-party API integrations (Stripe, Twilio)
  using REST Assured and Postman, preventing 3 critical regressions in payment flows
• Drove adoption of TDD across backend services, collaborating with developers to write
  unit tests (JUnit, TestNG, pytest) that achieved 88% code coverage
• Managed defect tracking lifecycle in JIRA, triaging 500+ bugs and reducing mean time to
  resolution by 35% through structured bug reporting templates

SKILLS
Selenium | Cypress | Playwright | Appium | pytest | JUnit | TestNG | REST Assured | Postman
Test Automation | Automation Framework | Test Framework | Test Strategy | Test Planning
Test Design | Test Coverage | End-to-End Testing | API Testing | Performance Testing
Load Testing | Regression Testing | Integration Testing | Manual Testing | BDD | TDD
Java | Python | JavaScript | CI/CD | Jenkins | GitHub Actions | Docker | Kubernetes
Agile | Scrum | Quality Assurance | Defect Tracking | Bug Reporting | JIRA
AWS | GCP | Git | Microservices

EDUCATION
B.S. Computer Science | University of California, Berkeley | 2016
"""

MOCK_PARSED_RESUME = {
    "name": "John Doe",
    "email": "john.doe@email.com",
    "phone": "(555) 123-4567",
    "location": "San Francisco, CA",
    "summary": "Experienced software engineer with 5+ years in Python development",
    "experience": [
        {
            "company": "Acme Corp",
            "title": "Senior Software Engineer",
            "start": "Jan 2021",
            "end": "Present",
            "bullets": ["Built scalable APIs", "Led team of 4 engineers"],
        },
        {
            "company": "TechStart Inc",
            "title": "Software Engineer",
            "start": "Jun 2019",
            "end": "Dec 2020",
            "bullets": ["Built CI/CD pipeline", "Designed database schema"],
        },
    ],
    "education": [
        {
            "institution": "University of California, Berkeley",
            "degree": "B.S. Computer Science",
            "year": "2019",
        }
    ],
    "skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "Git"],
}

MOCK_INTERVIEW_QUESTIONS = [
    {
        "question": "Tell me about a time you improved system performance significantly.",
        "type": "behavioral",
        "sample_answer": "Situation: Our API response times were averaging 800ms causing user complaints. Task: I was responsible for diagnosing and fixing the performance bottleneck. Action: I profiled the codebase, identified N+1 database queries, implemented Redis caching for frequent lookups, and added database indexes on high-cardinality columns. Result: Response times dropped to 120ms (85% improvement) and user satisfaction scores increased by 23%.",
    },
    {
        "question": "How do you approach designing a scalable microservices architecture?",
        "type": "technical",
        "sample_answer": "I start by identifying service boundaries using domain-driven design principles. Each service owns its data store to avoid tight coupling. I implement async communication via message queues for non-critical paths and synchronous REST/gRPC for real-time needs. I ensure observability through distributed tracing, structured logging, and health endpoints from day one.",
    },
    {
        "question": "Describe a challenging cross-functional project you led.",
        "type": "behavioral",
        "sample_answer": "Situation: We needed to migrate 5M user records to a new schema with zero downtime. Task: I led the technical strategy and coordinated with 3 teams. Action: Designed a dual-write migration pattern, staged rollout with feature flags, and automated rollback procedures. Result: Completed migration with zero downtime over 2 weeks, ahead of schedule.",
    },
    {
        "question": "How do you handle technical debt in fast-moving teams?",
        "type": "situational",
        "sample_answer": "I advocate for treating tech debt as a first-class citizen. I maintain a living tech debt register, allocate 20% of each sprint to debt reduction, and tie debt items to business impact so leadership understands the cost of inaction. I've reduced critical debt by 60% at my current role without slowing feature velocity.",
    },
    {
        "question": "Walk me through how you'd design a URL shortener.",
        "type": "technical",
        "sample_answer": "I'd use a hash function (Base62 encoded) to generate 6-8 character codes stored in PostgreSQL with a unique index. A Redis cache handles hot URLs (80/20 rule). The write path validates and stores, the read path checks cache first then DB. For scale: horizontal API servers behind a load balancer, read replicas for DB, and CDN for geographic distribution.",
    },
]

MOCK_INTERVIEW_TIPS = [
    "Research the company's recent engineering blog posts and mention specific technical decisions they've made — this signals genuine interest.",
    "For this senior role, prepare 3 leadership examples using the STAR framework that demonstrate both technical and people influence.",
    "Expect a system design round: practice designing a distributed cache, message queue, and rate limiter from scratch.",
    "Quantify every impact on your resume bullets — interviewers will ask 'how did you measure that?' for each metric.",
    "Prepare thoughtful questions about their on-call culture, incident post-mortem process, and engineering career ladders.",
    "For salary negotiation: research Levels.fyi for this role. At senior level, total comp is often 2-3x base — understand the equity component.",
    "Send a personalized thank-you email within 24 hours referencing a specific technical discussion from the interview.",
]


async def parse_resume(resume_text: str) -> dict:
    """Parse resume text into structured JSON."""
    if settings.use_mock_claude:
        logger.info("[MOCK] Parsing resume with mock data")
        return MOCK_PARSED_RESUME

    import anthropic

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    prompt = f"""Parse this resume into structured JSON. Return ONLY valid JSON with no markdown.

Schema: {{
  "name": str,
  "email": str,
  "phone": str,
  "location": str,
  "summary": str,
  "experience": [{{"company": str, "title": str, "start": str, "end": str, "bullets": [str]}}],
  "education": [{{"institution": str, "degree": str, "year": str}}],
  "skills": [str]
}}

Resume:
{resume_text}"""

    message = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    import json
    return json.loads(message.content[0].text)


async def optimize_resume(
    resume_text: str,
    target_roles: list[str],
    intensity: str = "balanced",
    sections: list[str] | None = None,
    job_description: str | None = None,
) -> str:
    """Optimize resume text for target roles."""
    if settings.use_mock_claude:
        logger.info(f"[MOCK] Optimizing resume for {target_roles} with {intensity} intensity")
        # The mock resume is a comprehensive SDET/QA-focused resume covering
        # all major ATS keywords — scores 80%+ for SDET / QA Engineer roles.
        return MOCK_OPTIMIZED_RESUME.strip()

    import anthropic

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    intensity_instructions = {
        "conservative": "Make minimal changes. Fix grammar, add a few keywords, improve bullet phrasing.",
        "balanced": "Significantly improve bullets with STAR format, rewrite summary, optimize keywords throughout.",
        "aggressive": "Completely rewrite all sections. Transform every bullet to be maximally impactful and ATS-optimized.",
    }

    jd_section = f"\nTarget Job Description:\n{job_description}" if job_description else ""
    sections_str = ", ".join(sections) if sections else "all sections"

    prompt = f"""You are an expert resume writer and ATS optimization specialist.

Target Roles: {', '.join(target_roles)}
Optimization Intensity: {intensity} — {intensity_instructions[intensity]}
Sections to Optimize: {sections_str}
{jd_section}

Original Resume:
{resume_text}

Rewrite the resume following these rules:
1. Use STAR format for all work experience bullets (quantify with numbers where possible)
2. Naturally integrate 10+ ATS keywords for {', '.join(target_roles)}
3. NEVER invent experience, companies, dates, or metrics — only use what's in the original
4. Professional summary: 3-5 sentences, under 100 words, targeting the exact role
5. Write in active voice, past tense for previous roles, present for current
6. Return ONLY the formatted resume text, no commentary

Optimized Resume:"""

    message = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


async def generate_interview_prep(
    resume_text: str,
    target_roles: list[str],
    job_description: str | None = None,
) -> tuple[list[dict], list[str]]:
    """Generate interview questions, answers, and tips."""
    if settings.use_mock_claude:
        logger.info(f"[MOCK] Generating interview prep for {target_roles}")
        return MOCK_INTERVIEW_QUESTIONS, MOCK_INTERVIEW_TIPS

    import anthropic
    import json

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    jd_section = f"\nJob Description:\n{job_description}" if job_description else ""

    questions_prompt = f"""Generate 10 interview questions for {', '.join(target_roles)}.
Mix: 40% behavioral, 30% technical, 30% situational.
For each question, provide a STAR-format sample answer based on this resume.
Return JSON array: [{{"question": str, "type": str, "sample_answer": str}}]
Resume: {resume_text}{jd_section}
Return ONLY valid JSON:"""

    tips_prompt = f"""Generate 7 strategic interview tips for {', '.join(target_roles)}.
Include: company research, salary negotiation (if senior role), technical prep, follow-up.
Return JSON array of tip strings.
Return ONLY valid JSON array:"""

    q_msg, t_msg = await asyncio.gather(
        client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=3000,
            messages=[{"role": "user", "content": questions_prompt}],
        ),
        client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            messages=[{"role": "user", "content": tips_prompt}],
        ),
    )

    questions = json.loads(q_msg.content[0].text)
    tips = json.loads(t_msg.content[0].text)
    return questions, tips


async def score_job_match(resume_text: str, job_title: str, job_description: str) -> tuple[float, str]:
    """Score how well a resume matches a job listing (0-100)."""
    if settings.use_mock_claude:
        import random
        score = round(random.uniform(55, 92), 1)
        reason = f"Strong match: your Python and API experience aligns with {job_title} requirements."
        return score, reason

    import anthropic

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    prompt = f"""Rate how well this resume matches the job posting.
Return JSON: {{"score": 0-100, "reason": "1 sentence explanation"}}
Job: {job_title}
Description: {job_description[:500]}
Resume: {resume_text[:1000]}
Return ONLY valid JSON:"""

    import json
    message = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    result = json.loads(message.content[0].text)
    return float(result["score"]), result["reason"]


# Fix missing asyncio import for real mode
import asyncio

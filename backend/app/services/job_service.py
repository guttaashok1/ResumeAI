"""
Job search service — returns mock listings in dev mode.
Set USE_MOCK_JOBS=false and provide API keys for real job data.
"""
import hashlib
import logging
from datetime import datetime, timezone, timedelta

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

MOCK_JOB_LISTINGS = [
    {
        "external_id": "mock_001",
        "source": "mock",
        "title": "Senior Software Engineer",
        "company": "Stripe",
        "location": "San Francisco, CA",
        "is_remote": False,
        "job_type": "full-time",
        "description_snippet": "Build the financial infrastructure of the internet. We are looking for an experienced engineer to join our Payments team...",
        "apply_url": "https://stripe.com/jobs/listing/senior-software-engineer",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
    },
    {
        "external_id": "mock_002",
        "source": "mock",
        "title": "Backend Engineer - Python",
        "company": "Anthropic",
        "location": "San Francisco, CA",
        "is_remote": True,
        "job_type": "full-time",
        "description_snippet": "Help build safe and beneficial AI. We need strong Python engineers to work on our inference infrastructure and APIs...",
        "apply_url": "https://anthropic.com/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat(),
    },
    {
        "external_id": "mock_003",
        "source": "mock",
        "title": "Staff Software Engineer",
        "company": "Notion",
        "location": "New York, NY",
        "is_remote": True,
        "job_type": "full-time",
        "description_snippet": "Join the team building the future of collaboration. Looking for experienced engineers to scale our backend systems...",
        "apply_url": "https://notion.com/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat(),
    },
    {
        "external_id": "mock_004",
        "source": "mock",
        "title": "Senior Python Developer",
        "company": "Datadog",
        "location": "Remote",
        "is_remote": True,
        "job_type": "full-time",
        "description_snippet": "Monitor and secure your entire stack. We need Python experts to work on our agent and metrics pipeline...",
        "apply_url": "https://datadog.com/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=8)).isoformat(),
    },
    {
        "external_id": "mock_005",
        "source": "mock",
        "title": "Software Engineer - Distributed Systems",
        "company": "Cloudflare",
        "location": "Austin, TX",
        "is_remote": True,
        "job_type": "full-time",
        "description_snippet": "Help build and scale one of the largest networks on the internet. Work on edge computing, Workers, and R2...",
        "apply_url": "https://cloudflare.com/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=10)).isoformat(),
    },
    {
        "external_id": "mock_006",
        "source": "mock",
        "title": "Principal Engineer",
        "company": "Linear",
        "location": "Remote",
        "is_remote": True,
        "job_type": "full-time",
        "description_snippet": "Build the issue tracker that software teams love. Small team, huge impact. Looking for exceptional engineers...",
        "apply_url": "https://linear.app/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat(),
    },
    {
        "external_id": "mock_007",
        "source": "mock",
        "title": "Senior Backend Engineer",
        "company": "Vercel",
        "location": "Remote",
        "is_remote": True,
        "job_type": "full-time",
        "description_snippet": "Power the frontend cloud. Work on our infrastructure handling billions of deployments worldwide...",
        "apply_url": "https://vercel.com/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=14)).isoformat(),
    },
    {
        "external_id": "mock_008",
        "source": "mock",
        "title": "Software Engineer II",
        "company": "Figma",
        "location": "San Francisco, CA",
        "is_remote": False,
        "job_type": "full-time",
        "description_snippet": "Build collaborative design tools used by millions of designers worldwide. Backend-focused role on our real-time sync engine...",
        "apply_url": "https://figma.com/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=16)).isoformat(),
    },
    {
        "external_id": "mock_009",
        "source": "mock",
        "title": "Platform Engineer",
        "company": "Railway",
        "location": "Remote",
        "is_remote": True,
        "job_type": "full-time",
        "description_snippet": "Make deployment so easy it's boring. We're looking for engineers who love developer tools and infrastructure...",
        "apply_url": "https://railway.app/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=18)).isoformat(),
    },
    {
        "external_id": "mock_010",
        "source": "mock",
        "title": "Engineering Manager",
        "company": "Resend",
        "location": "Remote",
        "is_remote": True,
        "job_type": "full-time",
        "description_snippet": "Build the email infrastructure developers love. Lead a team building our developer platform and SDKs...",
        "apply_url": "https://resend.com/careers",
        "posted_at": (datetime.now(timezone.utc) - timedelta(hours=20)).isoformat(),
    },
]


def _dedup_key(title: str, company: str) -> str:
    return hashlib.md5(f"{title.lower()}{company.lower()}".encode()).hexdigest()


async def fetch_fresh_jobs(
    target_roles: list[str],
    location: str | None = None,
    job_types: list[str] | None = None,
) -> list[dict]:
    """Fetch job listings posted in the last 24 hours."""
    if settings.use_mock_jobs:
        logger.info(f"[MOCK JOBS] Returning {len(MOCK_JOB_LISTINGS)} mock listings")
        return MOCK_JOB_LISTINGS

    jobs: list[dict] = []
    seen_keys: set[str] = set()

    # JSearch API
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            for role in target_roles[:2]:  # Limit API calls
                response = await client.get(
                    "https://jsearch.p.rapidapi.com/search",
                    headers={
                        "X-RapidAPI-Key": settings.jsearch_api_key,
                        "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
                    },
                    params={
                        "query": f"{role} {location or ''}".strip(),
                        "page": "1",
                        "num_pages": "1",
                        "date_posted": "today",
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    for item in data.get("data", []):
                        key = _dedup_key(item.get("job_title", ""), item.get("employer_name", ""))
                        if key not in seen_keys:
                            seen_keys.add(key)
                            jobs.append({
                                "external_id": item.get("job_id", key),
                                "source": "jsearch",
                                "title": item.get("job_title", ""),
                                "company": item.get("employer_name", ""),
                                "location": item.get("job_city", "") + ", " + item.get("job_state", ""),
                                "is_remote": item.get("job_is_remote", False),
                                "job_type": item.get("job_employment_type", "full-time").lower(),
                                "description_snippet": (item.get("job_description") or "")[:500],
                                "apply_url": item.get("job_apply_link", ""),
                                "posted_at": item.get("job_posted_at_datetime_utc", datetime.now(timezone.utc).isoformat()),
                            })
    except Exception as e:
        logger.error(f"JSearch API failed: {e}")

    return jobs or MOCK_JOB_LISTINGS  # Fallback to mock if API fails

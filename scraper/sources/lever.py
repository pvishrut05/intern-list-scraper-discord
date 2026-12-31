from datetime import datetime, timezone

from ..models import Job
from ..net import get_json

API = "https://api.lever.co/v0/postings/{token}"


def fetch(company) -> list[Job]:
    data = get_json(API.format(token=company.token), params={"mode": "json"})
    jobs = []
    for item in data:
        cats = item.get("categories") or {}
        # lever gives createdAt in milliseconds
        created = item.get("createdAt")
        posted = None
        if created:
            posted = datetime.fromtimestamp(created / 1000, tz=timezone.utc).isoformat()

        jobs.append(Job(
            source="lever",
            company=company.name,
            job_id=item["id"],
            title=item.get("text", "").strip(),
            location=cats.get("location", ""),
            url=item.get("hostedUrl", ""),
            posted=posted,
            employment_type=cats.get("commitment"),
        ))
    return jobs

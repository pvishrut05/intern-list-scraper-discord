from ..models import Job
from ..net import get_json

API = "https://api.ashbyhq.com/posting-api/job-board/{token}"


def fetch(company) -> list[Job]:
    data = get_json(API.format(token=company.token))
    jobs = []
    for item in data.get("jobs", []):
        # unlisted jobs are still returned by the api, skip them
        if item.get("isListed") is False:
            continue
        jobs.append(Job(
            source="ashby",
            company=company.name,
            job_id=item["id"],
            title=item.get("title", "").strip(),
            location=item.get("location", ""),
            url=item.get("jobUrl", ""),
            posted=item.get("publishedAt"),
            employment_type=item.get("employmentType"),
        ))
    return jobs

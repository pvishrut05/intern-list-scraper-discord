from ..models import Job
from ..net import get_json

API = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"


def fetch(company) -> list[Job]:
    data = get_json(API.format(token=company.token))
    jobs = []
    for item in data.get("jobs", []):
        jobs.append(Job(
            source="greenhouse",
            company=company.name,
            job_id=str(item["id"]),
            title=item.get("title", "").strip(),
            location=(item.get("location") or {}).get("name", ""),
            url=item.get("absolute_url", ""),
            # updated_at changes whenever a recruiter edits the post, so it would
            # make old jobs look new. first_published is when it actually went up
            posted=item.get("first_published"),
        ))
    return jobs

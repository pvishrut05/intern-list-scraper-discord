import time

import requests

from .models import Job

# discord allows up to 10 embeds in a single webhook message
EMBEDS_PER_MESSAGE = 10
EMBED_COLOR = 0x5865F2


def build_embed(job: Job) -> dict:
    embed = {
        # discord cuts embed titles off at 256 characters, and errors if you go over
        "title": job.title[:256],
        "url": job.url,
        "color": EMBED_COLOR,
        "fields": [
            {"name": "Company", "value": job.company, "inline": True},
            {"name": "Location", "value": job.location or "Not listed", "inline": True},
        ],
    }
    if job.posted:
        embed["footer"] = {"text": f"Posted {job.posted[:10]}"}
    return embed


def chunks(items, size):
    for i in range(0, len(items), size):
        yield items[i:i + size]


class DiscordPoster:
    def __init__(self, webhook_url: str, username: str = "Intern Finder"):
        self.webhook_url = webhook_url
        self.username = username
        self.session = requests.Session()

    def send(self, payload: dict, attempts: int = 5):
        for _ in range(attempts):
            resp = self.session.post(self.webhook_url, json=payload, timeout=30)
            if resp.status_code == 429:
                # rate limited, discord tells us how long to wait
                wait = resp.json().get("retry_after", 2)
                time.sleep(min(float(wait), 30) + 0.5)
                continue
            if resp.status_code >= 500:
                # discord having a moment, wait a bit and try again
                time.sleep(3)
                continue
            resp.raise_for_status()
            return
        raise RuntimeError("discord kept failing or rate limiting us, giving up for this run")

    def post_jobs(self, jobs: list[Job]):
        """Posts the jobs in batches. Yields each batch after it goes through
        so the caller can mark those as seen right away."""
        for batch in chunks(jobs, EMBEDS_PER_MESSAGE):
            self.send({
                "username": self.username,
                "embeds": [build_embed(j) for j in batch],
            })
            yield batch
            # small pause so a big first batch doesn't trip the rate limit
            time.sleep(1)

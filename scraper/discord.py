import re
import time

import requests

from .models import Job

# discord allows up to 10 embeds in a single webhook message
EMBEDS_PER_MESSAGE = 10
EMBED_COLOR = 0x5865F2
# gold, so the companies on your high profile list stand out
HIGH_PROFILE_COLOR = 0xF1C40F


def build_embed(job: Job) -> dict:
    company = f"**{escape(job.company)}** (high profile)" if job.high_profile else escape(job.company)
    embed = {
        # discord errors on embed titles over 256 characters and field values over 1024
        "title": job.title[:256],
        "url": job.url,
        "color": HIGH_PROFILE_COLOR if job.high_profile else EMBED_COLOR,
        "fields": [
            {"name": "Company", "value": company[:1024], "inline": True},
            {"name": "Location", "value": (job.location or "Not listed")[:1024], "inline": True},
        ],
    }
    if job.posted:
        embed["footer"] = {"text": f"Posted {job.posted[:10]}"}
    return embed


def escape(text: str) -> str:
    # company names with * or _ in them would otherwise mess up the formatting
    return re.sub(r"([*_~`|>\\])", r"\\\1", text)


def summary_line(jobs: list[Job]) -> str:
    """The text above the embeds, e.g. "New internships: Ramp, **SpaceX**, Notion".
    High profile companies are bolded so they're easy to spot at a glance."""
    names = []
    for j in jobs:
        name = f"**{escape(j.company)}**" if j.high_profile else escape(j.company)
        if name not in names:
            names.append(name)
    return ("New software internships: " + ", ".join(names))[:2000]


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
                "content": summary_line(batch),
                # don't let a company name like "@everyone" ping the channel
                "allowed_mentions": {"parse": []},
                "embeds": [build_embed(j) for j in batch],
            })
            yield batch
            # small pause so a big first batch doesn't trip the rate limit
            time.sleep(1)

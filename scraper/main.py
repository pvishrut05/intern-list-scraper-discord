import argparse
import logging
import os
import sys

from .config import load_config
from .discord import DiscordPoster
from .filters import filter_jobs
from .sources import fetch_jobs
from .store import SeenStore

log = logging.getLogger("scraper")


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Find new internship postings and send them to Discord.")
    p.add_argument("--config", default="companies.toml")
    p.add_argument("--state", default="data/seen.json", help="where to remember already posted jobs")
    p.add_argument("--dry-run", action="store_true", help="print the jobs instead of posting, and don't save anything")
    p.add_argument(
        "--post-existing", action="store_true",
        help="on the very first run, post everything that's open right now instead of just remembering it",
    )
    return p.parse_args(argv)


def collect(config):
    """Fetch every company. One board being down shouldn't stop the others."""
    found = []
    failures = 0
    for company in config.companies:
        try:
            jobs = fetch_jobs(company)
        except Exception as e:
            failures += 1
            log.warning("couldn't fetch %s (%s): %s", company.name, company.source, e)
            continue
        interns = filter_jobs(jobs, config.locations, config.max_age_hours)
        log.info("%-12s %4d jobs, %3d recent internships", company.name, len(jobs), len(interns))
        found.extend(interns)
    return found, failures


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    try:
        config = load_config(args.config)
    except (OSError, ValueError) as e:
        log.error("couldn't read %s: %s", args.config, e)
        return 1
    if not config.companies:
        log.error("no companies in %s, nothing to do", args.config)
        return 1

    store = SeenStore(args.state)
    jobs, failures = collect(config)

    if failures == len(config.companies):
        log.error("every company failed, something is probably wrong with the network")
        return 1
    if failures:
        # still post what we got, but show a warning on the run in github
        print(f"::warning::{failures} of {len(config.companies)} companies couldn't be fetched, check the log")

    # the same job can show up twice if a company is listed twice in the config
    unique = {j.key: j for j in jobs}
    new_jobs = [j for k, j in unique.items() if k not in store]
    if config.max_age_hours:
        log.info("only counting jobs posted in the last %g hours", config.max_age_hours)
    log.info("%d recent internships, %d new", len(unique), len(new_jobs))

    if args.dry_run:
        for j in new_jobs:
            print(f"{j.company} | {j.title} | {j.location} | {j.url}")
        return 0

    # first run: there's no state yet, so everything looks new. posting all of
    # it would spam the channel with a few hundred messages, so by default we
    # just remember what's open and only post jobs that show up after this
    first_run = not store.existed
    if first_run and not args.post_existing:
        log.info("first run, saving %d current jobs without posting them", len(new_jobs))
        new_jobs = []

    if new_jobs:
        webhook = os.environ.get("DISCORD_WEBHOOK_URL")
        if not webhook:
            log.error("DISCORD_WEBHOOK_URL isn't set, can't post")
            return 1
        poster = DiscordPoster(webhook)
        try:
            for batch in poster.post_jobs(new_jobs):
                for j in batch:
                    store.mark(j.key)
        except Exception as e:
            # save whatever made it through so those don't get posted again
            log.error("posting to discord failed: %s", e)
            store.save()
            return 1

    # refresh the date on everything still listed, then drop the old stuff
    for key in unique:
        store.mark(key)
    store.prune()
    store.save()
    log.info("done, remembering %d jobs", len(store))
    return 0


if __name__ == "__main__":
    sys.exit(main())

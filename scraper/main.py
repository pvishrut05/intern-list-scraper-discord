import argparse
import logging
import os
import sys

from .config import load_config
from .discord import DiscordPoster
from .filters import filter_jobs, is_high_profile
from .sources import fetch_jobs
from .store import SeenStore

log = logging.getLogger("scraper")


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Find new software internship postings and send them to Discord.")
    p.add_argument("--config", default="companies.toml")
    p.add_argument("--state", default="data/seen.json", help="where to remember already posted jobs")
    p.add_argument("--dry-run", action="store_true", help="print the jobs instead of posting, and don't save anything")
    p.add_argument(
        "--post-existing", action="store_true",
        help="on the very first run, post everything that's open right now instead of just remembering it",
    )
    return p.parse_args(argv)


def collect(config):
    """Fetch every source. One of them being down shouldn't stop the others."""
    found = []
    failures = 0
    for source in config.sources:
        try:
            jobs = fetch_jobs(source)
        except Exception as e:
            failures += 1
            log.warning("couldn't fetch %s (%s): %s", source.name, source.source, e)
            continue
        kept = filter_jobs(jobs, config.locations, config.max_age_hours)
        log.info("%-12s %5d jobs, %3d recent software internships", source.name, len(jobs), len(kept))
        found.extend(kept)
    return found, failures


def dedupe(jobs):
    """Same job from more than one source -> keep the first one we saw."""
    by_fingerprint = {}
    for job in jobs:
        by_fingerprint.setdefault(job.fingerprint, job)
    return list(by_fingerprint.values())


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    try:
        config = load_config(args.config)
    except (OSError, ValueError) as e:
        log.error("couldn't read %s: %s", args.config, e)
        return 1
    if not config.sources:
        log.error("no companies or lists in %s, nothing to do", args.config)
        return 1

    store = SeenStore(args.state)
    all_jobs, failures = collect(config)

    if failures == len(config.sources):
        log.error("every source failed, something is probably wrong with the network")
        return 1
    if failures:
        # still post what we got, but show a warning on the run in github
        print(f"::warning::{failures} of {len(config.sources)} sources couldn't be fetched, check the log")

    jobs = dedupe(all_jobs)
    for job in jobs:
        job.high_profile = is_high_profile(job.company, config.high_profile)

    # a job counts as already posted if we've seen its exact id before, or
    # the same company + title from any source
    new_jobs = [j for j in jobs if j.key not in store and j.fingerprint not in store]
    # oldest first so the channel reads in order
    new_jobs.sort(key=lambda j: j.posted or "")

    if config.max_age_hours:
        log.info("only counting jobs posted in the last %g hours", config.max_age_hours)
    log.info("%d recent software internships after removing duplicates, %d new", len(jobs), len(new_jobs))

    if args.dry_run:
        for j in new_jobs:
            star = "*" if j.high_profile else " "
            print(f"{star} {j.company} | {j.title} | {j.location} | {j.url}")
        return 0

    # first run: there's no state yet, so everything looks new. posting all of
    # it at once would spam the channel, so by default we just remember
    # what's open and only post jobs that show up after this
    if not store.existed and not args.post_existing:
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
                    store.mark(j.fingerprint)
        except Exception as e:
            # save whatever made it through so those don't get posted again
            log.error("posting to discord failed: %s", e)
            store.save()
            return 1

    # refresh the date on everything still listed (including the duplicates
    # we dropped), then forget the old stuff
    for j in all_jobs:
        store.mark(j.key)
        store.mark(j.fingerprint)
    store.prune()
    store.save()
    log.info("done, remembering %d entries", len(store))
    return 0


if __name__ == "__main__":
    sys.exit(main())

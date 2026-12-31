# intern-list-scraper-discord

Checks for new software internships every hour and posts them to a
Discord channel through a webhook. Jobs at companies on your high profile
list get bolded and colored gold so they stand out.

## Where the jobs come from

- **Community internship lists**, which cover thousands of companies:
  [SimplifyJobs/Summer2027-Internships](https://github.com/SimplifyJobs/Summer2027-Internships)
  and [vanshb03/Summer2027-Internships](https://github.com/vanshb03/Summer2027-Internships).
  Both publish their listings as a json file in the repo, which is what
  gets read here.
- **Company job boards** (Greenhouse, Lever, Ashby) for the companies you
  care about most. The lists usually pick these up too, but checking the
  board directly catches them sooner.

Sites like Indeed and LinkedIn aren't included because their terms don't
allow automated scraping.

The same job often shows up in more than one place. Those get merged by
company and title, so each one is only posted once.

## What gets posted

A job is posted when all of these are true:

- It's an internship or co-op.
- It's a software role: software engineering, full stack, frontend,
  backend, mobile, devops/SRE, ML engineering, data engineering, embedded,
  and so on. For the community lists, anything they file under "Software"
  counts too.
- It was posted in the last 24 hours (`max_age_hours` in `companies.toml`).
- It hasn't been posted before.

Each Discord message starts with a line like
`New software internships: Ramp, **SpaceX**, Notion`, followed by a card
per job with the title, company, location and link.

The very first run just saves everything that's currently open without
posting it. After that only jobs that show up later get posted. If you do
want the initial dump, run it once with `--post-existing`.

## Changing what it looks for

Everything is in `companies.toml`:

- `high_profile` is the list of companies to highlight. Matching is by
  whole word, so "Amazon" also catches "Amazon Web Services".
- `[[company]]` entries add a company job board to check directly:

  ```toml
  [[company]]
  name = "Stripe"
  source = "greenhouse"   # greenhouse, lever or ashby
  token = "stripe"        # from boards.greenhouse.io/stripe
  ```

- `locations = ["United States", "Remote"]` limits jobs to certain places.
- `max_age_hours` changes how recent a posting has to be.

## Running it locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# see what it would post, without touching discord or saving anything
python -m scraper --dry-run

# for real
export DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/..."
python -m scraper
```

Tests: `python -m pytest`

## Running it on GitHub Actions

`.github/workflows/scrape.yml` runs every hour. It needs a repository
secret called `DISCORD_WEBHOOK_URL`. The seen jobs file is kept in the
actions cache between runs, so the bot never commits to the repo.

### Keeping it free

- The repo is public, and Actions minutes are free with no monthly limit
  for public repos. (On a private repo, hourly runs would use about 720 of
  the 2,000 free minutes a month, since each run is rounded up to a minute.)
- Every run has a hard time limit (5 minutes for the script, 8 for the
  whole job), so a hung request can't keep a run going.
- Network calls retry a few times with short waits and then give up.
- If the job fails 3 runs in a row, the workflow turns its own schedule off
  and posts a note in the Discord channel. Fix whatever broke, then go to
  Actions > Post new internships > "Enable workflow" to turn it back on.
- If one company's board is down, the rest still get posted and the run
  shows a warning. It only counts as a failure if every board fails.

Another thing to know: github deletes caches that haven't been used in 7 days.
That only matters if the workflow stops running for a week, and if it
happens the next run just acts like a first run again (saves, doesn't post).

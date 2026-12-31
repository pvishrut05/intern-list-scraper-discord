# intern-list-scraper-discord

Checks a list of company job boards every hour and posts any new internship
listings to a Discord channel through a webhook.

It reads the public job board APIs that a lot of companies use, so there's
no html scraping and nothing breaks when a careers page gets redesigned:

- Greenhouse (SpaceX, Anduril, Stripe, Waymo, Nintendo, Databricks, Robinhood, Figma)
- Lever (Palantir)
- Ashby (Ramp, Notion)

## How it decides what to post

A job counts as an internship if the title has intern, internship or co-op
in it, or if the board marks the employment type as an internship. It also
has to have been posted in the last 24 hours (`max_age_hours` in
`companies.toml`). Titles
like "University Recruiter, Interns" get skipped since those are full time
jobs about interns.

Jobs that were already posted get remembered in `data/seen.json`. The very
first run just saves everything that's currently open without posting it,
otherwise the channel would get a couple hundred messages at once. After
that only jobs that show up later get posted. If you do want the initial
dump, run it once with `--post-existing`.

## Adding a company

Open `companies.toml` and add an entry. The token is the slug from the
company's job board url:

```toml
[[company]]
name = "Stripe"
source = "greenhouse"   # greenhouse, lever or ashby
token = "stripe"        # from boards.greenhouse.io/stripe
```

You can also limit everything to certain locations with
`locations = ["United States", "Remote"]` under `[settings]`.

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

- A normal run takes under a minute. GitHub rounds each run up to a full
  minute, so hourly is about 720 minutes a month. Private repos get 2,000
  free minutes a month on the free plan.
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

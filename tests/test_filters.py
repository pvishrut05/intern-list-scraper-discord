import pytest

from scraper.filters import filter_jobs, is_internship, matches_location
from scraper.models import Job


def job(title, location="New York, NY", employment_type=None):
    return Job("greenhouse", "Acme", "1", title, location, "https://example.com", None, employment_type)


@pytest.mark.parametrize("title", [
    "Software Engineering Intern",
    "Summer 2027 Internship - Data Science",
    "Mechanical Engineering Co-op",
    "Spring 2027 Engineering Internship/Co-op",
    "PhD Intern, AI Applied Scientist (2027)",
    "Interns - Finance",
])
def test_picks_up_internships(title):
    assert is_internship(job(title))


@pytest.mark.parametrize("title", [
    "Senior Software Engineer",
    "Internal Tools Engineer",
    "International Tax Manager",
    "University Recruiter, Interns",
    "Intern Program Coordinator",
])
def test_ignores_everything_else(title):
    assert not is_internship(job(title))


def test_uses_employment_type_when_title_doesnt_say():
    assert is_internship(job("Meritocracy Fellowship", employment_type="Intern"))
    assert not is_internship(job("Meritocracy Fellowship", employment_type="Full-time"))


def test_location_filter():
    j = job("SWE Intern", location="Seattle, WA, United States")
    assert matches_location(j, [])
    assert matches_location(j, ["united states"])
    assert not matches_location(j, ["London"])


def test_filter_jobs_combines_both():
    jobs = [
        job("SWE Intern", "Austin, TX"),
        job("SWE Intern", "London, UK"),
        job("Staff Engineer", "Austin, TX"),
    ]
    kept = filter_jobs(jobs, ["TX"])
    assert len(kept) == 1
    assert kept[0].location == "Austin, TX"


def test_recent_filter():
    from datetime import datetime, timezone

    now = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)
    fresh = job("SWE Intern")
    fresh.posted = "2026-12-30T01:00:00-05:00"
    old = job("SWE Intern")
    old.posted = "2026-11-11T09:00:00.000Z"
    undated = job("SWE Intern")

    kept = filter_jobs([fresh, old, undated], max_age_hours=24, now=now)
    assert kept == [fresh, undated]
    # no limit set means everything stays
    assert len(filter_jobs([fresh, old], now=now)) == 2

import pytest

from scraper.config import Source
from scraper.discord import build_embed, summary_line
from scraper.filters import is_high_profile, is_software_role
from scraper.models import Job
from scraper.sources import github_list


def job(title, company="Acme", category=None, high_profile=False):
    j = Job("simplify", company, "1", title, "Remote", "https://example.com", category=category)
    j.high_profile = high_profile
    return j


@pytest.mark.parametrize("title", [
    "Software Engineer Intern",
    "SWE Intern, Summer 2027",
    "Full Stack Developer Co-op",
    "Frontend Engineering Intern",
    "iOS Intern",
    "Machine Learning Engineer Intern",
    "Data Engineering Intern",
    "Site Reliability Intern",
    "Embedded Software Engineer Intern",
])
def test_software_titles(title):
    assert is_software_role(job(title))


@pytest.mark.parametrize("title", [
    "Mechanical Engineering Intern",
    "Test Engineering Intern",
    "Marketing Intern",
    "Finance & Strategy Intern",
    "Data Scientist Intern",
])
def test_non_software_titles(title):
    assert not is_software_role(job(title))


def test_list_category_counts_as_software():
    assert is_software_role(job("Retail Technologies Intern", category="Software"))
    assert not is_software_role(job("Retail Technologies Intern", category="Hardware"))


@pytest.mark.parametrize("company,expected", [
    ("Apple", True),
    ("Apple Inc.", True),
    ("Applied Materials", False),
    ("Amazon Web Services", True),
    ("JPMorgan Chase & Co.", True),
    ("NVIDIA", True),
    ("Nvidia Corporation", True),
    ("Pineapple Labs", False),
])
def test_high_profile_matching(company, expected):
    names = ["Apple", "Amazon", "JPMorgan", "NVIDIA"]
    assert is_high_profile(company, names) is expected


def test_summary_line_bolds_high_profile():
    jobs = [job("SWE Intern", "Ramp"), job("SWE Intern", "SpaceX", high_profile=True),
            job("Backend Intern", "Ramp"), job("SWE Intern", "Notion")]
    assert summary_line(jobs) == "New software internships: Ramp, **SpaceX**, Notion"


def test_high_profile_embed_stands_out():
    normal = build_embed(job("SWE Intern", "Ramp"))
    special = build_embed(job("SWE Intern", "SpaceX", high_profile=True))
    assert normal["color"] != special["color"]
    assert special["fields"][0]["value"] == "**SpaceX** (high profile)"


def test_github_list_parsing(monkeypatch):
    data = [
        {"id": "a", "company_name": "Acme", "title": "SWE Intern", "url": "https://a",
         "locations": ["NYC", "Remote"], "date_posted": 1798675200, "active": True,
         "is_visible": True, "category": "Software"},
        {"id": "b", "company_name": "Old Co", "title": "SWE Intern", "url": "https://b",
         "locations": [], "date_posted": 1700000000, "active": False, "is_visible": True},
    ]
    monkeypatch.setattr(github_list, "get_json", lambda url: data)
    jobs = github_list.fetch(Source("Simplify", "github_list", url="https://example.com/listings.json"))
    assert len(jobs) == 1
    assert jobs[0].location == "NYC; Remote"
    assert jobs[0].category == "Software"
    assert jobs[0].posted.startswith("2026-12-")

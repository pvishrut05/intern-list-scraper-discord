from scraper import main as runner
from scraper.models import Job
from scraper.store import SeenStore

CONFIG = """
[[company]]
name = "Acme"
source = "greenhouse"
token = "acme"
"""


def fake_jobs(*titles):
    return [Job("greenhouse", "Acme", str(i), t, "Remote", f"https://example.com/{i}") for i, t in enumerate(titles)]


class FakePoster:
    sent = []

    def __init__(self, url):
        pass

    def post_jobs(self, jobs):
        FakePoster.sent.extend(jobs)
        yield jobs


def run(tmp_path, monkeypatch, jobs, *extra):
    cfg = tmp_path / "companies.toml"
    cfg.write_text(CONFIG)
    monkeypatch.setattr(runner, "fetch_jobs", lambda company: jobs)
    monkeypatch.setattr(runner, "DiscordPoster", FakePoster)
    monkeypatch.setenv("DISCORD_WEBHOOK_URL", "https://discord.invalid/webhook")
    return runner.main(["--config", str(cfg), "--state", str(tmp_path / "seen.json"), *extra])


def test_first_run_saves_without_posting(tmp_path, monkeypatch):
    FakePoster.sent = []
    assert run(tmp_path, monkeypatch, fake_jobs("SWE Intern", "Staff Engineer")) == 0
    assert FakePoster.sent == []
    store = SeenStore(tmp_path / "seen.json")
    assert "greenhouse:Acme:0" in store
    # the staff engineer job isn't an internship so it never gets remembered
    assert "greenhouse:Acme:1" not in store


def test_second_run_posts_only_new_jobs(tmp_path, monkeypatch):
    FakePoster.sent = []
    run(tmp_path, monkeypatch, fake_jobs("SWE Intern"))
    run(tmp_path, monkeypatch, fake_jobs("SWE Intern", "Data Engineer Intern"))
    assert [j.title for j in FakePoster.sent] == ["Data Engineer Intern"]


def test_post_existing_flag(tmp_path, monkeypatch):
    FakePoster.sent = []
    run(tmp_path, monkeypatch, fake_jobs("SWE Intern"), "--post-existing")
    assert len(FakePoster.sent) == 1


def test_missing_config_fails_cleanly(tmp_path):
    assert runner.main(["--config", str(tmp_path / "nope.toml"), "--dry-run"]) == 1


def test_all_companies_failing_is_an_error(tmp_path, monkeypatch):
    def boom(company):
        raise ConnectionError("no network")

    cfg = tmp_path / "companies.toml"
    cfg.write_text(CONFIG)
    monkeypatch.setattr(runner, "fetch_jobs", boom)
    assert runner.main(["--config", str(cfg), "--state", str(tmp_path / "seen.json")]) == 1


def test_same_job_from_two_sources_posts_once(tmp_path, monkeypatch):
    FakePoster.sent = []
    run(tmp_path, monkeypatch, fake_jobs("SWE Intern"))
    # the github list picks up a new job, then the company board has it too
    # on the next run, under a different id and url
    listed = Job("simplify", "Acme Inc.", "abc", "Backend Intern", "Remote", "https://x.com/1")
    board = Job("greenhouse", "Acme Inc", "999", "Backend Intern", "Remote", "https://y.com/2")
    run(tmp_path, monkeypatch, [listed])
    run(tmp_path, monkeypatch, [listed, board])
    assert [j.title for j in FakePoster.sent] == ["Backend Intern"]

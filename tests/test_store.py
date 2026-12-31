from datetime import date

from scraper.store import SeenStore


def test_new_store_is_empty(tmp_path):
    store = SeenStore(tmp_path / "seen.json")
    assert not store.existed
    assert len(store) == 0


def test_save_and_reload(tmp_path):
    path = tmp_path / "nested" / "seen.json"
    store = SeenStore(path)
    store.mark("greenhouse:Acme:1")
    store.save()

    again = SeenStore(path)
    assert again.existed
    assert "greenhouse:Acme:1" in again
    assert "greenhouse:Acme:2" not in again


def test_prune_drops_old_entries(tmp_path):
    store = SeenStore(tmp_path / "seen.json")
    store.mark("old", today=date(2026, 1, 1))
    store.mark("recent", today=date(2026, 12, 1))
    store.prune(today=date(2026, 12, 30))
    assert "old" not in store
    assert "recent" in store

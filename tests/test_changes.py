"""Offline unit tests: python -m unittest discover -s tests -v"""
import importlib.util
from datetime import datetime, timedelta
from pathlib import Path
import unittest

FILE = Path(__file__).parents[1] / "custom_components/kharkiv_1562/changes.py"
spec = importlib.util.spec_from_file_location("kharkiv_changes", FILE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
ChangeTracker = mod.ChangeTracker
NOW = datetime.fromisoformat("2026-12-07T17:00:00+02:00")


def notice(id, start, end, title="Test", modified=""):
    return {
        "id": id,
        "start": (NOW + timedelta(minutes=start)).isoformat(),
        "end": (NOW + timedelta(minutes=end)).isoformat(),
        "modified": modified,
        "kind": "planned",
        "title": title,
        "description": "Test",
        "category": "Планові роботи",
        "performer": "Тест",
        "end_is_estimated": True,
    }


class TrackerTests(unittest.TestCase):
    def test_no_alert_at_initialization(self):
        t = ChangeTracker()
        self.assertEqual(t.update([notice("a", -30, 30)], NOW), [])
        self.assertEqual(t.update([notice("a", -30, 30)], NOW + timedelta(minutes=1)), [])

    def test_new_future_notice(self):
        t = ChangeTracker()
        t.update([], NOW)
        self.assertEqual(t.update([notice("a", 20, 80)], NOW)[0]["type"], "announced")

    def test_new_active_notice(self):
        t = ChangeTracker()
        t.update([], NOW)
        self.assertEqual(t.update([notice("a", -10, 20)], NOW)[0]["type"], "started")

    def test_time_based_start_without_site_change(self):
        t = ChangeTracker()
        n = notice("a", 10, 60)
        t.update([n], NOW)
        self.assertEqual(t.update([n], NOW + timedelta(minutes=11))[0]["type"], "started")
        self.assertEqual(t.update([n], NOW + timedelta(minutes=12)), [])

    def test_time_based_finish_without_site_change(self):
        t = ChangeTracker()
        n = notice("a", -20, 10)
        t.update([n], NOW)
        self.assertEqual(t.update([n], NOW + timedelta(minutes=11))[0]["type"], "finished")
        self.assertEqual(t.update([n], NOW + timedelta(minutes=12)), [])

    def test_update_and_no_duplicates(self):
        t = ChangeTracker()
        t.update([notice("a", -20, 60)], NOW)
        changed = notice("a", -20, 80, modified="revised")
        result = t.update([changed], NOW + timedelta(minutes=1))
        self.assertEqual(result[0]["type"], "updated")
        self.assertIn("16:40", result[0]["old_start"])
        self.assertEqual(t.update([changed], NOW + timedelta(minutes=2)), [])

    def test_removed_is_not_finished(self):
        t = ChangeTracker()
        t.update([notice("a", -20, 60)], NOW)
        self.assertEqual(t.update([], NOW + timedelta(minutes=1))[0]["type"], "removed")

    def test_early_completed_with_new_posted_end(self):
        t = ChangeTracker()
        t.update([notice("a", -20, 60)], NOW)
        posted = notice("a", -20, -1, modified="completed early")
        change = t.update([posted], NOW + timedelta(minutes=1))[0]
        self.assertEqual(change["type"], "finished")
        self.assertEqual(change["notice"]["end"], posted["end"])

    def test_multiple_in_one_poll(self):
        t = ChangeTracker()
        t.update([notice("a", 30, 90)], NOW)
        changes = t.update([notice("a", 30, 90), notice("b", 40, 60)], NOW)
        self.assertEqual([c["type"] for c in changes], ["announced"])


if __name__ == "__main__":
    unittest.main()

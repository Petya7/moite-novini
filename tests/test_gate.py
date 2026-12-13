import unittest
from datetime import datetime, timezone
from gate import due, latest_slot

def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)

class GateTests(unittest.TestCase):
    def test_winter_slots_are_0800_and_1700_sofia(self):
        # December: Sofia is UTC+2
        self.assertEqual(latest_slot(utc(2026, 12, 13, 6, 5)), utc(2026, 12, 13, 6, 0))
        self.assertEqual(latest_slot(utc(2026, 12, 13, 15, 30)), utc(2026, 12, 13, 15, 0))

    def test_summer_slots_follow_daylight_saving(self):
        # July: Sofia is UTC+3
        self.assertEqual(latest_slot(utc(2026, 7, 13, 5, 40)), utc(2026, 7, 13, 5, 0))

    def test_before_the_morning_slot_uses_yesterdays_evening(self):
        self.assertEqual(latest_slot(utc(2026, 12, 13, 3, 0)), utc(2026, 12, 12, 15, 0))

    def test_runs_when_nothing_was_collected_since_the_slot(self):
        self.assertTrue(due(utc(2026, 12, 13, 6, 23), utc(2026, 12, 12, 19, 18)))
        self.assertTrue(due(utc(2026, 12, 13, 6, 23), None))

    def test_skips_when_already_collected_since_the_slot(self):
        self.assertFalse(due(utc(2026, 12, 13, 6, 53), utc(2026, 12, 13, 6, 25)))

    def test_late_run_still_makes_up_a_missed_slot(self):
        self.assertTrue(due(utc(2026, 12, 13, 7, 23), utc(2026, 12, 12, 19, 18)))

    def test_not_due_in_the_middle_of_the_night(self):
        self.assertFalse(due(utc(2026, 12, 13, 1, 23), utc(2026, 12, 12, 15, 40)))

if __name__ == "__main__":
    unittest.main()

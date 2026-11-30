"""Automated tests for the Daily Routine & Task Scheduler (run: python test_scheduler.py)."""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import daily_routine_scheduler as drs


def run_inputs(inputs, tasks=None):
    """Run main() with scripted inputs inside a temp folder; return (output, tasks file text)."""
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            if tasks:
                drs.save_data(tasks)
            buf = io.StringIO()
            with patch("builtins.input", side_effect=inputs), redirect_stdout(buf):
                drs.main()
            text = ""
            if os.path.exists(drs.DATA_FILE):
                with open(drs.DATA_FILE) as fh:
                    text = fh.read()
            return buf.getvalue(), text
        finally:
            os.chdir(old)


class TestTimeHelpers(unittest.TestCase):
    def test_parse_and_format(self):
        self.assertEqual(drs.parse_time("08:30"), 510)
        self.assertEqual(drs.format_time(510), "08:30")
        self.assertEqual(drs.parse_time("23:59"), 1439)

    def test_invalid_time(self):
        for bad in ("eight am", "25:00", "8", "12:60", ""):
            with self.assertRaises(ValueError):
                drs.parse_time(bad)


class TestConflict(unittest.TestCase):
    def setUp(self):
        self.tasks = [{"id": 1, "task": "Breakfast", "start": 480, "end": 510, "status": "Pending"}]

    def test_overlap_detected(self):
        self.assertIsNotNone(drs.check_conflict(self.tasks, 495, 540))

    def test_back_to_back_allowed(self):
        self.assertIsNone(drs.check_conflict(self.tasks, 510, 600))
        self.assertIsNone(drs.check_conflict(self.tasks, 420, 480))

    def test_contained_slot_detected(self):
        self.assertIsNotNone(drs.check_conflict(self.tasks, 485, 500))

    def test_find_all_conflicts(self):
        self.tasks.append({"id": 2, "task": "Gym", "start": 495, "end": 540, "status": "Pending"})
        self.assertEqual(len(drs.find_all_conflicts(self.tasks)), 1)


class TestScore(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(drs.productivity_score([]), 0)

    def test_half(self):
        t = [{"status": "Completed"}, {"status": "Pending"}]
        self.assertEqual(drs.productivity_score(t), 50)


class TestFileHandling(unittest.TestCase):
    def test_round_trip(self):
        tasks = [{"id": 1, "task": "Study, Python", "start": 540, "end": 600, "status": "Completed"}]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.csv")
            drs.save_data(tasks, p)
            self.assertEqual(drs.load_data(p), tasks)

    def test_missing_file(self):
        self.assertEqual(drs.load_data("does_not_exist.csv"), [])

    def test_corrupt_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.csv")
            with open(p, "w") as fh:
                fh.write("id,task,start,end,status\nabc,x,y,z,Pending\n")
            self.assertEqual(drs.load_data(p), [])


class TestProgramFlow(unittest.TestCase):
    def test_add_and_conflict(self):
        out, saved = run_inputs(["1", "Breakfast", "08:00", "08:30",
                                 "1", "Gym", "08:15", "09:00", "7"])
        self.assertIn("added to your schedule", out)
        self.assertIn("SCHEDULING CONFLICT DETECTED", out)
        self.assertNotIn("Gym", saved)

    def test_full_day_boundary(self):
        out, _ = run_inputs(["1", "Sleep", "00:00", "23:59", "7"])
        self.assertIn("added to your schedule", out)

    def test_invalid_time_reprompts(self):
        out, _ = run_inputs(["1", "Study", "eight am", "08:00", "09:00", "7"])
        self.assertIn("Invalid time", out)
        self.assertIn("added to your schedule", out)

    def test_end_before_start(self):
        out, _ = run_inputs(["1", "Study", "10:00", "09:00", "7"])
        self.assertIn("End time must be later", out)

    def test_empty_summary(self):
        out, _ = run_inputs(["5", "7"])
        self.assertIn("No tasks scheduled for today.", out)
        self.assertIn("Score: 0%", out)

    def test_mark_complete_and_score(self):
        out, _ = run_inputs(["1", "A", "08:00", "09:00", "1", "B", "09:00", "10:00",
                             "3", "1", "5", "7"])
        self.assertIn("marked as completed", out)
        self.assertIn("Productivity Score: 50%", out)

    def test_invalid_id_and_menu(self):
        out, _ = run_inputs(["9", "3", "7"])
        self.assertIn("Invalid option", out)

    def test_persistence_between_sessions(self):
        task = [{"id": 1, "task": "Lunch", "start": 720, "end": 780, "status": "Pending"}]
        out, _ = run_inputs(["2", "7"], tasks=task)
        self.assertIn("Loaded 1 task(s)", out)
        self.assertIn("Lunch", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)

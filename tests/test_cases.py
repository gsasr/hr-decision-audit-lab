"""Fixture checks and end-to-end tests. Run with python -m unittest discover -s tests -v."""
import csv
import errno
import io
import socket
import unittest
from collections import defaultdict
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

import pandas as pd

from experiments.ownership import run as ownership
from experiments.ownership.server import BOLT, HOST, local_node, runtime_ready, startup_error
from experiments.recruitment import run as recruitment

ROOT = Path(__file__).resolve().parents[1] / "experiments"


def rows(case, name):
    with (ROOT / case / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def output_of(main):
    stream = io.StringIO()
    with redirect_stdout(stream):
        main()
    return stream.getvalue()


class Recruitment(unittest.TestCase):
    def test_twenty_distinct_applications_for_ten_people(self):
        data = rows("recruitment", "applications.csv")
        self.assertEqual(len(data), 20)
        self.assertEqual(len({r["application"] for r in data}), 20)
        groups = defaultdict(set)
        for r in data:
            groups[r["person"]].add(r["group"])
            self.assertIn(r["positive"], {"0", "1"})
        self.assertEqual(len(groups), 10)
        self.assertTrue(all(len(g) == 1 for g in groups.values()))

    def test_same_totals_different_reach(self):
        outcomes = defaultdict(lambda: defaultdict(list))
        for r in rows("recruitment", "applications.csv"):
            outcomes[r["group"]][r["person"]].append(int(r["positive"]))
        self.assertEqual(set(outcomes), {"A", "B"})
        for group, expected in [("A", [2, 2, 2, 0, 0]), ("B", [2, 1, 1, 1, 1])]:
            counts = outcomes[group]
            self.assertTrue(all(len(v) == 2 for v in counts.values()))
            self.assertEqual([sum(counts[p]) for p in sorted(counts)], expected)

    def test_rejects_a_person_in_two_groups(self):
        apps = pd.read_csv(ROOT / "recruitment" / "applications.csv")
        apps.loc[1, "group"] = "B"
        with self.assertRaisesRegex(ValueError, "multiple groups"):
            recruitment.per_person(apps)

    def test_rejects_missing_duplicate_and_nonbinary_data(self):
        for key, bad in [("group", None), ("application", "A0-1"), ("positive", 2)]:
            with self.subTest(field=key):
                apps = pd.read_csv(ROOT / "recruitment" / "applications.csv")
                apps.loc[1, key] = bad
                with self.assertRaises(ValueError):
                    recruitment.per_person(apps)

    def test_metricframe_matches_transcript(self):
        ref = ROOT / "recruitment" / "expected.txt"
        self.assertEqual(output_of(recruitment.main), ref.read_text(encoding="utf-8"))


class Events(unittest.TestCase):
    def test_unique_monotonic_ids_and_valid_days(self):
        data = rows("ownership", "changes.csv")
        self.assertEqual(len(data), 10)
        self.assertEqual(len({r["event"] for r in data}), 10)
        seen = defaultdict(list)
        for r in data:
            for key in ("effective", "recorded"):
                self.assertEqual(datetime.strptime(r[key], "%Y%m%d").strftime("%Y%m%d"), r[key])
            seen[r["team"]].append((int(r["recorded"]), int(r["event"])))
        self.assertEqual(set(seen), {"38100", "38200", "38300", "38400"})
        for timeline in seen.values():
            ids = [event for _, event in timeline]
            self.assertEqual(ids, sorted(ids))
            self.assertEqual(timeline, sorted(timeline))

    def test_cutoffs_against_source_rows(self):
        events = rows("ownership", "changes.csv")

        def lookup(team, day, cutoff):
            eligible = [(int(r["effective"]), int(r["recorded"]), int(r["event"]), r["owner"])
                        for r in events if int(r["team"]) == team
                        and int(r["effective"]) <= day and int(r["recorded"]) <= cutoff]
            return max(eligible)[-1] if eligible else None

        self.assertEqual(lookup(38100, 20260111, 20260111), "A")
        self.assertEqual(lookup(38100, 20260111, 20260112), "B")
        self.assertEqual(lookup(38200, 20260111, 20260112), "Y")
        self.assertIsNone(lookup(38200, 20260109, 20260112))
        for team in (38300, 38400):
            self.assertEqual(lookup(team, 20260111, 20260112), "B")

    def test_backdated_replacement_is_earlier_than_the_wrong_assignment(self):
        history = [(r["owner"], r["effective"], r["recorded"])
                   for r in rows("ownership", "changes.csv") if r["team"] == "38400"]
        self.assertEqual(history, [("A", "20260101", "20260101"),
                                   ("B", "20260110", "20260110"),
                                   ("C", "20260108", "20260112")])

    def test_postponement_is_a_distinct_case(self):
        dates = [(r["owner"], r["effective"], r["recorded"])
                 for r in rows("ownership", "changes.csv") if r["team"] == "38300"]
        self.assertEqual(dates, [("A", "20260101", "20260101"),
                                 ("B", "20260110", "20260110"),
                                 ("B", "20260115", "20260112")])


class Diagnostics(unittest.TestCase):
    def test_diagnostic_is_limited_and_token_is_removed(self):
        log = io.BytesIO(b"old line\n" * 9 + b"missing library secret-value\n")
        message = startup_error(log, "secret-value")
        self.assertEqual(len(message.splitlines()), 6)
        self.assertIn("missing library", message)
        self.assertNotIn("secret-value", message)


@unittest.skipUnless(runtime_ready(), "Prepare the pinned HydraDB runtime for integration tests")
class HydraDB(unittest.TestCase):
    def test_refuses_occupied_bolt_port(self):
        with socket.create_server((HOST, BOLT)):
            with self.assertRaises(OSError) as error:
                with local_node():
                    self.fail("A second node must never start on an occupied port.")
            self.assertEqual(error.exception.errno, errno.EADDRINUSE)

    def test_real_graph_including_known_mismatch(self):
        result = output_of(ownership.main)
        ref = ROOT / "ownership" / "expected.txt"
        self.assertEqual(result, ref.read_text(encoding="utf-8"))
        self.assertIn("observed=B | required=A | unsupported", result)
        self.assertIn("observed=B | required=C | unsupported", result)


if __name__ == "__main__":
    unittest.main()

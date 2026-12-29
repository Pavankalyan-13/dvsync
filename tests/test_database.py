import sqlite3
import tempfile
import unittest
from pathlib import Path

from dvsync.db import connect, ensure_devices, get_cursor, initialize, save_page


class DatabaseRevisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "test.db")
        initialize(self.db)
        ensure_devices(self.db, [{"device_id": "LS01"}])
        self.con = connect(self.db)

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def reading(self, revision=1, temp=25.0):
        return {"reading_id": "LS01-000001", "revision": revision, "centre_id": "C01",
                "ts": "2026-11-19T00:00:00+05:30", "temp_c": temp, "load_kg": 100,
                "fan_on": True, "power": "grid"}

    def revision(self):
        row = self.con.execute("SELECT revision, temp_c FROM readings WHERE device_id='LS01'").fetchone()
        return tuple(row) if row else None

    def test_new_reading_is_inserted(self):
        counts = save_page(self.con, "LS01", [self.reading()], "cursor-1")
        self.assertEqual(counts, (1, 1, 0))
        self.assertEqual(self.revision(), (1, 25.0))
        self.assertEqual(get_cursor(self.con, "LS01"), "cursor-1")

    def test_higher_revision_replaces_previous(self):
        save_page(self.con, "LS01", [self.reading(1, 25.0)], "c1")
        counts = save_page(self.con, "LS01", [self.reading(2, 26.5)], "c2")
        self.assertEqual(counts, (1, 0, 1))
        self.assertEqual(self.revision(), (2, 26.5))

    def test_same_revision_is_ignored(self):
        save_page(self.con, "LS01", [self.reading(2, 26.5)], "c1")
        counts = save_page(self.con, "LS01", [self.reading(2, 99.0)], "c2")
        self.assertEqual(counts, (1, 0, 0))
        self.assertEqual(self.revision(), (2, 26.5))

    def test_lower_revision_does_not_replace_newer(self):
        save_page(self.con, "LS01", [self.reading(2, 26.5)], "c1")
        counts = save_page(self.con, "LS01", [self.reading(1, 20.0)], "c2")
        self.assertEqual(counts, (1, 0, 0))
        self.assertEqual(self.revision(), (2, 26.5))

    def test_cursor_and_reading_are_saved_together(self):
        save_page(self.con, "LS01", [self.reading()], "next-page-token")
        self.assertEqual(get_cursor(self.con, "LS01"), "next-page-token")
        self.assertEqual(self.con.execute("SELECT count(*) FROM readings").fetchone()[0], 1)
        # A repeated copy is unchanged and must not create a second row.
        counts = save_page(self.con, "LS01", [self.reading()], "next-page-token-2")
        self.assertEqual(counts, (1, 0, 0))
        self.assertEqual(self.con.execute("SELECT count(*) FROM readings").fetchone()[0], 1)

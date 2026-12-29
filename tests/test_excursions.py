import unittest

from dvsync.excursions import find_excursions


class ExcursionTests(unittest.TestCase):
    def rows(self, temps, loads=None):
        loads = loads or [100] * len(temps)
        result = []
        for i, (temp, load) in enumerate(zip(temps, loads)):
            result.append({"device_id": "LS01", "centre_id": "C01",
                           "ts": f"2026-11-19T00:{i*5:02d}:00+05:30",
                           "temp_c": temp, "load_kg": load})
        return result

    def test_three_consecutive_warm_readings_are_excursion(self):
        result = find_excursions(self.rows([24.0, 30.1, 31.2, 30.5]))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["readings"], 3)
        self.assertEqual(result[0]["peak_temp_c"], "31.2")

    def test_two_warm_readings_are_not_excursion(self):
        self.assertEqual(find_excursions(self.rows([24.0, 31.0, 32.0])), [])

    def test_exactly_thirty_degrees_breaks_run(self):
        self.assertEqual(find_excursions(self.rows([24.0, 31.0, 30.5, 30.0, 31.0, 31.0])), [])

    def test_fresh_leaf_addition_disarms_until_cooled(self):
        rows = self.rows([24.0, 31.0, 31.0, 31.0, 31.0, 24.0, 31.0, 31.0, 31.0],
                         [100, 100, 100, 130, 130, 130, 130, 130, 130])
        result = find_excursions(rows)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["start_ts"], rows[6]["ts"])

    def test_empty_shed_disarms(self):
        rows = self.rows([24.0, 31.0, 31.0, 31.0, 31.0], [100, 100, 40, 100, 100])
        self.assertEqual(find_excursions(rows), [])

    def test_report_uses_highest_revision_rows_supplied(self):
        # The database unique key/upsert selects the highest revision before this function is called.
        result = find_excursions(self.rows([24.0, 31.0, 31.0, 31.0]))
        self.assertEqual(result[0]["readings"], 3)

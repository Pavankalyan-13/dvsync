import unittest

from dvsync.http_client import retry_delay


class RetryDelayTests(unittest.TestCase):
    def test_exponential_backoff_with_jitter(self):
        self.assertEqual(retry_delay(1, random_value=0.1), 0.6)
        self.assertEqual(retry_delay(2, random_value=0.0), 1.0)
        self.assertEqual(retry_delay(5, random_value=0.25), 8.0)

    def test_retry_after_takes_precedence(self):
        self.assertEqual(retry_delay(1, "2", random_value=0.2), 2.0)
        self.assertEqual(retry_delay(1, "0"), 0.0)
        self.assertEqual(retry_delay(1, "not-a-number", random_value=0.0), 0.5)

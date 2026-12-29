import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MockGatewayIntegrationTests(unittest.TestCase):
    def test_day_one_sync_saves_pages_and_continues_after_offline_device(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        token = "integration-" + str(os.getpid())
        env = os.environ.copy()
        env["ELAILINK_MOCK_TOKEN"] = token
        server = subprocess.Popen(
            [sys.executable, str(ROOT / "mock_gateway" / "elailink_mock.py"), "--day", "1", "--port", str(port), "--quiet"],
            cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        )
        try:
            first_line = server.stdout.readline().strip()
            self.assertIn(f"http://127.0.0.1:{port}", first_line)
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                config = tmp_path / "dvsync.ini"
                db = tmp_path / "integration.db"
                config.write_text(
                    f"[gateway]\nbase_url=http://127.0.0.1:{port}\ntimeout_seconds=1\npage_limit=100\nmax_attempts=2\n"
                    f"[sync]\nworkers=4\ndb_path={db}\nlog_path={tmp_path / 'logs' / 'test.log'}\n"
                    f"[report]\nexcursions_csv={tmp_path / 'reports' / 'excursions.csv'}\n",
                    encoding="utf-8",
                )
                env["DVSYNC_TOKEN"] = token
                proc = subprocess.run([sys.executable, "-m", "dvsync", "sync", "--config", str(config)],
                                      cwd=ROOT, env=env, capture_output=True, text=True, timeout=35)
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn("LS07", proc.stdout)
                con = sqlite3.connect(db)
                try:
                    count = con.execute("SELECT count(*) FROM readings").fetchone()[0]
                    devices = con.execute("SELECT count(DISTINCT device_id) FROM readings").fetchone()[0]
                    self.assertEqual(count, 1985)
                    self.assertEqual(devices, 7)
                    self.assertIsNotNone(con.execute("SELECT cursor FROM sync_state WHERE device_id='LS01'").fetchone()[0])
                finally:
                    con.close()
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
            if server.stdout:
                server.stdout.close()

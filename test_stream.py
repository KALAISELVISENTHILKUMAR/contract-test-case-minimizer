import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent


class LiveTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.inbox=Path(temp.name)/"inbox"
        self.inbox.mkdir()

    def start(self):
        return subprocess.Popen([sys.executable, str(ROOT/"stream.py"), "--inbox", str(self.inbox)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def request(self, process, data):
        process.stdin.write(json.dumps(data)+"\n")
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    def finish(self, process):
        process.stdin.close()
        self.assertEqual(process.wait(timeout=5),0)

    def test_accepts_sequential_updates_before_eof(self):
        record=json.loads((ROOT/"fixtures/tradeoff.json").read_text())
        dest=self.inbox/"metrics.json"
        dest.write_text(json.dumps(record))
        req={"scenario":"metrics.json","mode":"compare"}
        with self.start() as process:
            first=self.request(process,req)
            self.assertEqual(first["result"]["exact"]["runtime_ms"],60)
            dest.write_text("{")
            self.assertFalse(self.request(process,req)["accepted"])
            record["critical"].append("new-uncovered-contract")
            dest.write_text(json.dumps(record))
            second=self.request(process,req)
            self.assertIn("new-uncovered-contract",second["result"]["missing"])
            self.assertNotEqual(first["scenario_bytes_sha256"],second["scenario_bytes_sha256"])
            self.finish(process)

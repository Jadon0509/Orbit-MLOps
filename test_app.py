import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import app


class Lifecycle(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        target = patch.object(app, "DB", Path(temp.name)/"db")
        target.start()
        self.addCleanup(target.stop)

    def test_lifecycle(self):
        self.assertEqual(app.run({"action":"train","c":.5})["stats"]["Live"], "v1")
        self.assertEqual(app.run({"action":"promote","version":2})["stats"]["Live"], "v2")
        self.assertEqual(app.run({"action":"rollback"})["stats"]["Live"], "v1")

    def test_predict(self):
        out = app.run({"action":"predict"})
        self.assertAlmostEqual(sum(out["prediction"]["probabilities"]), 1)
        self.assertEqual(app.run({})["stats"]["Requests"], 1)

    def test_range(self):
        self.assertEqual(app.run({"action":"predict","features":[0]*13})["stats"]["Range flags"],1)

    def test_gate(self):
        app.run({})
        with app.sqlite3.connect(app.DB) as db:
            db.execute("INSERT INTO runs(c,f1) VALUES(1,.4)")
        with self.assertRaises(ValueError):
            app.run({"action":"promote","version":2})

    def test_invalid(self):
        for payload in [{"action":"predict","features":[1]}, {"action":"rollback"},
                        {"action":"train","c":"nan"}, {"action":"promote","version":99}]:
            with self.assertRaises(ValueError):
                app.run(payload)

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("csv_key_diff.py")


class CliTests(unittest.TestCase):
    def invoke(self, before, after, *options):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory, name) for name in ("before.csv", "after.csv")]
            for path, data in zip(paths, (before, after)):
                path.write_bytes(data.encode("utf-8"))
            return subprocess.run(
                [sys.executable, str(SCRIPT), *map(str, paths), *options],
                capture_output=True, text=True, check=False,
            )

    def test_composite_keys_and_changed_columns(self):
        r = self.invoke("desk,id,label\nA,1,old\nB,1,remove\n",
                        "label,id,desk\nnew,1,A\nadd,2,A\n",
                        "--key", "desk", "--key", "id")
        self.assertEqual(r.returncode, 1, r.stderr)
        report = json.loads(r.stdout)
        self.assertEqual(report["added"], [{"desk": "A", "id": "2"}])
        self.assertEqual(report["removed"], [{"desk": "B", "id": "1"}])
        self.assertEqual(report["changed"], [{"key": {"desk": "A", "id": "1"}, "columns": ["label"]}])

    def test_reordering_bom_quoted_newlines(self):
        r = self.invoke('\ufeffid,label\r\n1,"left,\nright"\r\n2,plain\r\n',
                        'label,id\nplain,2\n"left,\nright",1\n', "--key", "id")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["counts"], {"added": 0, "removed": 0, "changed": 0})

    def test_summary_does_not_print_values_or_keys(self):
        r = self.invoke("id,label\nsecret,old\n", "id,label\nsecret,new\n", "--key", "id", "--summary")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(json.loads(r.stdout), {"counts": {"added": 0, "removed": 0, "changed": 1}})

    def test_invalid_inputs(self):
        for snapshot, fragment in [
            ("id,label\n1,A\n1,B\n", "duplicate key"),
            ("id,label\n ,A\n", "blank key"),
            ("id,label\n1,A,C\n", "number of fields"),
            ("id,label\n1,\"unfinished\n", "near line"),
            ("id,id\n1,2\n", "duplicate column"),
            ("other,label\n1,B\n", "missing key columns"),
            ("id,name\n1,B\n", "schema mismatch"),
            ("", "missing or blank column"),
        ]:
            with self.subTest(snapshot=snapshot):
                r = self.invoke("id,label\n1,A\n", snapshot, "--key", "id")
                self.assertEqual(r.returncode, 2)
                self.assertIn(fragment, r.stderr)
                self.assertEqual(r.stdout, "")


if __name__ == "__main__":
    unittest.main()

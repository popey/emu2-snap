"""Regression checks for optimized execution and installed identity mismatches."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from validation import validate_metadata


class ValidationTests(unittest.TestCase):
    def test_metadata_mismatch_or_missing_field_is_rejected(self):
        recipe = dict(name='emu2', version='v2021.01-162-g9d8698d',
                      base='core24', confinement='strict', grade='stable')
        validate_metadata(dict(recipe), recipe)
        for field in recipe:
            with self.subTest(field=field):
                wrong = dict(recipe, **{field: 'devel' if field == 'grade' else 'wrong'})
                with self.assertRaisesRegex(RuntimeError, field):
                    validate_metadata(wrong, recipe)
                del wrong[field]
                with self.assertRaisesRegex(RuntimeError, field):
                    validate_metadata(wrong, recipe)

    def test_optimized_harness_executes_and_rejects_bad_dos_program(self):
        harness = Path(__file__).with_name('installed-test.py').resolve()
        for failure in ('exit', 'output'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                binary = root / 'fake-emu2'
                binary.write_text('#!/usr/bin/env python3\nimport sys\n'
                                  'if "-h" in sys.argv:\n'
                                  '    print("Usage: emu2 program")\n'
                                  '    sys.exit(0)\n'
                                  + ('sys.exit(37)\n' if failure == 'exit' else 'print("incorrect result")\n'))
                binary.chmod(0o755)
                p = subprocess.run([sys.executable, '-O', str(harness), '--binary', str(binary)],
                                   cwd=root, env=dict(os.environ, HOME=tmp, PYTHONOPTIMIZE='1'),
                                   text=True, capture_output=True, timeout=30)
                self.assertNotEqual(p.returncode, 0)
                report = json.loads((root / 'test-results/result.json').read_text())
                self.assertFalse(report['passed'])
                self.assertEqual([check['name'] for check in report['checks']], ['help', 'first'])
                self.assertIn('exit 37, expected 0' if failure == 'exit' else 'unexpected DOS output', p.stderr)


if __name__ == '__main__':
    unittest.main()

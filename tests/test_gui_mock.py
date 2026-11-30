import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


class GuiWithPretendTkinterTests(unittest.TestCase):
    def test_window_code_runs_without_errors(self):
        result = subprocess.run([sys.executable, os.path.join(HERE, "gui_mock_driver.py")],
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr[-3000:])
        self.assertIn("FAILS: []", result.stdout)


if __name__ == "__main__":
    unittest.main()

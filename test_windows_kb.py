import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from windows_kb import DEFAULT, load_articles, search

ROOT = Path(__file__).resolve().parent


class KnowledgeBaseTest(unittest.TestCase):
    def setUp(self):
        self.articles = load_articles(DEFAULT)

    def test_search_weighting_and_punctuation(self):
        self.assertEqual(search(self.articles, "PRINTER—Queue!", 1)[0]["id"], "printer-queue")
        self.assertEqual(search(self.articles, "Wi-Fi connected", 1)[0]["id"], "wifi-limited")
        self.assertEqual(search(self.articles, "Windows 11", 5), [])
        self.assertEqual(search(self.articles, "someunrelatedterm", 5), [])

    def test_invalid_schema_rejected(self):
        invalid = copy.deepcopy(self.articles[0])
        del invalid["steps"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"invalid.json"
            path.write_text(json.dumps([invalid]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid steps"):
                load_articles(path)
            path.write_text(json.dumps([self.articles[0]]*2), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate article ID"):
                load_articles(path)

    def invoke(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"windows_kb.py"), *args],
                              capture_output=True, text=True)

    def test_cli_search_list_and_show(self):
        results = self.invoke("search", "microphone", "--json", "--limit", "1")
        self.assertEqual(results.returncode, 0, results.stderr)
        self.assertEqual(json.loads(results.stdout)[0]["id"], "microphone-input")
        result = self.invoke("list", "--area", "Storage", "--json")
        self.assertEqual(len(json.loads(result.stdout)), 1)
        article = self.invoke("show", "printer-queue")
        self.assertIn("Test page".lower(), article.stdout.lower())
        self.assertIn("Escalate when", article.stdout)

    def test_cli_exit_status(self):
        self.assertEqual(self.invoke("show", "unknown").returncode, 1)
        self.assertEqual(self.invoke("search", "noise", "--limit", "0").returncode, 2)

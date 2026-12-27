"""Synthetic archive listings. No Codex account or network is required."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       "plugins/housekeeper/skills/find-chats/scripts"))
import search


def row(tid, name, updated=1):
    return {"id": tid, "name": name, "updatedAt": updated,
            "preview": "private content", "gitInfo": {"branch": "private-branch"},
            "cwd": "/private/path", "turns": [{"text": "private messages"}]}


class ArchiveSearchTests(unittest.TestCase):
    def lookup(self, query, *pages, limit=10):
        calls = []

        def request(method, params):
            self.assertEqual(method, "thread/list")
            for flag in ("archived", "currentAccountOnly", "useStateDbOnly"):
                self.assertIs(params[flag], True)
            self.assertEqual(params.get("cursor"), str(len(calls)) if calls else None)
            calls.append(params)
            return {"data": pages[len(calls)-1],
                    "nextCursor": str(len(calls)) if len(calls) < len(pages) else None}

        result = search.search(request, query, limit)
        self.assertEqual(len(calls), len(pages))
        self.assertFalse(result["partial"])
        return result

    def test_rank_across_pages_and_preserve_duplicate_titles(self):
        a = row("a", "Parser — initial setup", 90)
        b = row("b", "New parser setup", 10)
        c = row("c", "Parser setup", 1)
        d = row("d", "Parser setup", 2)
        result = self.lookup("  PARSER setup  ", [a, b], [b, c, d, row("e", "parser")])
        self.assertEqual(result["count"], 4)
        self.assertEqual([m["link"].split("/")[-1] for m in result["matches"]], list("dcba"))
        self.assertNotIn("private", json.dumps(result))

    def test_title_only_no_fallback_to_messages(self):
        result = self.lookup("private", [row("x", "Public"), row("y", None)])
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["matches"], [])

    def test_unicode_substrings_and_literal_punctuation(self):
        result = self.lookup("设置 C++", [row("a", "Ｃ＋＋ — 初始设置"), row("b", "C 设置")])
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["matches"][0]["link"], "codex://threads/a")
        self.assertEqual(self.lookup("#4", [row("b", "Issue #42")])["count"], 1)
        self.assertEqual(self.lookup(".*", [row("b", "Issue #42")])["count"], 0)

    def test_limit_applies_after_ranking(self):
        result = self.lookup("csv", [row("one", "CSV parser")], [row("two", "CSV")], limit=1)
        self.assertEqual(result["count"], 2)
        self.assertEqual([x["title"] for x in result["matches"]], ["CSV"])

    def test_repeating_cursor_is_partial(self):
        result = search.search(lambda *_: {"data": [row("x", "test")], "nextCursor": "abc"}, "test")
        self.assertTrue(result["partial"])
        self.assertEqual(result["count"], 1)

    def test_empty_query_cannot_list_everything(self):
        for query in (" ", "", "a" * 257):
            with self.assertRaises(ValueError):
                search.search(lambda *_: self.fail("unexpected listing"), query)


if __name__ == "__main__":
    unittest.main()

"""speak 技能怎麼用 tts_lexicon.py 的隔離測試；只用暫存資料夾，不讀本機真正的表。

tts_lexicon.py 是 media-toolkit 同步過來的副本，解析與找表規則的完整測試在 media-toolkit 的 tests/test_lexicon.py；
這裡只測 speak 依賴的行為：自帶那份夠用、TTS_LEXICON 取代自帶、找不到或壞掉都照原文念不報錯、不再合併其他 repo 的表。
"""

from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SPEAK = Path(__file__).resolve().parents[1] / "skills" / "speak"
sys.path.insert(0, str(SPEAK))
import tts_lexicon  # noqa: E402

TABLE = r"""# 讀音替換表

| 原文 | 改寫 | 說明 |
|:---|---:|---|
| 奇數 | 基數 | 奇讀 jī |
| 十一少一 | 十一少了一 | 少讀 shǎo |
| GPT-4 | `GPT four` | 反引號標出空白 |
| 壞掉的列 | | 改寫空白，容錯模式跳過 |
"""


def write(path: Path, text: str = TABLE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class SpeakLexiconTests(unittest.TestCase):
    def setUp(self) -> None:
        tts_lexicon._cache = None
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        env = {k: v for k, v in os.environ.items() if k != "TTS_LEXICON"}
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        err = contextlib.redirect_stderr(io.StringIO())
        err.__enter__()
        self.addCleanup(err.__exit__, None, None, None)

    def test_shipped_table_parses(self) -> None:
        self.assertGreater(len(tts_lexicon.parse(SPEAK / "tts-lexicon.md")), 0)

    def test_bundled_table_used_alone(self) -> None:
        skill = self.root / "home" / ".claude" / "skills" / "speak"
        own = write(skill / "tts-lexicon.md")
        path, table, used = tts_lexicon.load(skill)
        self.assertEqual((path, used), (str(own), [str(own)]))
        self.assertEqual(table["奇數"], "基數")
        self.assertNotIn("壞掉的列", table)
        self.assertEqual(tts_lexicon.speakable("奇數，十比十一少一，GPT-4", table), "基數，十比十一少了一，GPT four")

    def test_other_repos_are_not_merged(self) -> None:
        agents = self.root / "agents"
        skill = agents / "agent-speak" / "speak"
        write(skill / "tts-lexicon.md", "| 原文 | 改寫 |\n|---|---|\n| 奇數 | 自帶版 |\n")
        write(agents / "media-short-film" / "tts-lexicon.md", "| 原文 | 改寫 |\n|---|---|\n| 只在別份 | x |\n")
        _, table, _ = tts_lexicon.load(skill)
        self.assertEqual(table, {"奇數": "自帶版"})

    def test_env_var_replaces_bundled(self) -> None:
        skill = self.root / "s" / "speak"
        write(skill / "tts-lexicon.md")
        env_table = write(self.root / "elsewhere" / "x.md", "| 原文 | 改寫 |\n|---|---|\n| 奇數 | 環境變數版 |\n")
        with mock.patch.dict(os.environ, {"TTS_LEXICON": str(env_table)}):
            path, table, used = tts_lexicon.load(skill)
        self.assertEqual((path, used, table["奇數"]), (str(env_table), [str(env_table)], "環境變數版"))

    def test_not_found_keeps_text(self) -> None:
        path, table, used = tts_lexicon.load(self.root / "lonely" / "speak")
        self.assertIsNone(path)
        self.assertEqual((table, used), ({}, []))
        self.assertEqual(tts_lexicon.speakable("奇數", table), "奇數")

    def test_unreadable_table_means_no_table(self) -> None:
        skill = self.root / "s" / "speak"
        bad = skill / "tts-lexicon.md"
        bad.parent.mkdir(parents=True)
        bad.write_bytes(b"\xff\xfe\x00broken")
        path, table, _ = tts_lexicon.load(skill)
        self.assertIsNone(path)
        self.assertEqual(table, {})


if __name__ == "__main__":
    unittest.main()

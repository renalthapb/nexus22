import tempfile
import unittest
from pathlib import Path

from nexus22.envfile import load_env_file, parse_line, read_env_file


class EnvFileParser(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.root / ".env"
        self.path.write_text(
            "\ufeff# comment\n"
            "PLAIN=value\n"
            "export EXPORTED=yes\n"
            "SPACED = padded \n"
            "QUOTED='a b'\n"
            "WITH_COMMENT=keep # drop\n"
            "HASH=value#notcomment\n"
            "bad key=1\n"
            "NO_EQUALS\n"
            "\n",
            encoding="utf-8",
        )

    def test_parse_line_cases(self):
        self.assertIsNone(parse_line("# comment"))
        self.assertIsNone(parse_line(""))
        self.assertIsNone(parse_line("NO_EQUALS"))
        self.assertIsNone(parse_line("bad key=1"))
        self.assertEqual(parse_line("export A=1"), ("A", "1"))
        self.assertEqual(parse_line("B = 'x y'"), ("B", "x y"))
        self.assertEqual(parse_line("C=1 # note"), ("C", "1"))
        self.assertEqual(parse_line("D=a#b"), ("D", "a#b"))

    def test_read_env_file(self):
        values = read_env_file(self.path)
        self.assertEqual(
            values,
            {
                "PLAIN": "value",
                "EXPORTED": "yes",
                "SPACED": "padded",
                "QUOTED": "a b",
                "WITH_COMMENT": "keep",
                "HASH": "value#notcomment",
            },
        )

    def test_missing_file_is_empty(self):
        self.assertEqual(read_env_file(self.root / "absent.env"), {})

    def test_load_keeps_process_environment(self):
        target = {"PLAIN": "from-process", "OTHER": "x"}
        self.assertIs(load_env_file(self.path, target), target)
        self.assertEqual(target["PLAIN"], "from-process")
        self.assertEqual(target["EXPORTED"], "yes")
        self.assertEqual(target["OTHER"], "x")

    def test_load_override(self):
        target = {"PLAIN": "from-process"}
        load_env_file(self.path, target, override=True)
        self.assertEqual(target["PLAIN"], "value")


if __name__ == "__main__":
    unittest.main()

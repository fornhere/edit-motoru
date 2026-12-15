"""Çevrimdışı yönlendirme testleri. Model veya dış hizmet çalıştırmaz."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class AstraTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.out = self.root / "izleme deneme"
        self.source = self.root / "örnek video.mp4"
        self.source.touch()
        self.source.write_bytes(b"fixture")
        self.env = {**os.environ, "PATH": f"{self.root}:/usr/bin:/bin",
                    "TEST_ROOT": str(self.root)}
        for name, code in {
            "ffprobe": "echo 37.2",
            "agy": 'touch "$TEST_ROOT/forbidden"; exit 90',
            "claude": 'touch "$TEST_ROOT/forbidden"; exit 90',
            "codex": """#!/usr/bin/env python3
import os, sys
from pathlib import Path
args = sys.argv
assert args[1] == 'exec'
assert args[args.index('--model')+1] == 'gpt-6.3-astra'
assert args[args.index('--sandbox')+1] == 'read-only'
assert '--ephemeral' in args and os.getenv('BEYIN_V3_SKIP') == '1'
assert 'ASTRA_TAM_IZLEME' in sys.stdin.read()
with (Path(os.environ['TEST_ROOT'])/'calls').open('a') as f:
    f.write('1')
if os.getenv('FAIL'):
    sys.exit(42)
Path(args[args.index('--output-last-message')+1]).write_text(
    os.getenv('REPORT', 'ASTRA_TAM_IZLEME\\nörnek rapor'))
""",
        }.items():
            f = self.root / name
            f.write_text(code if code.startswith("#!") else "#!/bin/bash\n" + code)
            f.chmod(0o755)

    def tearDown(self):
        self.assertFalse((self.root / "forbidden").exists())

    def command(self, script, *args, expected=0):
        result = subprocess.run([SCRIPTS/script, *args], cwd=self.root, env=self.env,
                                capture_output=True, text=True, timeout=8)
        self.assertEqual(result.returncode, expected, result.stderr)

    def viewer(self, *options, expected=0, anchors="00:02, 00:17, 00:33"):
        self.command("izleyici/izlet.sh", self.source, "A", anchors, self.out, "test",
                     *options, expected=expected)

    def test_prepare_and_view(self):
        self.viewer("--yalniz-hazirla")
        self.assertFalse((self.root/"calls").exists())
        self.assertFalse((self.out/"test.bitti").exists())
        self.assertIn(str(self.source), (self.out/"test.istem.txt").read_text())
        self.viewer()
        self.assertEqual((self.out/"test.bitti").read_text().strip(), "0")
        self.assertEqual((self.out/"test.md").read_text().strip(), "örnek rapor")
        self.viewer(expected=2)
        self.assertEqual((self.root/"calls").read_text(), "1")

    def test_refuse_partial(self):
        self.env["REPORT"] = "Sesi dinleyemedim."
        self.viewer(expected=4)
        self.assertEqual((self.out/"test.bitti").read_text().strip(), "4")
        self.assertFalse((self.out/"test.md").exists())

    def test_invalid_time(self):
        self.viewer("--yalniz-hazirla", anchors="00:40", expected=1)
        self.assertFalse((self.root/"calls").exists())

    def test_no_fallback(self):
        self.env["FAIL"] = "1"
        self.viewer(expected=42)
        self.assertEqual((self.root/"calls").read_text(), "1")
        self.assertFalse((self.out/"test.md").exists())

    def test_legacy_and_queue(self):
        prompt = self.root/"istem.txt"
        prompt.write_text("Dinle")
        self.command("carbon.sh", "sor", prompt, self.root/"eski.md")
        self.command("ses/kor_tur/kuyruk.sh", prompt)
        self.assertTrue((self.root/"yanit.md").exists())
        self.assertEqual((self.root/"calls").read_text(), "11")


if __name__ == "__main__":
    unittest.main()

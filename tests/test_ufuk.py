"""Kısa bir konuşmada bölüm ufku, kaynaklar ve gözlem notları."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from prova import prepare


class Ufuk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.out = self.work / "hazırlık"
        self.source = self.work / "plan.json"
        doc = (ROOT / "references/YONETIM.md").read_text()
        self.plan = json.loads(re.search(r"```json\n(.*?)\n```", doc, re.S)[1])
        self.a, self.b = self.plan["bolumler"]
        with wave.open(str(self.work / self.plan["konusma"]), "wb") as voice:
            voice.setparams((1, 2, 48000, 0, "NONE", ""))
            voice.writeframes(b"\0" * 48000 * 2 * 12)

    def build(self, **kwargs):
        self.source.write_text(json.dumps(self.plan))
        return prepare(self.source, self.out, **kwargs)

    def read(self, name):
        return (self.out / (name + ".md")).read_text()

    def test_documented_example_and_handoff(self):
        self.a["bakis"].update(karakter="Dinliyor", risk="Hece örtülüyor", malzeme="İki kayıt")
        result = self.build(ufuk=True)
        self.assertEqual(result["kare"], 360)
        self.assertEqual(result["bolumler"][1]["ornek_bas"], 384000)
        self.assertIn(self.plan["iz"], self.read("UFUK"))
        self.assertIn(self.a["bakis"]["risk"], self.read("UFUK"))
        self.assertIn(self.b["bakis"]["dil"], self.read("UFUK"))
        self.assertIn("ufuk-secim.md", self.read("UFUK"))
        for key in ("kesif", "dil", "cikis", "karakter", "risk", "malzeme"):
            value = self.a["bakis"][key]
            self.assertIn(value, self.read("ufuk-secim"))
            self.assertIn(value, self.read("yon-secim"))
        self.assertIn(self.b["ufuk"], self.read("yon-secim"))
        self.assertIn(self.a["bakis"]["cikis"], self.read("yon-dinle"))
        self.assertNotIn(self.a["bakis"]["karakter"], self.read("yon-dinle"))
        self.assertNotIn(self.b["bakis"]["dil"], self.read("yon-secim"))
        self.assertIn("00:00.000–00:08.000", self.read("yon-secim"))
        self.assertIn(self.a["sahneler"][0]["odak"], self.read("BAKIS"))
        self.assertIn(self.a["sahneler"][0]["ses"], self.read("SES"))
        for file in self.out.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+\.md)\)", file.read_text()):
                self.assertTrue((self.out / link).is_file(), link)

    def test_cut_inside_result(self):
        self.a["sahneler"][0]["son_sn"] = 8.1
        with self.assertRaisesRegex(ValueError, "secim.*sonuç bölümün dışında"):
            self.build()
        self.assertFalse(self.out.exists())

    def test_invalid_end_time(self):
        for end in (0, .001, -1, 13, True, "7", float("nan")):
            self.a["sahneler"][0]["son_sn"] = end
            with self.subTest(end=end), self.assertRaisesRegex(ValueError, "son_sn"):
                self.build()

    def test_partial_plan_does_not_fall_back(self):
        for obj, key in [(self.plan, "iz"), (self.a, "ufuk"), (self.b, "bakis"),
                         (self.b["bakis"], "kesif"), (self.a["bakis"], "cikis"),
                         (self.a["bakis"], "dil"), (self.a["sahneler"][0], "odak")]:
            value, obj[key] = obj[key], " "
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                self.build()
            obj[key] = value
            self.assertFalse(self.out.exists())

    def test_old_draft_needs_explicit_direction_for_new_production(self):
        self.plan.pop("iz")
        for b in self.plan["bolumler"]:
            b.pop("bakis")
        with self.assertRaisesRegex(ValueError, "iz eksik"):
            self.build(ufuk=True)
        self.build(kurgu=True)
        self.assertFalse((self.out / "BAKIS.md").exists())

    def test_preserved_and_quiet_passages_need_no_invented_action(self):
        scene = self.a["sahneler"][0]
        scene.update(tur="koru")
        del scene["odak"], scene["beklenti"]
        self.build(ufuk=True)
        self.assertIn("Koru", self.read("BAKIS"))
        self.assertIn("Nefes", self.read("BAKIS"))

    def test_sequence_times_and_local_scope(self):
        video = self.work / "kısa çekim.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "testsrc2=size=96x54:rate=10:duration=1", "-c:v", "mpeg4", str(video)],
                       check=True)
        ref = {"kaynak": video.name, "neden": "Yalnız seçimdeki ayrıntı."}
        self.a["referanslar"] = [ref]
        for times in ([.1], [.1,.1], [.3,.2], [0,1], [False,.2], [-1,0], [0,"sn"]):
            ref["anlar"] = times
            with self.subTest(times=times), self.assertRaises(ValueError):
                self.build()
            self.assertFalse(self.out.exists())
        ref.update(sn=0, anlar=[0,.2,.8])
        with self.assertRaisesRegex(ValueError, "anlar"):
            self.build()
        ref.pop("sn")
        self.plan["referanslar"] = [dict(kaynak=video.name, sn=0, neden="Ortak örnek")]
        result = self.build()
        self.assertEqual(result["referans"], 2)
        self.assertEqual(len(list(self.out.glob("*.jpg"))), 3)
        self.assertIn("kare-03.jpg", self.read("ufuk-secim"))
        self.assertIn("kare-03.jpg", self.read("yon-secim"))
        self.assertIn("Ortak örnek", self.read("yon-dinle"))
        self.assertNotIn("kare-03.jpg", self.read("yon-dinle"))
        self.assertNotIn(ref["neden"], self.read("yon-dinle"))

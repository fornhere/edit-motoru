"""Yerel, kısa örneklerle yönetmen hazırlığını denetler."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import wave

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from prova import prepare


class Preparation(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.out=self.root/"çıktı"
        self.config=self.root/"plan.json"
        with wave.open(str(self.root/"ses.wav"),"wb") as f:
            f.setparams((1,2,48000,48000,"NONE",""))
            f.writeframes(b"\0"*96000)
        self.spec=dict(ad="Örnek",yon="İz",fps=30,konusma="ses.wav",
                       bolumler=[dict(ad="ilk",kare=13,ufuk="bir"),
                                 dict(ad="son",kare=17,ufuk="iki")])

    def run_plan(self, **options):
        self.config.write_text(json.dumps(self.spec))
        return prepare(self.config,self.out, **options)

    def scenes(self):
        first, second = self.spec["bolumler"]
        first["sahneler"] = [
            dict(sn=0, tur="olay", beklenti="Sonuç ucuz.", sahne="Fiş uzuyor.",
                 etki="Kargo üründen pahalı.", ses="Yazıcı bir an takılır."),
        ]
        second["sahneler"] = [
            dict(sn=13/30, tur="goster", sahne="Gerçek fatura.", etki="Tutarı okuyorum."),
            dict(sn=0.8, tur="nefes", sahne="Fiş kalır.", etki="Düşünme payı."),
        ]
        return first["sahneler"], second["sahneler"]

    def test_creative_handoff(self):
        first, second = self.scenes()
        result = self.run_plan(kurgu=True)
        self.assertEqual(result["kare"], 30)
        overview = (self.out/"FIKIRLER.md").read_text()
        a, b = [(self.out/f"yon-{name}.md").read_text() for name in ("ilk", "son")]
        audio = (self.out/"SES.md").read_text()
        for field in ("sahne", "beklenti", "etki", "ses"):
            self.assertIn(first[0][field], a)
            self.assertNotIn(first[0][field], b)
        self.assertNotIn(second[0]["sahne"], a)
        self.assertIn(second[0]["sahne"], b)
        self.assertIn(first[0]["ses"], audio)
        self.assertIn("00:00.433", b)
        self.assertIn("+0 kare", b)
        self.assertIn("+11 kare", b)
        self.assertLess(overview.index(first[0]["sahne"]), overview.index(second[0]["sahne"]))

    def test_legacy_timing_is_not_a_creative_plan(self):
        with self.assertRaisesRegex(ValueError, "ilk"):
            self.run_plan(kurgu=True)
        self.assertFalse(self.out.exists())
        self.run_plan()
        self.assertFalse((self.out/"FIKIRLER.md").exists())

    def test_incomplete_or_out_of_bounds(self):
        for change in ({"sn":0.1}, {"sn":1}, {"sn":False}, {"sn":float("nan")},
                       {"etki":" "}, {"sahne":42}, {"tur":"olay"}, {"tur":"belirsiz"},
                       {"ses":""}, {"sn":0.8}):
            with self.subTest(change=change):
                _, second = self.scenes()
                second[0].update(change)
                with self.assertRaisesRegex(ValueError, "son"):
                    self.run_plan()
                self.assertFalse(self.out.exists())
        self.spec["bolumler"][1].pop("sahneler")
        with self.assertRaisesRegex(ValueError, "son"):
            self.run_plan()

    def test_callback_kept_and_flagged_across_sections(self):
        first, second = self.scenes()
        second[0].update(tur="koru", sahne="  Fiş    uzuyor. ", etki="Bu kez iade.")
        self.run_plan()
        overview = (self.out/"FIKIRLER.md").read_text()
        self.assertIn("00:00.000 ve 00:00.433", overview)
        self.assertIn(second[0]["etki"], overview)

    def test_exact_cut_and_no_overwrite(self):
        data=self.run_plan()
        a,b=data['bolumler']
        self.assertEqual((a['ornek_bit'],b['ornek_bas'],b['ornek_bit']),(20800,20800,48000))
        self.assertIn("13", (self.out/"yon-son.md").read_text())
        self.assertEqual(data["model"],"gpt-6.3-astra")
        with self.assertRaisesRegex(ValueError,"etiket"):
            self.run_plan()

    def test_missing_examples(self):
        self.spec["aile"]="Seçilmiş aile"
        with self.assertRaisesRegex(ValueError,"referans"):
            self.run_plan()

    def test_changed_recording(self):
        self.spec["pcm_sha256"]="a"*64
        with self.assertRaisesRegex(ValueError,"değişmiş"):
            self.run_plan()

    def test_reject_gap_and_collision(self):
        for field,value in [("bas",14),("bas",12),("ad","ilk"),("ad","../dışarı"),("kare",16)]:
            self.spec["bolumler"][1]={"ad":"son","kare":17,"ufuk":"son",field:value}
            with self.assertRaises(ValueError):
                self.run_plan()
            self.assertFalse(self.out.exists())

    def test_missing_file_leaves_no_project(self):
        self.spec["referanslar"]=[dict(kaynak="yok.mp4",sn=0,neden="a")]
        with self.assertRaisesRegex(ValueError,"Kaynak"):
            self.run_plan()
        self.assertFalse(self.out.exists())

    def test_actual_frame(self):
        p=self.root/"kare örneği.ppm"
        p.write_bytes(b"P6\n2 2\n255\n"+b"\x14\x42\x96"*4)
        self.spec.update(aile="A",referanslar=[dict(kaynak=p.name,neden="renk",aile=True)])
        self.run_plan()
        self.assertTrue((self.out/"kare-01.jpg").is_file())
        self.assertIn("renk",(self.out/"yon-ilk.md").read_text())


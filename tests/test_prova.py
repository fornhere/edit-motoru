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

    def run_plan(self):
        self.config.write_text(json.dumps(self.spec))
        return prepare(self.config,self.out)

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


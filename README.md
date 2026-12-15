# Edit Motoru • Forn AI

Sesinizi ve ekran kaydınızı bir ajana verip kendi tarzınızda bir YouTube videosu hazırlamak için kullandığım kurgu düzeni. Videoda kullandığım **13 Aralık 2026, 01.00** tarihli Forn Edit sürümünün paylaşılabilir kopyası.

**[Skill’i ZIP olarak indir](https://github.com/fornhere/edit-motoru/archive/refs/heads/main.zip)** · [Örnekler](ornekler/README.md) · [Beş adım](references/BASLA.md) · [Sürüm ve doğrulama](SURUM.md)

## En kısa kurulum

Dosya ve terminal erişimi olan ajanınıza şu mesajı verin.

```text
https://github.com/fornhere/edit-motoru adresindeki edit-motoru skill’ini kur.
Önce README.md ve SKILL.md dosyalarını incele. Kurulum dizininin adı
edit-motoru olsun. Eski sürümüm ve tercihlerim varsa üstüne yazma.
Kurulumdan sonra gerekli yerel araçları kontrol et, eksikleri bana bildir.
```

Yeni bir proje klasörü açın. Sesinizi ve ekran kaydınızı içine koyun. Yeni sohbette **“Edit motorumu kuralım”** yazın. Daha önce kurduysanız **“Yeni kaydım malzeme klasöründe, videomu kurgulayalım”** diyebilirsiniz.

Ben olsam ilk denemede şu mesajı da eklerdim.

```text
Önce sesimi dinle, tekrarları ve yanlış başlangıçları saniyeleriyle göster.
Kesimleri onayladıktan sonra kurgusunu beğendiğim örnekleri birlikte inceleyelim.
İlk 20 saniyeyi sesli göster. Onay almadan kalan videoya geçme.
```

## Elle kurulum

ZIP’i açın. İçinde doğrudan `SKILL.md`, `scripts/` ve `references/` bulunan dizinin adını **edit-motoru** yapın. Bu dizini bir kez kopyalayın. İç içe iki edit-motoru klasörü oluşmasın.

| Ortam | Hedef |
|---|---|
| Codex | `~/.agents/skills/edit-motoru/` |
| Claude Code | `~/.claude/skills/edit-motoru/` |
| Antigravity, tek proje | `<proje>/.agents/skills/edit-motoru/` |

Oturumu yeniden açın. Skill algılanmazsa ajana kurduğunuz dizindeki `SKILL.md` dosyasını gösterin. Projenizi bu dizinin dışında tutun.

## Neler gerekiyor?

- Skill’i ücretsiz paylaşıyorum. Model aboneliği veya kullanım ücreti ayrı olabilir. Hesap, anahtar ve model pakete dahil değil.
- Bu sürümde ajan rolleri için GPT-6.3 Astra kullanıldı. Otomatik sesli inceleme betikleri Codex CLI, ilgili model erişimi ve izinli bir sesli video aracı bekler. Başka ortamlarda yönergeler okunabilir. Ses veya video desteği yoksa eksik aşamayı kendiniz kontrol edin.
- Yerel araçlar Linux ortamında sınandı. Python 3.10 veya üstü, NumPy, Pillow, FFmpeg ve ffprobe gerekir. Kabuk betikleri Bash, GNU temel araçları ve flock kullanır. Windows’ta WSL ile aynı ortamı kurabilirsiniz. Türkçe harflerde sorun varsa `EDIT_FONT` değişkenine uygun bir TTF dosyasının yolunu verin.
- İsteğe bağlı birleşim panosu için OpenCV gerekir (`python3 -m pip install opencv-python-headless`).
- Kayıtları ajanınız analiz eder, sahneleri o üretir. Ne göstereceğini sizin malzemenize göre planlar ve gerekli sahne kodunu proje klasöründe kurar. Render için seçtiğiniz araca göre ek bağımlılık gerekebilir.

## Motor neyi saklıyor?

`zevk/` içinde beş boş klasör var. Her birindeki `.gitkeep` Git’in klasörü taşıması için boş bırakıldı. [Örnek notlar](ornekler/README.md) bu klasörlerden ayrıdır. Kendi kararlarınız, geri bildirimleriniz ve dosyalarınız proje klasörünüzde kalır. Motoru güncellerken bu klasörlere dokunmayın.

1. Ses ve ekran kaydını verin.
2. Tekrarları ayıklayıp konuşmayı sabitleyin.
3. Referansları ve ilk 20 saniyeyi değerlendirin.
4. Kalan bölümleri ortak ses üzerinde kurup birleştirin.
5. Başka bir gözle izleyin. Son kararı kendiniz verin.

Video bitince **“Turu yapalım”** yazın. Sonraki videoya taşınacak tek değişikliği birlikte seçin.

## İsteğe bağlı yerel deneme

Depo kökünde, gerekli araçlar kurulu bir Linux ortamında çalıştırın.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
bash ornekler/deneme.sh
```

Deneme iki renkli test klibini dört saniyelik sessiz bir MP4’te birleştirir. Kare ve ses süresini kontrol eder, inceleme panosu ve örnek izleyici istemi hazırlar. Model ya da hesap kullanmaz. Kendi videonuz için [uygulama notuna](references/ASTRA.md) bakın.

Yalnızca kullanma yetkiniz olan medyayla çalışın. Kişisel dosyalarınızı örnek olarak paylaşmayın. Harici bir modele göndermeden önce hangi dosyaların gideceğini kontrol edin.

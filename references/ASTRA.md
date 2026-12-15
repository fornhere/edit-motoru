# Uygulama notu

Araç yolları beceri köküne göre. Video projeleri kendi kurgu klasöründe çalışır. Bütün model görevlerinde gpt-6.3-astra kullan. Yerel görüntü, ses, kodlama, analiz ve lisanslı kaynak araçları asistana yardımcı olur. Başka bir yaratıcı model veya otomatik yedek çağırma.

## Asset kimliği

Kapak ve kurgu ayrı görsel kaynaklar. Bir kanal kapağı sahnede gösterilebilir. Kurgu için seçilen aileyi doğrularken önceki videodan giriş, değişim ve sonuç anlarını yeni sahnenin aynı aşamalarıyla karşılaştır. Tek kare çizimi gösterir. Bir geçişi değerlendirmek için kesiti kendi hızında izle. Örneğin bir klasöre bakarken kenar ışığına, içinden çıkan işe, etiketin oranına ve hareketin nasıl sonlandığına bak. Yeni nesneleri ve kamera fikrini sahnenin ihtiyacına göre tasarla.

## Ses ve kare sözleşmesi

- Kaynağı sakla. Kesimi ve durakları gerçekten dinle. Teknik kontrol için `python3 scripts/ses/kesim_denetim.py master.wav --klip dinle --json kesim.json` çalıştır. Tekrarda `--onceki eski-master.wav` ekleyebilirsin. İşaretli yerleri komşu cümleyle beraber dinle. Ses düzeyi ve ton farkları, kelime sonu ve eklem boşluğu önemlidir. Ritim bir sayıdan çıkmaz.
- Ana sesi sabitle. Projedeki kare hızını kullan. Standart 1920×1080, 30 fps. KARE-SOZLESMESI.md dosyasında bölümlerin başlangıcını, sonunu ve kare sayısını açıkça yaz. Kesim olursa çıkarılan aralıkları ana zamana bağlayan bir kayıt tut. Kırpılan ses bölgesinde görüntü hareketi atlıyor mu, vurgu ve efekt hâlâ oturuyor mu bak.
- Konuşma ve efektleri ayrı tut. Sessizlik tercihine uy. Kullanıcının sağladığı ve kullanımına izin verdiği sesleri kullan. Kaynak ve kullanım hakkını kaydet.

## İzleme ve ses denetimi

İzleyici açılışta, şüpheli bir geçişte veya tam kurguda işe yarar. A konuya yeni gelen, B deneyimli izleyici. İkisi de aynı Astra ailesinden, tahminleri gerçek tutma verisi sayılmaz. İzleme için bu işe açılmış dosyayı ve yeterli yetkiyi kullan. Sesli videoyu inceleme olanağı yoksa karelerden duyduğunu veya tümünü izlediğini iddia etme.

```bash
scripts/izleyici/izlet.sh "$VIDEO" A "00:02, 00:17, 00:33" "$CIKTI" ilk-A --yalniz-hazirla
```

Zamanları klibe göre seç. Bu biçim yalnızca istem hazırlar. Ayrı ve yetkili bir Astra oturumuna o istemi verebilirsin. Bayraksız çağrı, yerel Codex CLI üzerinden tek salt okunur Astra incelemesi başlatır ve model kullanımına girer. Yeni sürüme ayrı etiket ver. Eski raporu yeni inceleme olarak kullanma. Başarılı tam incelemede .bitti değeri 0 olur. Görüntü veya ses erişimi eksikse ya da çağrı başarısızsa o kontrol açık kalır. Başka modele geçilmez. Raporu dayanak saymadan önce sözü ve çapa anlarındaki görüntüyü bağımsız doğrula.

`scripts/astra.py sor istem.txt yanit.md` sesli görüntü denetimi için aynı çağrıyı yapar. Birden çok hazırlanmış kör istem için `scripts/ses/kor_tur/kuyruk.sh` var. Kör kontrolde eşlemeyi, eski cevapları ve şikâyeti denetçiye verme. Kaynakları tek tek açabildiğini ve işittiğini doğrula. Açık yetki olmadan özel görüntüyü dış hizmete yükleme.

Hareket ayrıntısı için `python3 scripts/goz.py video.mp4 0 8 pano.jpg --fps 4`. Şüpheli ana daha sık bak. Bu pano dinleme veya gerçek hızda izleme yerine geçmez. İzleme sonrasında yayın verisi varsa `scripts/izleyici/tutma.py` ile tahmini sınayabilirsin.

## Üretim ve teslim

- Süre ve belleğe göre üretimi sırala. Önce boş belleğe bak. Özel çizim gerektiğinde aynı anda ikinci bir ağır render açma. Görsel programı, yerel bağımlılıkları ve yeniden üretim komutunu projede bırak.
- Gerçek işi doğru kaynağa bağla. Temsilî görüntüyü açıkça işaretle. Özel notları ve yazışmaları kadraja taşıma. Kullanıcının onaylı kanal varlıklarını ve bütçesini esas al.
- Her bölümde video, atif.json (yapan, kaynak, lisans), olaylar.json (ana saniye ve olay) ve kısa el notu tut. Ekrandaki künye seçiminde lisans ve kullanıcı kararına uy. İç üretim notu görünmemeli. Onaylanmış parçayı etkileyen değişikliği belirt.
- `scripts/serbest/tam_birlestir.sh bolumler.json miks.wav cikti ETIKET` sessiz bölüm görüntülerini kare sayısıyla kontrol eder ve ana sesle birleştirir. JSON biçimi `{"fps":30,"bolumler":[{"ad":"b1","video":"/mutlak/b1.mp4","atif":"/mutlak/atif.json","kare":1587}]}`. Künye kapalıysa yalnızca gösterim girdisinde atıf yolu boş bırakılabilir. Asıl kaynak kaydını sakla.
- Tam render ve birleşimde donuk_kare.py, kare_kaybi.py, aykiri_kare.py ve uzun donma sonuçlarını görüntüyle incele. Kasıtlı hareketi ölçer için silme. Ana teslimi ve gerekiyorsa 30 MiB altında telefon parçalarını doğrula.

## Deneme kaydı

Her işte proje içinde kısa bir kayıt yeter. İzleyici açısından beklentiyi, değişen tek şeyi, sabitleri, klip ve saniyeyi, geçen süreyi, revizyonu ve sonucu yaz. Sonuç belirsizse açık kalsın. Karar istendiğinde önce kendi yargını ve dayanağını söyle. Kullanıcıya gerekiyorsa tek kısa seçim sun. Yeni bir deney uğruna aynı videoyu kendiliğinden iki kez üretme.

Geri bildirimde beğenileni de sürüm ve varsa saniyesiyle kaydet. Metinden doğan sorunu senaryoya, kurgudan doğanı yönetmene taşı. Bir sonraki iş öncesi temiz bir Astra önceki yönü, notları ve tepkileri okuyup gereksiz yönlendirmeleri budar. Motorun kalıcı yaratıcı tercihlerinde kullanıcının onayını esas al. Deney sonucunu otomatik kurala dönüştürme.

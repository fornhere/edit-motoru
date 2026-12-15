# Sürüm kaydı

## 15 Aralık 2026 · Bölüm ufukları

- Yeni projeler için `scripts/prova.py --ufuk` ortak hikâyeyi, bölümden bölüme geçen bilgiyi ve sahnelerin odağını bir araya getirir. Ayrı `ufuk-*.md` ve `yon-*.md` dosyaları verir. Referanslar ortak veya tek bir bölüme özel olabilir. Aynı kaynağın birden fazla anı sırayla incelenebilir.
- Birlikte görülmesi gereken anın sonunu `son_sn` ile belirtin. Bölüm oradan erken kesiliyorsa araç hangi aralığı gözden geçirmeniz gerektiğini bildirir. Görselin işe yarayıp yaramadığına videoyu izleyerek karar verin.
- Her parçada dev yazı, beklenmedik bir kırılma ve sürekli hareket isteyen eski yönler kaldırıldı. Sonucun okunması veya konuşmanın dinlenmesi için görüntü sabit kalabilir.
- Eski süre planları bayraksız, yalnız sahne fikri içeren taslaklar `--kurgu` ile kullanılabilir. Bu güncelleme mevcut proje ve zevk dosyalarını dönüştürmez.
- [Güncelleme adımları](README.md#daha-önce-kurduysanız) · [Dört saniyelik örnek](ornekler/README.md) · [Plan alanları](references/YONETIM.md#hazırlık-aracı)

## İlk paylaşım

Temel sürüm Forn Edit, 13 Aralık 2026 saat 01.00. Edit motorunun anlatıldığı 15 dakika 49 saniyelik videoda kullanılan sürüm esas alındı.

- Yönetim, Kadro, Astra ve ana skill metinlerindeki kanal bilgileri temizlendi. Son kurguya özel kareler, konuşmalar, video dosyaları ve kişisel yollar pakette yer almıyor.
- Prova, kare kontrolü, ses kesim denetimi, izleyici ve birleştirme araçları bu sürümden alındı. İzleyici kimlikleri genel iki örnekle değiştirildi. Proje başlatma aracı, kurulum notu ve dört saniyelik test bu dağıtıma eklendi.
- Kanala özgü karakter işleme, özel ses karşılaştırmaları, başka projelerin sahne kodu, geçmiş sürümler, kurulu makinenin işlem sırası, harici kitaplıklar ve yazı tipi dosyaları dağıtıma dahil edilmedi. Ana render ve kurgu kararları her proje için ajan tarafından hazırlanır.
- Kullanıcı dizinine bağlı Python ve yazı tipi yolları taşınabilir hâle getirildi. Birleştirici çıktı etiketini, toplam kareyi ve ses süresini kontrol eder.
- Otomatik izleyici çağrısı başlatmak model kullanımı gerektirir. Sadece inceleme metni hazırlamak için `--yalniz-hazirla` kullanın. Yerel testlerde gerçek model çağrısı yapılmaz. Sesli izlemeyi doğrulayamayan araç başarı bildirmez.

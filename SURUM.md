# Sürüm kaydı

Temel sürüm Forn Edit, 13 Aralık 2026 saat 01.00. Edit motorunun anlatıldığı 15 dakika 49 saniyelik videoda kullanılan sürüm esas alındı.

- Yönetim, Kadro, Astra ve ana skill metinlerindeki kanal bilgileri temizlendi. Son kurguya özel kareler, konuşmalar, video dosyaları ve kişisel yollar pakette yer almıyor.
- Prova, kare kontrolü, ses kesim denetimi, izleyici ve birleştirme araçları bu sürümden alındı. İzleyici kimlikleri genel iki örnekle değiştirildi. Proje başlatma aracı, kurulum notu ve dört saniyelik test bu dağıtıma eklendi.
- Kanala özgü karakter işleme, özel ses karşılaştırmaları, başka projelerin sahne kodu, geçmiş sürümler, kurulu makinenin işlem sırası, harici kitaplıklar ve yazı tipi dosyaları dağıtıma dahil edilmedi. Ana render ve kurgu kararları her proje için ajan tarafından hazırlanır.
- Kullanıcı dizinine bağlı Python ve yazı tipi yolları taşınabilir hâle getirildi. Birleştirici çıktı etiketini, toplam kareyi ve ses süresini kontrol eder.
- Otomatik izleyici çağrısı başlatmak model kullanımı gerektirir. Sadece inceleme metni hazırlamak için `--yalniz-hazirla` kullanın. Yerel testlerde gerçek model çağrısı yapılmaz. Sesli izlemeyi doğrulayamayan araç başarı bildirmez.

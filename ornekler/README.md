# Örnekler

Bunlar hayali bir kanalın örnek notları. Kendi tercihleriniz proje klasöründe yazılır. Örnekleri otomatik olarak içeri aktarmayın.

| Projedeki klasör | Örnek not |
|---|---|
| `zevk/tutanlar/` | İlk deneme, 00:07. İmleç hücreye vardığı anda sonuç ekrana geldi. Nereye bakacağımı hemen anladım. |
| `zevk/reddedilenler/` | İkinci deneme, 00:12. Sonucu okumaya çalışırken ikinci bir pencere açıldı. |
| `zevk/referanslar/` | Kendi ders kaydım, 01:10–01:22. Karmaşık kısımda ekran büyüdü, konuşma yavaşladı. |
| `zevk/gorusler/` | Tabloda sonucu göstereceğim zaman önce eski değeri görmeyi seviyorum. |
| `zevk/kimlik/` | Kendi logom malzeme/marka içinde. Koyu ve açık zemin için iki ayrı sürümüm var. |

## İlk deneme

```text
Önce ekran kaydımdaki iki tabloyu karşılaştır. İlk 20 saniyede sadece
değişen sonucu takip etmek istiyorum. Ses ve görüntü için ayrı ayrı
nerede karar vermem gerektiğini söyle. Bitince sesli önizlemeyi aç.
```

## Deneme dosyaları

[plan.json](plan.json) iki bölüm için yön ve süreleri, [bolumler.json](bolumler.json) ise üretilen videoların sırasını gösterir. [deneme.sh](deneme.sh) deneme dosyalarını geçici klasörde üretir. Bu örnekte gerçek kanal kaydı kullanılmaz.

Skill dizininden `bash ornekler/deneme.sh` komutunu çalıştırın. İlk klipteki kırmızı şeridin ikinci klipte yer değiştirmesine bakın. [Plan](plan.json) bu farkın hangi bölümde anlaşılması gerektiğini açıklar. Betiğin yazdığı geçici dizinde `hazirlik/` klasörünü açın.

| Dosya | Neye bakmalı? |
|---|---|
| `UFUK.md` | İki bölüm hangi soruyla birbirine bağlanıyor? |
| `ufuk-ilk.md`, `ufuk-son.md` | Her bölüme hangi kaynak kareleri gidiyor? |
| `yon-son.md` | İlk bölümün bıraktığı bilgi ve ikinci bölümün ana saati nerede? |
| `FIKIRLER.md`, `SES.md` | Sahne, beklenti ve ses kararları hangi anlara denk geliyor? |
| `BAKIS.md` | Görüntüyü izledikten sonra hangi etkiyi sınayacağız? |

Bu örnekte `ilk.mp4`, `son.mp4` ve `konusma.wav` dosyalarını deneme betiği oluşturur. Örneği kendi projenize uyarlarken kaynakları, süreleri ve soruları değiştirin. Referans saniyeleri kaynak klibin, sahne saniyeleri ana konuşmanın başından itibaren sayılır.

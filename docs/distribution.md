# Dağıtım kararları

29 Aralık 2026 · Yerel Windows denemesi. Genel dağıtım kararı bekliyor.

## Lisans

30 Aralık 2026 · S10–S13 menü denemeleri depodaki `data/sr2018.zip` arşivini kullanır. [USDA FoodData Central, SR Legacy Nisan 2018](https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip) verileri [USDA tarafından CC0 1.0 altında yayımlanır](https://fdc.nal.usda.gov/). Aktarımda dosya özeti kontrol edilir. Tarifler kurgusal ders örnekleridir. Türkçe açıklamalar yerel etiketlerdir. Bu veri lisansı proje kodunun lisansını belirlemez.

Bu denemelerde TürKomp verisi kullanılmadı. [TürKomp kullanım koşulları](https://turkomp.tarimorman.gov.tr/useofdata) ticari kullanım için ayrı sözleşme öngörüyor. [Ücret açıklaması](https://turkomp.tarimorman.gov.tr/about) ticari yazılımda yıllık ücreti belirtiyor. İleride bu kaynak değerlendirilirse verileri içe aktarmadan önce kullanım kapsamını ve izinleri ayrıca doğrula.

Proje sahibi kaynak kodun yeniden kullanım ve dağıtım koşullarını henüz seçmedi. Karar öncesinde hedef kitleyi, kaynak kodunun hangi koşullarda paylaşılacağını ve ticari dağıtım planını netleştir. Kararı ve kapsanan dosyaları kaydet, onaylanan metni depoya ekle. Proje için otomatik lisans seçilmez.

## Paket içeriği

Deneme paketinde CPython lisans metni ve çalışma zamanı paketlerinin dağıtım bilgileri bulunur. Yerel paketlerin bildirdiği lisanslar Pydantic, pydantic_core, annotated-types ve typing-inspection için MIT, typing_extensions için PSF-2.0'dır. Bu liste tam bir dağıtım denetimi değildir.

Parolalı yedekleme için yeni deneme paketi PyNaCl, cffi ve pycparser içerir. Kurulu paket üstverilerinde sırasıyla Apache-2.0, MIT-0 ve BSD-3-Clause bildirildi. Yerel kitaplıklar dahil tüm bildirimleri ayrıca incele. Dağıtım öncesinde Python, Rust, web arayüzü, simgeler, besin tabloları ve diğer veri kaynakları için köken, sürüm, lisans metni ve bildirimleri tek tek kontrol et.

## Yayın kontrolü

Paket testleri CPython ve sekiz Python bağımlılığının bildirdiği lisans dosyalarının boş olmadığını denetler. Buna libsodium bildirimi de dahildir. Metinlerin hukuki incelemesi ayrıca yapılmalıdır.

Kurulum dosyasını çalıştırmadan önce güvenilir ve bağımsız bir kanaldan alınan SHA-256 değerini kullan. PowerShell örneğinde `$dosya` yerel kurulum yolunu, `$beklenen` bu değeri temsil eder.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts/verify_installer.ps1 -Path $dosya -ExpectedSha256 $beklenen
```

Komut geçerli Authenticode imzası arar. Gösterilen imzalayanı beklenen yayıncıyla ayrıca karşılaştır. Yalnızca imzasız yerel deneme paketleri için `-AllowUnsignedTrial` eklenebilir. Bu seçenek özet uyuşmazlığını veya bozuk imzayı kabul etmez. Deneme sonucu yayın onayı sağlamaz.

- İmzalama kimliği ve anahtar yönetimini proje sahibiyle belirle. Anahtarları depoya koyma. Kurulum dosyasının imzasını ayrı bir makinede doğrula.
- Windows iş akışının başarılı çalışmasını, kullanıcı hesabıyla açılışı, kayıt kalıcılığını, yükseltmeyi, kaldırmayı ve ayrı hesapta geri yüklemeyi kaydet.
- Gerçek danışan verileri için bağımsız güvenlik ve bilimsel doğrulama tamamlanmadı. Denemelerde yalnız kurgusal kayıt kullan.

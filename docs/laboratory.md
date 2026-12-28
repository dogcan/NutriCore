# Biyokimyasal değerlendirme

Menü 41 bağımsızdır. [Menü 45 ve masaüstü Laboratuvar](client-workspace.md) v3 üzerinde danışana bağlı kayıt ve geçmişten karşılaştırma sunar. Yalnız kurgusal sayısal sonuç kullan. İsim, protokol numarası ve kişisel bilgi girme. Oturumdaki kayıtları aynı örnek vakaya ayır. Masaüstünde vaka geçişi form ve tabloyu temizler.

1. Test, birim, laboratuvar ve yöntem kodu, örnek türü, hazırlık koşulu, tarih ve sonucu rapordan aktar. Örneğin koşul alanına serum ve açlık bilgisi girilebilir.
2. Rapora ait bir veya iki sınırı işaretiyle gir. Konsolda eşitlik dahilse >= veya <= yaz. Boş sınır bilinmiyor anlamına gelir. Ölçüm değeri zorunludur. Ondalık ayırıcı olarak nokta veya virgül ve en fazla sekiz basamak kullanılabilir. Nitel sonuçlar ve “<5” gibi sınır bildiren ölçümler desteklenmez.
3. Aralığın yaş, cinsiyet, birim ve klinik duruma uygunluğunu doğrula. Program bunu kendiliğinden doğrulayamaz. Yalnız girilen sınırlar karşılaştırılır.
4. Önceki günü ve değeri girersen aynı vaka, test, laboratuvar, yöntem, birim ve örnek koşulları için doğrulama gerekir. Fark, son ölçümden önceki ölçümün çıkarılmasıdır. Önceki ölçüm güncel aralıkla sınıflandırılmaz.

[MedlinePlus, How to Understand Your Lab Results](https://medlineplus.gov/lab-tests/how-to-understand-your-lab-results/) referans aralığı ve sonucu etkileyen etmenler bölümleri 15 Aralık 2026’da incelendi. Aralık içinde veya dışında olmak tek başına sağlık ya da hastalık göstermez. Kritik değer alarmı, tedavi hedefi ve bağımsız klinik doğrulama yoktur.

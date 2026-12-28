# Menü 33 · Öğün analizi

Öğün taslağı oturuma aittir. Vaka seçmek gerekmez. Her açık vakanın ayrı taslağı vardır. Menü 11’de boş etiket bağımsız taslağı açar. Kaydedilmeyen taslak program kapanınca silinir. V3 dosyasında [44 → 5](client-workspace.md) tek öğünü kaydeder.

## Kullanım

1. Önceden yüklenmiş USDA kataloğuyla 33'ü aç. Temel veri için Menü 23, genişletilmiş ögeler için 26, USDA ev ölçüleri için 27 kullanılır. Sonradan yapılan aktarımlar ve tarif değişiklikleri mevcut satırları değiştirmez. Güncel veri için satırı yeniden ekle.
2. **1** ile FDC kimliği, Türkçe öneri veya İngilizce ad seç. Hazırlama durumunu kontrol et. 0 ile yenilebilir net gram gir veya besine özgü ölçüyü seçip çarpanını yaz.
3. **2** ile Menü 28 tarifini ekle. Son ağırlık ve porsiyon sayısı kullanılır. Girdiler korunmuş varsayılır. Ağırlık değiştiğinde son su bilinmez.
4. **3** ile Menü 31 profili seç ve Menü 32 senaryosunu uygula. Pişirme ve yağ dengesi daha önce hesaplanmış son ürün miktarlarına yeniden uygulanmaz. Tarif ve profillerde servis edilen gram veya porsiyon girilebilir. Örneğin 1/2 veya 1,5.
5. **4** satırın net gramını değiştirir. **5** satırı kaldırır. **6** tüm ögeleri ve satır katkılarını gösterir. **7** onayla temizler. **0** ana menüye döner.

## Örnek

Geçici SR Legacy kataloğunda 173424 kodlu haşlanmış yumurta 50 g, 171688 kodlu kabuklu elma 150 g ve Menü 28 ders çorbası 1 porsiyon (275 g) seçildi. Ölçüm veya beslenme önerisi değildir.

| Öge | 475 g öğün | 100 g | Tam veri |
|---|---:|---:|---:|
| Enerji | 314,4333 kcal | 66,1965 kcal | 3/3 |
| Protein | 15,1973 g | 3,1994 g | 3/3 |
| Su | ≥165,6500 g | ≥34,8736 g | 2/3 |
| Kullanılabilir karbonhidrat | — | — | 0/3 |

## Sonuçları okuma

Besin miktarı 100 g tabanından ölçeklenir. Tarif miktarı toplam değerin tüketilen gram / son gram veya tüketilen porsiyon / tarif porsiyonu oranıyla çarpılmasıdır. 100 g karşılığı tüm öğünün servis ağırlığına dayanır.

≥ bilinen katkıyı gösterir. Eksik satırdaki bilinen malzemeler de toplama girer. — hiçbir katkı hesaplanamadı anlamındadır. Gerçek sıfır korunur. Kapsam tam verili öğün satırı sayısıdır. Tek bir tarifte birden fazla eksik malzeme olması tek eksik öğün satırı sayılır. Bu oran ağırlığı veya ölçüm doğruluğunu göstermez. Ayrıntılı ekranda tarif içindeki eksik satırlar ayrıca listelenir.

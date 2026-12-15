# Menü 34 · Günlük beslenme planı

Taslak tek günü kapsar ve vakadan bağımsızdır. Vaka değiştirildiğinde aynı plan görünür. Başka bir vaka için 9 ile temizle. Uygulama kapanınca taslak silinir. Kataloğa ve danışan kayıtlarına yazılmaz.

1. **Yeni öğün** ile ad ve isteğe bağlı saat gir. Örneğin Kahvaltı ve 08:00. [Öğün ekranında](meal.md) besin, tarif veya pişirme sonucu ekle. 0 ile dolu öğünü plana aktar. ! geçerli düzenlemeyi iptal eder.
2. **Menü 33 taslağını kopyala** ile hazırladığın öğünü bağımsız olarak plana al. Sonraki miktar değişiklikleri kaynak taslağa yansımaz.
3. **Düzenle** ile ad, saat veya içerik değiştir. Saati kaldırmak için - gir.
4. **Sil** ile seçili öğünü onaylayarak kaldır.
5. **Öğün kopyala** ile yeni ad ve saat vererek aynı içeriği tekrar kullan.
6. **Satır taşı** ile kaynak öğünü, satırı ve hedef öğünü seç. Son satırı taşırken boşalacak öğünün kaldırılması için onay gerekir.
7. **Sırayı değiştir** ile öğünü istediğin konuma taşı. Saatler sıralamayı kendiliğinden değiştirmez.
8. **Tüm ögeler** ile günlük toplamları ve eksik verili öğün numaralarını incele. Öge sayısı kullandığın kataloğa bağlıdır.
9. **Planı temizle** ile yalnız günlük taslağı sıfırla. 0 ana menüye döner.

## Hesaplama

Her öğün Menü 33 motoruyla hesaplanır. Günlük toplamlar gösterim için yuvarlamadan önce birleştirilir. Porsiyon ve pişirme katsayıları ikinci kez uygulanmaz.

Bir öğünde bir öge kısmen biliniyorsa bilinen katkısı günlük toplama eklenir ve ≥ ile gösterilir. Hiç veri yoksa — görünür. Tam öğün sütunu o öge için eksiksiz öğünlerin sayısını gösterir. Örneğin üç öğünden birinde iki eksik malzeme varsa kapsam 2/3 olur. Değerlerin mevcut olması ölçüm doğruluğu veya beslenme yeterliliği göstermez.

Enerji payı, öğün enerjisinin planın toplam enerjisine oranıdır. Toplam sıfırsa veya herhangi bir öğünde enerji eksikse yüzdeler gösterilmez. Hedef karşılaştırması v0.3.4 kapsamındadır.

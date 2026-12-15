# Besin alternatifleri ve değişim sistemi

Menü 23 ile yerel USDA kataloğunu hazırladıktan sonra Menü 34’te günlük plan oluştur. Menü 36’da öğünü ve değiştirmek istediğin satırı seç. Katalog salt okunur açılır. Menü 33 taslağı ve kayıtlı tarifler korunur.

## Enerji veya tek öge

Besin veya tarif satırında tam ve pozitif değeri olan bir öge seç. Alternatifi Türkçe veya İngilizce adıyla ya da FDC kimliğiyle bul. İki besinde de öge kodu, adı ve birimi uyuşmalı. Alternatifin değeri eksik veya sıfırsa hesap durur.

Yeni gram = eski satırdaki öge miktarı × 100 g / alternatifin 100 g içindeki öge miktarı. Örneğin 5 g protein için 100 g’da 20 g protein içeren kurgusal bir besinden 25 g gerekir. Diğer ögeler değişebilir.

## Klasik değişim grubu

[KSÜ Sağlık Uygulama ve Araştırma Hastanesi, Örnek Beslenme Planı](https://www.ksu.edu.tr/depo/belgeler/D%C4%B0Y.PL.001%20%C3%96RNEK%20BESLENME%20PLANI%202.SAYFA_1711081444538736.pdf), DIY.PL.001, 25.12.2015, revizyon 0, değişim listeleri. Gramlar 15 Aralık 2026 tarihinde kontrol edildi. Eğitim örneği altı grupta 24 kaydı kapsar. Ekmek, et, süt, yağ, sebze ve meyve gruplarında tek gram değeri olan örnekler seçildi. Tarifler ve liste dışı besinler bu yöntemle değiştirilemez.

Yeni gram = eski net gram × alternatifin bir değişim gramı / eski besinin bir değişim gramı. Örneğin 150 g elma 1,5 değişim eder. Aynı sayıda değişim için 180 g armut hesaplanır.

Kaynak grup ve miktarı verir. [FDC kimlikleri](../app/engine/exchange.py) NutriCore’un USDA SR Legacy eşleştirmeleridir. Örneğin dana eti için pişmiş köfte, sebzeler için tuzsuz haşlanmış kayıtlar seçildi. Adı, hazırlama yöntemini ve yenilebilir net ağırlığı kontrol et.

## Önizleme ve kapsam

Her iki yöntemde de gram iki ondalığa yuvarlanır. Günlük toplamlar bu miktarla yeniden hesaplanır. ≥ bilinen katkıyı, — eksik değeri veya hesaplanamayan farkı gösterir. Onay için e gir. Menü 35’te güncel planı hedeflerle tekrar karşılaştırabilirsin. Oturum kapanınca değişiklikler silinir.

Yalnız kurgusal eğitim vakalarında kullan. Klinik eşdeğerlik veya belirli bir hasta grubuna uygunluk doğrulanmadı. Alerji, intolerans, tercih, kültür, bütçe ve hazırlama olanakları otomatik denetlenmez.

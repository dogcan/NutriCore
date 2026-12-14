# Menü 32 • Senaryo 3

Yalnız pişirme suyunun tüketildiği, katı kaybı olmayan yemekler için eğitim hesabı.
Kişi başı son kütleyi tart. Profildeki 171413, 171025 veya 172336 kodlu yağların
yemeğe geçen kısmını ayrıca gir. Tamamı tüketildiyse karttaki miktarı yaz.
Bu değer bilinmiyorsa otomatik emilim tahmini yapılmaz. Diğer yağların tamamı kalır.

Varsayılan buharlaşma = toplam girdi − ayrılan yağ − son kütle.
Son su = kalan girdilerin su toplamı − varsayılan buharlaşma.
Enerji ve makrolar kalan gramlar üzerinden USDA verileriyle toplanır.
100 gram için toplamı son kütleye bölüp 100 ile çarp. Verimi tekrar uygulama.
Vitamin ve minerallerde seçilen USDA işlem kodları bir kez uygulanır.
Kapsam yüzdeleri ölçüm kesinliğini göstermez. Ek su, kütle kapsamını etkileyebilir.
Senaryo kaydedilmez. Kart gramları ve verim için gerçek üretim ölçümlerini kullan.

Yöntem dayanakları

- [EuroFIR](https://www.fao.org/uploads/media/reinivuvo_laitinen_2007_Eurofir_recipe_harmonisation_D2.2.12_M2.2.4_02.pdf)
- [FSANZ](https://www.foodstandards.gov.au/business/labelling/nutrition-panel-calculator/weight-change-factors)
- [USDA Release 6](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/retn/retn06.pdf)

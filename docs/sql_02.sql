-- DB Browser > foods.sqlite3 > Execute SQL. Her sorguyu ayrı çalıştır.
-- 1. Katalogdaki USDA kayıtlarının sayısı
SELECT s.provider, s.release, COUNT(*) AS besin_sayisi
FROM foods f JOIN sources s ON f.source_id=s.id
WHERE s.provider='USDA FoodData Central - SR Legacy'
GROUP BY s.id;

-- 2. Çiğ bütün yumurta. NULL = bilinmiyor.
SELECT f.name, c.nutrient, c.per_100g, c.unit, c.quality
FROM composition c JOIN foods f ON f.id=c.food_id
JOIN sources s ON s.id=f.source_id
WHERE s.provider='USDA FoodData Central - SR Legacy' AND f.external_id='171287';

-- 3. Tavuk göğsü araması. Çiğ ve pişmiş adlarını karşılaştır.
SELECT name, per_100g, ROUND(per_100g*1.5,2) AS protein_150g
FROM composition WHERE code='protein' AND name LIKE '%chicken%'
AND name LIKE '%breast%' AND provider='USDA FoodData Central - SR Legacy'
ORDER BY protein_150g DESC LIMIT 20;

-- 4. Sodyumu bilinmeyenler. Kaynak filtresini foods üzerinden uygula.
SELECT COUNT(*) AS eksik_sodyum FROM composition c
JOIN foods f ON f.id=c.food_id JOIN sources s ON f.source_id=s.id
WHERE s.provider='USDA FoodData Central - SR Legacy' AND c.code='na' AND c.per_100g IS NULL;

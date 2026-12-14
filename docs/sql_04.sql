-- foods.sqlite3 • Her besin için bir satır oluştur, ardından sınırları uygula.
-- Eksik değer NULL kalır ve karşılaştırmayı geçemez.
WITH per_food AS (
 SELECT f.external_id, f.name,
 MAX(CASE WHEN v.nutrient_code='energy' THEN v.amount END) AS kcal,
 MAX(CASE WHEN v.nutrient_code='protein' THEN v.amount END) AS protein,
 MAX(CASE WHEN v.nutrient_code='fat' THEN v.amount END) AS fat,
 MAX(CASE WHEN v.nutrient_code='na' THEN v.amount END) AS na,
 MAX(CASE WHEN v.nutrient_code='k' THEN v.amount END) AS potassium
 FROM foods f JOIN sources s ON s.id=f.source_id
 JOIN food_nutrients v ON v.food_id=f.id
 WHERE s.provider='USDA FoodData Central - SR Legacy' AND s.release='2018-04'
 GROUP BY f.id
)
SELECT *, ROUND(100.0*protein/NULLIF(kcal,0),2) AS protein_100kcal
FROM per_food
WHERE kcal<=200 AND protein>=15 AND fat<=10 AND na<=150 AND potassium<=300
ORDER BY protein DESC,external_id;

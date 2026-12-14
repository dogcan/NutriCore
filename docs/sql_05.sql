-- foods.sqlite3 | Menü 26 ile genişletilmiş aktarım sonrası. Değerler 150 gram için.
WITH amino AS (
 SELECT f.external_id,f.name,
 MAX(CASE WHEN nutrient_code='leu' THEN amount END) AS leu,
 MAX(CASE WHEN nutrient_code='ile' THEN amount END) AS ile,
 MAX(CASE WHEN nutrient_code='val' THEN amount END) AS val,
 MAX(CASE WHEN nutrient_code='protein' THEN amount END) AS protein
 FROM foods f JOIN food_nutrients v ON v.food_id=f.id
 JOIN sources s ON s.id=f.source_id
 WHERE s.provider='USDA FoodData Central - SR Legacy' AND s.release='2018-04'
 AND f.external_id IN ('171534','171496','175168')
 GROUP BY f.id
)
SELECT external_id,name,ROUND(leu*1.5,4) AS losin_g,
 ROUND((leu+ile+val)*1.5,4) AS bcaa_g,
 ROUND(1000*leu/NULLIF(protein,0),3) AS losin_mg_g_protein
FROM amino ORDER BY external_id;

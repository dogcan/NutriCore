-- foods.sqlite3 üzerinde menü 24 ilk kez açıldıktan sonra çalıştır.
SELECT f.external_id AS fdc_id, a.alias AS turkce, f.name AS usda,
       c.per_100g AS protein_100g, ROUND(c.per_100g * 1.5, 2) AS protein_150g
FROM aliases a JOIN foods f ON f.id=a.food_id
JOIN composition c ON c.food_id=f.id AND c.code='protein'
WHERE a.language='tr' AND a.alias LIKE 'Tavuk göğsü,%'
ORDER BY protein_150g DESC;

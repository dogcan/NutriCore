-- foods.sqlite3 • Menü 28 ile ilk tarif kaydedildikten sonra çalıştır.
SELECT r.id, r.name, i.pos, f.external_id, f.name AS ingredient,
       i.net_g, r.final_g, r.servings,
       ROUND(CAST(r.final_g AS REAL)/r.servings,2) AS portion_g
FROM recipes r JOIN recipe_items i ON r.id=i.recipe_id
JOIN foods f ON i.food_id=f.id ORDER BY r.id,i.pos;

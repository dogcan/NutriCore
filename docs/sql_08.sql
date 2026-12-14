-- foods.sqlite3 • Yalnız okuma. Her malzemenin gramı bir kez toplanır.
WITH totals AS (
  SELECT recipe_id, SUM(CAST(net_g AS REAL)) AS grams
  FROM recipe_items GROUP BY recipe_id
)
SELECT r.name, t.grams AS input_g, r.final_g,
       ROUND(100.0 * r.final_g / NULLIF(t.grams, 0), 2) AS yield_pct,
       ROUND(r.final_g - t.grams, 2) AS delta_g,
       ROUND(1.0 * r.final_g / r.servings, 2) AS portion_g
FROM recipes r JOIN totals t ON t.recipe_id = r.id;

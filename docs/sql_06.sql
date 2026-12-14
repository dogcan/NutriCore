-- foods.sqlite3 • Menü 27 ile porsiyon aktarımı sonrası
SELECT f.external_id,f.name,p.label,p.grams,
 ROUND(p.grams*v.amount/100,3) AS protein_g,s.provider
FROM portions p JOIN foods f ON f.id=p.food_id
JOIN sources s ON s.id=p.source_id
LEFT JOIN food_nutrients v ON v.food_id=f.id AND v.nutrient_code='protein'
WHERE f.external_id IN ('171287','171413','171534','172688','171688')
ORDER BY f.external_id,p.rowid;

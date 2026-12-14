-- Kişi başına girdi değerleri. Eksik satır varsa toplam NULL kalır.
WITH totals AS (
 SELECT p.id, p.label, p.card_id, p.release, m.pos, m.net_g,
        n.nutrient_code AS code, n.amount*m.net_g/100.0 AS val
 FROM card_profiles p JOIN card_matches m ON m.profile_id=p.id
 LEFT JOIN food_nutrients n ON n.food_id=m.food_id
 AND n.nutrient_code IN ('energy','na')
)
SELECT t.id,t.label,t.card_id,t.release,
 CASE WHEN COUNT(CASE WHEN code='energy' THEN val END)=json_array_length(b.items)
 THEN ROUND(SUM(CASE WHEN code='energy' THEN val END),2) END AS kcal,
 CASE WHEN COUNT(CASE WHEN code='na' THEN val END)=json_array_length(b.items)
 THEN ROUND(SUM(CASE WHEN code='na' THEN val END),2) END AS na_mg
FROM totals t JOIN batch_cards b ON b.id=t.card_id
GROUP BY t.id ORDER BY t.id;

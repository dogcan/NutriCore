-- Menü 30 ile yerel kopya kaydettikten sonra çalıştır.
WITH plan(kisi) AS (VALUES (100))
SELECT b.id, b.name, b.kind, b.revision, b.parent, plan.kisi,
       ROUND(SUM(CASE WHEN json_extract(j.value,'$.unit')='g'
         THEN CAST(json_extract(j.value,'$.net') AS REAL) ELSE 0 END)*plan.kisi, 3) AS net_g,
       ROUND(SUM(CASE WHEN json_extract(j.value,'$.unit')='adet'
         THEN CAST(json_extract(j.value,'$.net') AS REAL) ELSE 0 END)*plan.kisi, 3) AS adet,
       ROUND(b.portion*plan.kisi, 2) AS hedef_urun_g
FROM batch_cards b CROSS JOIN plan CROSS JOIN json_each(b.items) j
GROUP BY b.id, plan.kisi ORDER BY b.id DESC;

-- DB Browser > Open Database > practice.sqlite3 > Execute SQL
-- Her sorguyu ayrı seçip çalıştır. Yalnız sentetik eğitim verisi.
-- 1. SELECT sütunları, FROM tabloyu seçer.
SELECT id, name, preparation FROM foods ORDER BY id;

-- 2. WHERE satırları süzer. 150 g protein hesabı.
SELECT name, preparation, per_100g, per_100g * 1.5 AS protein_150g
FROM composition WHERE code='protein' ORDER BY protein_150g DESC;

-- 3. NULL ölçüm yok demek. 0 değeri bilinen sıfırdır.
SELECT name, preparation, per_100g, quality FROM composition WHERE code='na';
SELECT name, preparation FROM composition WHERE code='na' AND per_100g IS NULL;

-- 4. JOIN iki tabloyu kimlik üzerinden bağlar.
SELECT f.name, f.preparation, s.provider, s.release
FROM foods AS f JOIN sources AS s ON f.source_id=s.id;

-- 5. Her kayıttan 100 g. Tek değer bile eksikse toplamı boş bırak.
SELECT code, COUNT(*)-COUNT(per_100g) AS eksik,
       CASE WHEN COUNT(*)=COUNT(per_100g) THEN SUM(per_100g) END AS toplam
FROM composition WHERE code IN ('protein','na') GROUP BY code;

-- NutriCore 1. Tüm bileşim değerleri 100 g yenilebilir kısım içindir.
CREATE TABLE sources(
 id INTEGER PRIMARY KEY,
 provider TEXT NOT NULL CHECK(length(trim(provider))>0),
 release TEXT NOT NULL CHECK(length(trim(release))>0),
 license TEXT NOT NULL CHECK(length(trim(license))>0),
 url TEXT,
 UNIQUE(provider,release)
);
CREATE TABLE foods(
 id INTEGER PRIMARY KEY,
 source_id INTEGER NOT NULL REFERENCES sources(id),
 external_id TEXT NOT NULL CHECK(length(trim(external_id))>0),
 name TEXT NOT NULL CHECK(length(trim(name))>0),
 preparation TEXT NOT NULL CHECK(length(trim(preparation))>0),
 UNIQUE(source_id,external_id)
);
CREATE TABLE aliases(
 food_id INTEGER NOT NULL REFERENCES foods(id),
 language TEXT NOT NULL,
 alias TEXT NOT NULL CHECK(length(trim(alias))>0),
 verified INTEGER NOT NULL DEFAULT 0 CHECK(verified IN (0,1)),
 PRIMARY KEY(food_id,language,alias)
);
CREATE INDEX names ON aliases(language,alias);
CREATE TABLE nutrients(
 code TEXT PRIMARY KEY NOT NULL,
 name TEXT NOT NULL,
 unit TEXT NOT NULL CHECK(unit IN ('g','mg','µg','kcal','kJ'))
);
CREATE TABLE food_nutrients(
 food_id INTEGER NOT NULL REFERENCES foods(id),
 nutrient_code TEXT NOT NULL REFERENCES nutrients(code),
 amount REAL,
 quality TEXT NOT NULL CHECK(quality IN ('measured','calculated','estimated','reported','unknown','trace')),
 source_id INTEGER NOT NULL REFERENCES sources(id),
 source_record TEXT NOT NULL CHECK(length(trim(source_record))>0),
 PRIMARY KEY(food_id,nutrient_code),
 CHECK((amount IS NULL AND quality IN ('unknown','trace')) OR
       (typeof(amount) IN ('real','integer') AND amount>=0 AND amount<1e308
        AND quality NOT IN ('unknown','trace')))
);
CREATE TABLE portions(
 food_id INTEGER NOT NULL REFERENCES foods(id),
 label TEXT NOT NULL CHECK(length(trim(label))>0),
 grams REAL NOT NULL CHECK(typeof(grams) IN ('real','integer') AND grams>0 AND grams<1e308),
 source_id INTEGER NOT NULL REFERENCES sources(id),
 PRIMARY KEY(food_id,label)
);
CREATE VIEW composition AS
 SELECT f.id AS food_id,f.name,f.preparation,n.code,n.name AS nutrient,n.unit,
        v.amount AS per_100g,coalesce(v.quality,'unknown') AS quality,
        s.provider,s.release,s.license,v.source_record
 FROM foods f CROSS JOIN nutrients n
 LEFT JOIN food_nutrients v ON v.food_id=f.id AND v.nutrient_code=n.code
 LEFT JOIN sources s ON s.id=v.source_id;
INSERT INTO nutrients VALUES
 ('energy','Enerji','kcal'),('protein','Protein','g'),('fat','Yağ','g'),
 ('carb_total','Toplam karbonhidrat','g'),('carb_available','Kullanılabilir karbonhidrat','g'),
 ('fiber','Lif','g'),('water','Su','g'),('na','Sodyum','mg'),('k','Potasyum','mg'),
 ('ca','Kalsiyum','mg'),('mg','Magnezyum','mg'),('p','Fosfor','mg'),('fe','Demir','mg'),('zn','Çinko','mg');

# NutriCore

[![Windows CI](https://github.com/dogcan/NutriCore/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/dogcan/NutriCore/actions/workflows/windows.yml)
[![Sürüm](https://img.shields.io/badge/version-0.9.0-087F76)](CHANGELOG.md)
![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Tauri 2](https://img.shields.io/badge/Tauri-2-164E63?logo=tauri&logoColor=white)

NutriCore, beslenme ve diyetetik eğitimi için Türkçe bir Windows uygulamasıdır. USDA kataloğundan besin ve tarif seçebilir, günlük veya haftalık menüler oluşturabilir ve porsiyon değişikliklerinin besin ögelerine etkisini inceleyebilirsin.

[Hızlı başlangıç](#hızlı-başlangıç) · [Masaüstü kılavuzu](docs/desktop.md) · [Bilimsel standartlar](SCIENTIFIC_STANDARDS.md) · [Yol haritası](ROADMAP.md) · [English overview](#english-overview)

> [!IMPORTANT]
> Yalnızca kurgusal vakalar kullan. NutriCore geliştirme aşamasındadır. Bağımsız klinik doğrulaması tamamlanmamıştır. Tanı veya tedavi kararı için kullanılmamalıdır.

## Hızlı başlangıç

Windows’ta Git ve Python 3.13 kuruluysa PowerShell’i aç. Aşağıdaki komutlar projeyi indirir, sanal ortamı hazırlar ve **konsolu** başlatır.

```powershell
git clone https://github.com/dogcan/NutriCore.git
Set-Location NutriCore
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

1. **Kataloğu hazırla.** İlk kurulumda **23 → 1** ile projedeki USDA SR Legacy arşivini içe aktar. Mevcut bir kataloğun varsa [veri ve geçiş notlarını](ARCHITECTURE.md#besin-kataloğu) incele.
2. **İlk öğününü kur.** **33 → 1** ile `173424` kodlu haşlanmış yumurtayı seç. Gram girişi için `0`, miktar için `50` yaz. Aynı adımlarla `171688` kodlu elmadan 150 g ekle.
3. **Sonucu incele.** **33 → 6** ile besinlerin katkılarını karşılaştır. Eksik miktarlar sıfır sayılmaz. Bu örnek için danışan kaydı gerekmez.

Görsel editörü kullanmak için [Windows masaüstü derleme adımlarını](#windows-desktop-in-v040) izle. [Windows deneme paketi](docs/windows-trial.md) · [Lisans ve dağıtım](docs/distribution.md)

## Menü planlama

| Ne yapmak istiyorsun? | Nereden başlamalısın? |
| --- | --- |
| Günlük alternatifleri karşılaştırmak | [Günlük menü oluştur](docs/desktop.md#günlük-menü-oluşturma) ile en fazla üç alternatif üret. [Öğün sınırlarını](docs/desktop.md#öğün-sınırları) belirle veya [aday çıkmama nedenini](docs/desktop.md#aday-çıkmadığında) incele. |
| Bir haftayı planlamak | [Tarihe özel hedefler](docs/desktop.md#haftalık-menü-oluşturma) gir, korumak istediğin günleri sabitle ve [yenilemenin etkisini karşılaştır](docs/desktop.md#yenilemeyi-karşılaştırma-ve-geri-alma). |
| Sodyum ve karbonhidrat hesabını denemek | Kayıtlı bir v3 eğitim vakasında [sodyum sınırlarını](docs/desktop.md#haftada-günlük-sodyum-sınırları) ve [öğünlerin toplam KH payını](docs/desktop.md#haftalık-kh-dağılımı-ve-tarihli-öğün-sınırları) ayrı ayrı veya [aynı adayda](docs/desktop.md#sodyum-ve-toplam-kh-sınırlarını-birlikte-deneme) incele. Hedefleri sen girersin. |
| Alışverişi hesaplamak | [Çiğ miktar ve paket sayısını](docs/desktop.md#çiğ-alım-ve-paket-hesabı) hesapla, [fiyatları](docs/desktop.md#paket-fiyatı-ve-haftalık-maliyet) gir ve toplamı [haftalık bütçeyle karşılaştır](docs/desktop.md#haftalık-bütçeyle-karşılaştırma). |
| Planı saklamak | [Haftayı kaydet](docs/desktop.md#haftayı-kaydetme-ve-yeniden-açma) ve yedi günlük planı katalog olmadan yeniden aç. Fiyatlar, ölçümler ve bütçe alışveriş listesiyle kaydedilmez. |

### Örnek ekran

Kurgusal bir haftada kahvaltıyı seçtiğinde her günün öğün sınırını, karbonhidrat miktarını ve günlük toplam içindeki payını birlikte görebilirsin.

![Haftalık KH karşılaştırması. İlk gün kahvaltıda 48,7536 g karbonhidrat, günlük toplamın yaklaşık %23,14’ünü oluşturuyor.](docs/images/weekly-carbs.png)

**Proje rehberleri** · [Otomatik menü planı](docs/automatic-menu.md) · [Danışan takibi](docs/followup.md) · [V3 arşivi](docs/client-workspace.md) · [Çevrimdışı geçiş](docs/client-migration.md) · [Yedekleme](docs/portable-backup.md) · [Mimari](ARCHITECTURE.md)

## English overview

NutriCore is a Windows desktop and console application for nutrition education. Explore USDA food data, compare daily and weekly meal plans, and review how portion sizes affect nutrient totals. The interface and project guides are in Turkish.

**Use fictional cases only.** The software has not undergone independent clinical validation. See the [disclaimer](#disclaimer).

[Installation](#installation) · [First meal](#build-your-first-meal) · [Console menus](#menu-guide) · [Testing](#testing) · [Developer](#developer)

<details>
<summary><strong>Features, technology stack and module guides</strong></summary>

## Current Features

- Patient data validation
- Body Mass Index (BMI) calculation
- Adult BMI classification
- Reference body weight assessment
- Adjusted body weight simulation
- Scientific source registry
- Clinical rule management
- Interactive reference viewer
- Case histories, weight tracking, and body composition analysis
- Energy, macronutrient, protein, fluid, and mineral calculations
- USDA food composition data, Turkish food search, and household measures
- Home and food service recipes, cooking estimates, and single-meal analysis
- Daily meal planning with energy distribution and nutrient data coverage
- Disease-specific educational profiles, carbohydrate counting and laboratory comparisons
- Training-day analysis and portion optimization with personal targets
- Automated testing

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core calculation engine |
| Pydantic | Data validation |
| Pytest | Automated testing |
| Decimal | Numerical precision |
| SQLite | Local food, recipe and fictional client storage |
| Git | Version control |
| Tauri 2 and Rust | Windows desktop shell |
| React, TypeScript and Tailwind CSS | Desktop interface |

## Disease-specific education in v0.6.0

Use the desktop menu editor or console Menu 40 to review hypertension, cardiovascular nutrition, MASLD, irritable bowel syndrome, obesity or metabolic syndrome scenarios. Review one fictional adult profile at a time. The report separates user inputs, nutrient totals, guideline comparisons and personal targets. See the [profile guide in Turkish](docs/profiles.md).

## Laboratory assessment in v0.7.0

[Console option 41 and the desktop laboratory workspace](docs/laboratory.md) compare fictional quantitative measurements with the reporting laboratory’s own one-sided or two-sided intervals. The optional difference uses a confirmed comparable earlier sample. Menu 41 is temporary. Menu 45 and the desktop can save confirmed measurements to a v3 client record. The tool does not diagnose conditions, infer ranges or convert units.

## Sports nutrition in v0.8.0

[Training day analysis](docs/sports.md) is available in the editor and console option 42. Compare daily carbohydrate and protein references across four training loads, review personal targets, and inspect timing, leucine and BCAAs by meal. Missing available carbohydrate stays unknown even when total carbohydrate is present.

## Menu optimization in v0.9.0

[Console option 43 and the menu editor](docs/optimization.md) search the portion sizes you allow for existing foods and recipes. Compare energy and macronutrient targets with optional sodium and fiber constraints. Review the changes before applying them to the session plan. Allergy, cost and preference checks remain manual.

## Project Structure

- desktop — Tauri application and browser tests
- app/models — Data models
- app/engine — Calculation engine
- app/clinical — Clinical rules
- app/services — Application services
- app/database — Database components
- app/utils — Shared utilities
- tests — Automated tests

## Diabetes and kidney disease

The diabetes module includes an optional insulin arithmetic exercise for fictional adult cases. Select delivery method and insulin type separately. Enter a 24-hour total including basal and bolus insulin. A rough ratio estimate is shown separately. Only a manually entered meal ratio can produce the theoretical carbohydrate component. Never use the result to inject insulin, adjust a pump or correct glucose. See the [exercise guide in Turkish](docs/diabetes.md#i̇nsülin-ünitesi-alıştırması).

The desktop and console include [carbohydrate counting](docs/diabetes.md) by food, meal and day. The optional advanced exercise compares a learner's carbohydrate estimate with planned grams. It displays manually entered insulin-to-carbohydrate ratios, insulin sensitivity factors and fictional pre- and post-meal glucose values. Entries stay in memory. No insulin dose is recommended.

The desktop and console support separate adult type 1 and type 2 diabetes profiles in the menu editor and console Menu 39. Compare planned total carbohydrates with optional meal targets for type 1, or review meal shares and optional daily carbohydrate and energy targets for type 2. Both profiles show a fiber comparison. The software does not recommend treatment doses or predict glucose responses. See the [diabetes guide in Turkish](docs/diabetes.md).

Menu 38 compares a fictional adult chronic kidney disease scenario with a daily plan. Use the desktop menu editor or console Menu 38. The scenario is separate from the active case. Enter a verified stage and calculation weight, then confirm the scope. The comparison shows guideline references and optional user targets separately. See the [CKD guide in Turkish](docs/kidney.md).

## Visual meal planning in v0.5.0

Open the desktop menu editor to search the local USDA catalog and saved recipes. Change net grams, reorder meals and drag items between meals or use the destination selector. Daily totals, energy distribution and incomplete nutrient values update automatically.

Import USDA through console Menu 23 first. Switching clients clears the editor after confirmation when there are edits. V3 adds a separate plan archive. Case snapshots exclude the plan. See the [editor guide in Turkish](docs/editor.md).

## Fictional client records in v0.3.6

**Menu 37** saves a snapshot of the active case on request. Option 1 saves a separate copy. V2 adds case revisions. V3 adds dated plans, drafts and lab measurements in menus 44 and 45. Stress settings and report preferences stay in memory. The local file and separate backups use Windows user protection. Keep access to the original user profile. Delete backups separately. See the [storage guide in Turkish](docs/clients.md).

## Shared calculation services in v0.3.7

The console uses the same Python services available to future interfaces for BMI summaries, meal analysis, daily totals, target comparisons and exchange previews. These calculations run without opening a database. See the [service guide in Turkish](docs/calculations.md).

## Food alternatives and exchanges in v0.3.5

Use **36** to replace a daily plan line. Match energy or one nutrient, or choose a food from the same exchange group. Review the daily totals before confirming. The six groups contain 24 example USDA matches. Check preparation and allergens separately. See the [exchange guide in Turkish](docs/exchanges.md).

## Target comparison in v0.3.4

**Menu 35** compares the daily plan with the active case's energy and macronutrient targets from Menu 21. Confirm the case before comparing it with the shared plan. You can also enter a single target or a range for any nutrient in the plan.

The report identifies incomplete meals and withholds differences and percentages when data are missing. It describes planned amounts, not actual consumption or clinical adequacy. See the [target comparison guide](docs/targets.md).

## Daily meal planning in v0.3.3

Use **Menu 34** to build a plan for one day. Create a meal with **34 → 1** or copy the Menu 33 draft with **34 → 2**. You can set meal times, reorder meals, and move foods or recipes between them. Editing a copy leaves the original draft unchanged.

Select **34 → 8** to see daily totals and identify meals with incomplete data for each nutrient. Energy percentages appear only when every meal has complete energy data and the daily total is positive.

The console keeps a separate daily draft per case. Use **44** to store a plan in the v3 client database before closing NutriCore. See the [daily planning guide](docs/daily.md).

## Meal analysis in v0.3.2

**Menu 33** lets you combine individual foods, saved recipes, and servings from cooking simulations in one meal. Changing a quantity updates both the meal totals and the values per 100 g.

The example below combines 50 g of hard-boiled egg, 150 g of apple with skin, and 275 g of lentil soup. The automated tests reproduce these results using the sample soup recipe from Menu 28.

| Nutrient | Meal total (475 g) | Per 100 g | Items with complete data |
|---|---:|---:|---:|
| Energy | 314.43 kcal | 66.20 kcal | 3/3 |
| Protein | 15.20 g | 3.20 g | 3/3 |
| Water | ≥165.65 g | ≥34.87 g | 2/3 |
| Available carbohydrate | — | — | 0/3 |

The soup's final water content is unknown, so **≥** marks the known contribution from the egg and apple. **—** means no contribution could be calculated. Missing values never count as zero.

</details>

## Installation

With Git and Python 3.13 installed, open PowerShell and run the following commands.

```powershell
git clone https://github.com/dogcan/NutriCore.git
cd NutriCore
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Run

From the project directory, run the following command to start NutriCore again.

```powershell
.\.venv\Scripts\python.exe main.py
```

## Windows desktop in v0.4.0

The initial Turkish interface supports light and dark themes, fictional case snapshots, live BMI and the adult reference weight interval. The full console application remains available.

With the project's Python environment ready, install Node 22.12+ and a Windows Rust toolchain with a linker and WebView2. Run these commands from the repository root.

```powershell
Set-Location desktop
npm ci
npm run build
Set-Location src-tauri
cargo build --locked --features custom-protocol
.\target\debug\nutricore.exe
```

This is a local build tied to the checkout and its Python environment. Keep WebView2Loader.dll beside the executable when using GNU. See the [desktop guide in Turkish](docs/desktop.md).

## Build your first meal

1. Select **23 → 1** to import the bundled USDA SR Legacy archive into your local catalog.
2. Optionally, select **26 → 1** to import additional nutrients and **27 → 1** to load household measures.
3. Select **33 → 1** to add a food. Enter `173424` for a hard-boiled egg, choose `0` to enter grams directly, and enter `50`.
4. Repeat with `171688` for 150 g of apple with skin. Select **33 → 6** to see all nutrients and each item's contribution.

You can build a meal without opening a case. Each console case has its own meal draft. Use option 11 with an empty label to return to the independent draft. Closing the application clears the session and meal draft. Explicitly saved cases remain available. The catalog, custom measures, and saved recipes remain in SQLite.

## Menu guide

| Menu | Features |
|---|---|
| 1–11 | Case management, clinical and dietary history, BMI, circumference measurements, weight history, body composition, and references |
| 12–21 | Energy equations, physical activity, target scenarios, clinical stress checks, macronutrients, protein, fluids, minerals, and case reports |
| 22–27 | Food catalog, Turkish search, food comparisons, amino acid summaries, and portion sizes |
| 28–32 | Recipes, home and food service production cards, USDA ingredient matching, [cooking estimates](docs/cooking.md), and [water and oil balance](docs/balance.md) |
| 33 | Single-meal analysis, quantity adjustments, and nutrient data coverage |
| 34 | Daily meal planning, nutrient totals, and energy distribution |
| 35 | Daily plan comparison against individual targets or manual ranges |
| 36 | Food alternatives and exchanges |
| 37 | Save, open, back up, recover and delete fictional cases |
| 38 | Adult CKD scenarios and daily plan comparisons |
| 39 | Adult diabetes meal planning and carbohydrate counting (1 or 2 for basic, 1+ or 2+ for advanced, 1i or 2i for the insulin exercise) |
| 40 | Clinical meal plan comparisons |
| 41 | Laboratory measurements, report intervals and earlier sample comparisons |
| 42 | Training loads, meal timing, carbohydrate, protein and BCAAs |
| 43 | Portion optimization with a preview and explicit confirmation |
| 44 | Daily plan archive and saved drafts |
| 45 | Laboratory measurement history |
| 46 | [Fictional client follow-up](docs/followup.md) |

NutriCore covers selected components of GLIM and EWGSOP2. It compares unintentional weight loss against GLIM criteria and grip strength and appendicular skeletal muscle mass index against EWGSOP2 thresholds. These comparisons do not constitute a full assessment.

## Data and development

- **Food catalog.** A full import of USDA FoodData Central SR Legacy (April 2018) provides 7,793 foods, 81 nutrient definitions, and 14,431 portion records. Nutrient availability varies by food. Turkish search suggestions cover 171 foods.
- **Local storage.** On Windows, NutriCore stores the catalog at `%LOCALAPPDATA%\NutriCore\foods.sqlite3`. Menu 33 opens it in read-only mode. Keep your existing database when upgrading to this version.
- **Implementation.** NutriCore uses Pydantic for data validation, Decimal for calculations, SQLite for storage, and pytest for testing. The [architecture guide](ARCHITECTURE.md) explains the packages and schema migration process.

## Testing

The test suite includes checks for scenario eligibility, missing nutrients and comparison boundaries. The [isolated PowerShell test command](AGENTS.md#güvenli-test) uses temporary databases. Software testing and clinical validation are separate processes.

## Development Roadmap

[Current development priorities](ROADMAP.md) · [Automated menu planning](docs/automatic-menu.md)

<details>
<summary>Milestones and planned work</summary>

Checked items represent implemented software features. Clinical validation is tracked separately.

### Completed milestones

- [x] Patient validation
- [x] BMI calculation and classification
- [x] Reference weight assessment
- [x] Adjusted weight simulation
- [x] Scientific source registry
- [x] Clinical rule registry
- [x] Advanced anthropometric assessment
- [x] Weight loss assessment
- [x] Body composition analysis
- [x] Energy requirement calculations
- [x] Macronutrient distribution and protein range checks
- [x] Fluid and mineral reference calculations
- [x] Food composition database
- [x] Food comparison, portion sizes, and amino acid summaries
- [x] Recipe management and ingredient matching
- [x] v0.3.0 — Integrated recipe analysis and nutrient data coverage
- [x] v0.3.1 — Cooking mass balance and macronutrient estimates
- [x] v0.3.1.1 — Calculation safeguards and offline catalog migration
- [x] v0.3.2 — Single-meal analysis
- [x] v0.3.3 — Daily meal planning
- [x] v0.3.4 — Compare nutrient intake with individual targets
- [x] v0.3.5 — Food alternatives and exchanges
- [x] v0.3.6 — Persistent client records
- [x] v0.3.7 — Shared calculation services
- [x] v0.4.0 — Desktop application with an initial graphical interface
- [x] v0.5.0 — Visual diet and menu editor
- [x] v0.6.0 — Disease-specific nutrition modules
- [x] v0.7.0 — Biochemical assessment and laboratory result interpretation
- [x] v0.8.0 — Advanced sports nutrition
- [x] v0.9.0 — Intelligent menu optimization

### Planned releases

- [ ] **v1.0.0 — Comprehensive stable release**

### Additional goals from the original roadmap

These goals remain open. Their full scope has no separate release date.

- [ ] Macronutrient optimization (portion search is available in v0.9.0)
- [ ] Micronutrient assessment
- [ ] Personalized meal planning
- [ ] Clinical conflict detection
- [ ] Scientific literature monitoring
- [ ] Local AI integration

</details>

## Scientific Principles

- Traceable scientific references
- Transparent calculations
- Individualized nutritional assessment
- Validated input data
- Reproducible calculation methods
- Explicit clinical limitations

## Disclaimer

NutriCore is an experimental educational software project.
It has not undergone independent clinical validation and
must not be used for medical diagnosis or treatment decisions.

## Developer

**Mehmet Doğcan Gündeş**

Nutrition and Dietetics Student

Istanbul Gelisim University

GitHub: [@dogcan](https://github.com/dogcan)

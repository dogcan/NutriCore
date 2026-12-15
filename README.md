# NutriCore

![Version](https://img.shields.io/badge/version-v0.3.2-087F5B)
![Python](https://img.shields.io/badge/Python-3.13-3776AB)
![Interface](https://img.shields.io/badge/interface-Turkish%20CLI-475569)

NutriCore is a Python application for nutrition and dietetics education. It runs locally and lets you assess fictional cases, analyze recipes, and calculate the nutrient content of a meal using USDA data.

[Meal guide](docs/meal.md) · [Scientific standards](SCIENTIFIC_STANDARDS.md) · [Architecture](ARCHITECTURE.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md)

The command-line interface and linked project guides are in Turkish.

> **Educational use only**
>
> NutriCore has not undergone independent clinical validation. Use fictional data only. Do not use the results to make diagnostic or treatment decisions.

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

## Install on Windows

With Git and Python 3.13 installed, open PowerShell and run the following commands.

```powershell
git clone https://github.com/dogcan/NutriCore.git
cd NutriCore
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

To start NutriCore again, run only the last command from the project directory.

## Build your first meal

1. Select **23 → 1** to import the bundled USDA SR Legacy archive into your local catalog.
2. Optionally, select **26 → 1** to import additional nutrients and **27 → 1** to load household measures.
3. Select **33 → 1** to add a food. Enter `173424` for a hard-boiled egg, choose `0` to enter grams directly, and enter `50`.
4. Repeat with `171688` for 150 g of apple with skin. Select **33 → 6** to see all nutrients and each item's contribution.

You can build a meal without opening a case. **The meal draft stays active when you switch cases.** Clear it with **33 → 7** before starting a meal for another case. Closing the application clears all session cases and the meal draft. The catalog, custom measures, and saved recipes remain in SQLite.

## Menu guide

| Menu | Features |
|---|---|
| 1–11 | Case management, clinical and dietary history, BMI, circumference measurements, weight history, body composition, and references |
| 12–21 | Energy equations, physical activity, target scenarios, clinical stress checks, macronutrients, protein, fluids, minerals, and case reports |
| 22–27 | Food catalog, Turkish search, food comparisons, amino acid summaries, and portion sizes |
| 28–32 | Recipes, home and food service production cards, USDA ingredient matching, [cooking estimates](docs/cooking.md), and [water and oil balance](docs/balance.md) |
| 33 | Single-meal analysis, quantity adjustments, and nutrient data coverage |

NutriCore covers selected components of GLIM and EWGSOP2. It compares unintentional weight loss against GLIM criteria and grip strength and appendicular skeletal muscle mass index against EWGSOP2 thresholds. These comparisons do not constitute a full assessment.

## Data and development

- **Food catalog.** A full import of USDA FoodData Central SR Legacy (April 2018) provides 7,793 foods, 81 nutrient definitions, and 14,431 portion records. Nutrient availability varies by food. Turkish search suggestions cover 171 foods.
- **Local storage.** On Windows, NutriCore stores the catalog at `%LOCALAPPDATA%\NutriCore\foods.sqlite3`. Menu 33 opens it in read-only mode. Keep your existing database when upgrading to this version.
- **Implementation.** NutriCore uses Pydantic for data validation, Decimal for calculations, SQLite for storage, and pytest for testing. The [architecture guide](ARCHITECTURE.md) explains the packages and schema migration process.
- **Testing.** All 868 automated tests passed for v0.3.2. The [isolated PowerShell test command](AGENTS.md#güvenli-test) uses temporary databases. Software testing and clinical validation are separate processes.

## Roadmap

**v0.3.3** will focus on combining meals into a daily plan and reporting daily nutrient totals with data coverage. Planned milestones include comparisons against individual targets in v0.3.4, persistent client records in v0.3.6, and the first graphical interface in v0.4.0.

## Developer

[Mehmet Doğcan Gündeş](https://github.com/dogcan) · Nutrition and Dietetics, Istanbul Gelisim University

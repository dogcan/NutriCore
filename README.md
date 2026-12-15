# NutriCore

### Clinical Nutrition Decision Support & Diet Planning Engine

![Version](https://img.shields.io/badge/version-0.3.2-red)
![Python](https://img.shields.io/badge/Python-3.13-yellow)
![Status](https://img.shields.io/badge/status-in_development-orange)

NutriCore is a modular clinical nutrition software project
designed to support evidence-based nutritional assessment,
anthropometric calculations and personalized diet planning.

[Architecture](ARCHITECTURE.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Scientific standards](SCIENTIFIC_STANDARDS.md)

## Current Features

- [Single-meal analysis](docs/meal.md) with foods, saved recipes and cooked servings

- Session-based case histories, body composition and central reports
- Energy, activity, macronutrient, water and mineral calculations
- SQLite catalog with optional USDA SR Legacy imports, Turkish search and portions
- Recipes, production cards, ingredient matching and conditional cooking estimates
- Nutrient coverage reporting for single-serving recipes
- Patient data validation
- Body Mass Index (BMI) calculation
- Adult BMI classification
- Reference body weight assessment
- Adjusted body weight simulation
- Scientific source registry
- Clinical rule management
- Interactive reference viewer
- Automated testing

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core calculation engine |
| Pydantic | Data validation |
| Pytest | Automated testing |
| Decimal | Numerical precision |
| Git | Version control |

## Project Structure

- app/models — Data models
- app/engine — Calculation engine
- app/clinical — Clinical rules
- app/services — Application services
- app/database — Database components
- app/utils — Shared utilities
- tests — Automated tests

## Installation

```bash
git clone https://github.com/dogcan/NutriCore.git
cd NutriCore
python -m venv .venv
```

Activate the environment in Windows CMD.

```cmd
.venv\Scripts\activate.bat
```

Install dependencies.

```bash
python -m pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Testing

Use the [isolated PowerShell test command](AGENTS.md#güvenli-test) with temporary SQLite databases.

## Development Roadmap

See [ROADMAP.md](ROADMAP.md) for the current release plan.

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
- [ ] Macronutrient optimization
- [ ] Micronutrient assessment
- [ ] Laboratory result interpretation
- [ ] Disease-specific nutrition modules
- [x] Food composition database
- [ ] Personalized meal planning
- [ ] Clinical conflict detection
- [ ] Scientific literature monitoring
- [ ] Desktop application
- [ ] Local AI integration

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
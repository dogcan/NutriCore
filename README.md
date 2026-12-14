# NutriCore

### Clinical Nutrition Decision Support & Diet Planning Engine

![Version](https://img.shields.io/badge/version-0.0.5-blue)
![Python](https://img.shields.io/badge/Python-3.13-yellow)
![Status](https://img.shields.io/badge/status-in_development-orange)

NutriCore is a modular clinical nutrition software project
designed to support evidence-based nutritional assessment,
anthropometric calculations and personalized diet planning.

## Current Features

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

```bash
python -m pytest -v
```

## Development Roadmap

- [x] Patient validation
- [x] BMI calculation and classification
- [x] Reference weight assessment
- [x] Adjusted weight simulation
- [x] Scientific source registry
- [x] Clinical rule registry
- [ ] Advanced anthropometric assessment
- [ ] Weight loss assessment
- [ ] Body composition analysis
- [ ] Energy requirement calculations
- [ ] Macronutrient optimization
- [ ] Micronutrient assessment
- [ ] Laboratory result interpretation
- [ ] Disease-specific nutrition modules
- [ ] Food composition database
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
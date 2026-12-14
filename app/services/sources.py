from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(pattern=r"^[a-z][a-z0-9_]+$")
    title: str = Field(min_length=1)
    author: str = Field(min_length=1)
    year: int = Field(ge=1900)
    kind: Literal["web", "guideline", "study", "consensus"]
    url: HttpUrl
    doi: str | None = None
    pmid: int | None = Field(default=None, gt=0)
    checked: date


def build_registry(rows):
    registry = {}
    for row in rows:
        source = Source.model_validate(row)
        if source.id in registry:
            raise ValueError(f"Tekrarlanan kaynak: {source.id}")
        registry[source.id] = source
    return registry


SOURCES = build_registry([
    dict(
        id="cdc_bmi",
        title="Adult BMI Categories",
        author="CDC",
        year=2024,
        kind="web",
        url="https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html",
        checked="2026-12-14",
    ),
    dict(
        id="espen_icu_2023",
        title="ESPEN practical and partially revised guideline: Clinical nutrition in the intensive care unit",
        author="Singer P et al.",
        year=2023,
        kind="guideline",
        url="https://pubmed.ncbi.nlm.nih.gov/37517372/",
        doi="10.1016/j.clnu.2023.07.011",
        pmid=37517372,
        checked="2026-12-14",
    ),
    dict(
        id="nice_ng246", title="Overweight and obesity management (NG246)",
        author="NICE", year=2025, kind="guideline",
        url="https://www.nice.org.uk/guidance/ng246/chapter/identifying-and-assessing-overweight-obesity-and-central-adiposity",
        checked="2026-12-14",
    ),
    dict(
        id="temd_2024", title="Obezite Tanı ve Tedavi Kılavuzu",
        author="TEMD", year=2024, kind="guideline",
        url="https://file.temd.org.tr/Uploads/publications/guides/documents/obezitetanitedavikilavizu-2024.pdf#page=22",
        checked="2026-12-14",
    ),
    dict(
        id="who_whr", title="Waist circumference and waist-hip ratio: report of a WHO expert consultation",
        author="WHO", year=2011, kind="web",
        url="https://www.who.int/publications/i/item/9789241501491",
        checked="2026-12-14",
    ),
    dict(
        id="glim_2025", title="GLIM consensus approach to diagnosis of malnutrition: A 5-year update",
        doi="10.1002/jpen.2756", pmid=40223699,
        author="Jensen GL et al.", year=2025, kind="consensus",
        url="https://pmc.ncbi.nlm.nih.gov/articles/PMC12053077/",
        checked="2026-12-14",
    ),
    dict(id="fm1990", title="Height-normalized indices of the body's fat-free mass and fat mass: potentially useful indicators of nutritional status",
         author="VanItallie TB et al.", year=1990, kind="study", pmid=2239792,
         url="https://pubmed.ncbi.nlm.nih.gov/2239792/", checked="2026-12-14"),
    dict(id="ewgsop2", title="Sarcopenia: revised European consensus on definition and diagnosis",
         author="Cruz-Jentoft AJ et al.", year=2019, kind="consensus", pmid=30312372,
         url="https://pmc.ncbi.nlm.nih.gov/articles/PMC6322506/", checked="2026-12-14"),
    dict(id="ewgsop_fix", title="EWGSOP2 correction: ASM/height squared",
         author="EWGSOP2", year=2019, kind="web",
         url="https://pmc.ncbi.nlm.nih.gov/articles/PMC6593317/", checked="2026-12-14"),
    dict(id="tr_grip16", title="Cut-off points to identify sarcopenia according to European Working Group on Sarcopenia (EWGSOP) definition",
         author="Bahat G et al.", year=2016, kind="study", pmid=26922142,
         url="https://pubmed.ncbi.nlm.nih.gov/26922142/", checked="2026-12-14"),
    dict(id="tr_grip26", title="Establishing reference values for handgrip strength in Turkish adults: a population-based approach to sarcopenia diagnosis",
         author="Dikmeer A et al.", year=2026, kind="study", pmid=42461474,
         url="https://pubmed.ncbi.nlm.nih.gov/42461474/", checked="2026-12-14"),
    dict(id="so2022", title="Definition and Diagnostic Criteria for Sarcopenic Obesity: ESPEN and EASO Consensus Statement",
         author="Donini LM et al.", year=2022, kind="consensus", doi="10.1159/000521241",
         url="https://pmc.ncbi.nlm.nih.gov/articles/PMC9210010/", checked="2026-12-14"),
    dict(id="msj90",title="A new predictive equation for resting energy expenditure in healthy individuals",
         author="Mifflin MD et al.",year=1990,kind="study",pmid=2305711,
         url="https://pubmed.ncbi.nlm.nih.gov/2305711/",checked="2026-12-14"),
    dict(id="hb_table",title="Basal metabolic rate by FAO/WHO/UNU as a prognostic factor for survival in patients with gastric cancer: A cohort study (denklem tablosu)",
         author="PMC11596422",year=2024,kind="study",url="https://pmc.ncbi.nlm.nih.gov/articles/PMC11596422/",checked="2026-12-14"),
    dict(id="hb84",title="The Harris Benedict equation reevaluated: resting energy requirements and the body cell mass",
         author="Roza AM, Shizgal HM",year=1984,kind="study",pmid=6741850,
         url="https://pubmed.ncbi.nlm.nih.gov/6741850/",checked="2026-12-14"),
    dict(id="who85",title="FAO/WHO/UNU 1985 equations reproduced in Human Energy Requirements: A Manual for Planners and Nutritionists, Table 1.7",
         author="FAO/WHO/UNU",year=1985,kind="web",
         url="https://www.fao.org/fileadmin/templates/ess/documents/food_security_statistics/Human_Energy_Requirements_-_A_Manual_for_Planners_and_Nutritionists.pdf#page=36",checked="2026-12-14"),
    dict(id="fao04",title="Human energy requirements",author="FAO/WHO/UNU",year=2004,kind="consensus",
         url="https://www.fao.org/4/y5686e/y5686e00.pdf",checked="2026-12-14"),
    dict(id="henry05",title="Basal metabolic rate studies in humans: measurement and development of new equations",
         author="Henry CJK",year=2005,kind="study",
         url="https://www.cambridge.org/core/services/aop-cambridge-core/content/view/61A9EA486ABFA478FEF2FCE1E70D5BEE/S1368980005001394a.pdf#page=14",checked="2026-12-14"),
    dict(id="cunn80",title="A reanalysis of the factors influencing basal metabolic rate in normal adults",
         author="Cunningham JJ",year=1980,kind="study",pmid=7435418,url="https://pubmed.ncbi.nlm.nih.gov/7435418/",checked="2026-12-14"),
    dict(id="cunn91",title="Body composition as a determinant of energy expenditure: a synthetic review and a proposed general prediction equation",
         author="Cunningham JJ",year=1991,kind="study",pmid=1957828,url="https://pubmed.ncbi.nlm.nih.gov/1957828/",checked="2026-12-14"),
    dict(id="athletes23",title="Accuracy of Resting Metabolic Rate Prediction Equations in Athletes: A Systematic Review with Meta-analysis",
         author="O’Neill JER et al.",year=2023,kind="study",pmid=37632665,url="https://pubmed.ncbi.nlm.nih.gov/37632665/",checked="2026-12-14"),
    dict(id="pmi24",title="ESPEN practical guideline: Nutritional support for polymorbid medical inpatients",
         author="Wunderle C et al.",year=2024,kind="guideline",
         url="https://academy.espen.org/files/ESPEN-Guidelines/ESPEN-practical-guideline-Nutritional-support-for-polymorbid-medical-inpatients.pdf#page=7",checked="2026-12-14"),
    dict(id="geri22",title="ESPEN practical guideline: Clinical nutrition and hydration in geriatrics",
         author="Volkert D et al.",year=2022,kind="guideline",
         url="https://www.espen.org/files/ESPEN-Guidelines/ESPEN_practical_guideline_Clinical_nutrition_and_hydration_in_geriatrics.pdf",checked="2026-12-14"),
    dict(id="obesity16",title="Estimation of energy expenditure using prediction equations in overweight and obese adults: a systematic review",
         author="Madden AM et al.",year=2016,kind="study",pmid=26923904,
         url="https://pubmed.ncbi.nlm.nih.gov/26923904/",checked="2026-12-14"),
])

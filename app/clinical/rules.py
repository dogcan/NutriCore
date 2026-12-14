from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.sources import SOURCES


class ClinicalRule(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    source_id: str = Field(min_length=1)

    section: str = Field(min_length=1)
    population: str = Field(min_length=1)
    description: str = Field(min_length=1)
    limitations: str = Field(min_length=1)

    evidence_grade: str | None = None

    status: Literal[
        "draft",
        "reviewed",
        "deprecated"
    ] = "draft"


def build_rules(rows):

    registry = {}

    for row in rows:

        rule = ClinicalRule.model_validate(row)

        if rule.source_id not in SOURCES:
            raise ValueError(
                f"Kaynak bulunamadı: {rule.source_id}"
            )

        if rule.id in registry:
            raise ValueError(
                f"Tekrarlanan kural: {rule.id}"
            )

        registry[rule.id] = rule

    return registry


RULES = build_rules([

    dict(
        id="adult_bmi_classification",
        name="Yetişkin BKİ sınıflandırması",
        source_id="cdc_bmi",
        section="BMI categories for adults",
        population="20 yaş ve üzeri yetişkinler",
        description=(
            "BKİ değerine göre ağırlık "
            "sınıflandırması yapılır."
        ),
        limitations=(
            "Vücut kompozisyonunu doğrudan ölçmez. "
            "Tek başına klinik tanı koydurmaz."
        ),
        status="reviewed"
    ),

    dict(
        id="adult_reference_weight",
        name="Yetişkin referans ağırlık aralığı",
        source_id="cdc_bmi",
        section="BMI categories for adults",
        population="20 yaş ve üzeri yetişkinler",
        description=(
            "18.5 dahil ve 25 hariç BKİ aralığının "
            "boya göre ağırlık karşılığı hesaplanır."
        ),
        limitations=(
            "Kişisel tedavi hedefi olarak "
            "otomatik kullanılmamalıdır."
        ),
        status="reviewed"
    ),

    dict(
        id="icu_adjusted_weight",
        name="Yoğun bakımda düzeltilmiş ağırlık",
        source_id="espen_icu_2023",
        section="Recommendation 51 - Commentary",
        population="Obez yetişkin yoğun bakım hastaları",
        description=(
            "Enerji gereksinimi tahmininde fazla "
            "ağırlığın yüzde 20-25'inin ideal "
            "ağırlığa eklenmesi yaklaşımı."
        ),
        limitations=(
            "İndirekt kalorimetri önceliklidir. "
            "Genel poliklinik hastalarına otomatik "
            "uygulanmamalıdır. Referans ağırlık "
            "yöntemi ayrıca değerlendirilmelidir."
        ),
        status="draft"
    )

])


def get_rule(rule_id: str) -> ClinicalRule:

    if rule_id not in RULES:
        raise KeyError(
            f"Kural bulunamadı: {rule_id}"
        )

    return RULES[rule_id]


def get_rule_source(rule_id: str):

    rule = get_rule(rule_id)

    return SOURCES[rule.source_id]


def print_rule(rule_id: str):

    rule = get_rule(rule_id)
    source = get_rule_source(rule_id)

    print("=" * 60)
    print(f"Kural: {rule.name}")
    print(f"Kaynak: {source.title}")
    print(f"Yazar: {source.author}")
    print(f"Yayın yılı: {source.year}")
    print(f"Bölüm: {rule.section}")
    print(f"Hasta grubu: {rule.population}")
    print(f"Açıklama: {rule.description}")
    print(f"Sınırlılıklar: {rule.limitations}")
    print(f"Durum: {rule.status}")
    print(f"Kanıt düzeyi: {rule.evidence_grade or 'Kaydedilmedi'}")
    print(f"Son kontrol: {source.checked}")

    if source.doi:
        print(f"DOI: {source.doi}")

    if source.pmid:
        print(f"PMID: {source.pmid}")

    print(f"Bağlantı: {source.url}")
    print("=" * 60)
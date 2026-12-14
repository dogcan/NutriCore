from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from app.services.sources import SOURCES


class ClinicalRule(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    section: str = Field(min_length=1)
    population: str = Field(min_length=1)
    description: str = Field(min_length=1)
    limitations: str = Field(min_length=1)
    evidence_grade: str | None = None
    status: Literal["draft", "reviewed", "deprecated"] = "draft"


def build_rules(rows):
    registry = {}
    for row in rows:
        rule = ClinicalRule.model_validate(row)
        if rule.source_id not in SOURCES:
            raise ValueError(f"Kaynak bulunamadı: {rule.source_id}")
        if rule.id in registry:
            raise ValueError(f"Tekrarlanan kural: {rule.id}")
        registry[rule.id] = rule
    return registry


RULES = build_rules([
    dict(
        id="adult_bmi_classification", name="Yetişkin BKİ sınıflandırması",
        source_id="cdc_bmi", section="BMI categories for adults",
        population="20 yaş ve üzeri", description="BKİ ile ağırlık sınıflandırması.",
        limitations="Vücut kompozisyonunu doğrudan ölçmez. Tek başına tanı koydurmaz.",
        status="reviewed",
    ),
    dict(
        id="adult_reference_weight", name="Referans ağırlık aralığı",
        source_id="cdc_bmi", section="BMI categories for adults",
        population="20 yaş ve üzeri", description="18,5 ≤ BKİ < 25 aralığının boya göre kg karşılığı.",
        limitations="Otomatik tedavi hedefi değildir.", status="reviewed",
    ),
    dict(
        id="icu_adjusted_weight", name="Yoğun bakımda düzeltilmiş ağırlık",
        source_id="espen_icu_2023", section="Recommendation 51 – Commentary",
        population="Obez yetişkin yoğun bakım hastaları",
        description="Enerji tahmininde ideal ağırlığa fazla ağırlığın %20–25’inin eklenmesi yaklaşımı.",
        limitations="İndirekt kalorimetri önceliklidir. Referans ağırlık yöntemi ayrıca değerlendirilir. Genel poliklinik kuralı değildir.",
        status="draft",
    ),
    dict(
        id="waist_tr", name="Bel çevresi", source_id="temd_2024",
        section="Tablo 2 ve bölüm önerileri", population="Türkiye’de yetişkinler",
        description="Erkek ≥100 cm, kadın ≥90 cm.", evidence_grade="B",
        limitations="Ölçüm tekniği ve klinik uygunluk doğrulanmalı.", status="reviewed",
    ),
    dict(
        id="whr", name="Bel/kalça", source_id="who_whr",
        section="Ek A, Tablo A1", population="Yetişkinler",
        description="Erkek ≥0,90, kadın ≥0,85 ile karşılaştırma.",
        limitations="Tarihsel eşiklerdir. Tüm toplumlar için evrensel tanı ölçütü değildir.",
        status="reviewed",
    ),
    dict(
        id="whtr", name="Bel/boy", source_id="nice_ng246",
        section="1.9.14", population="BKİ <35 olan yetişkinler",
        description="0,40–<0,50 sağlıklı, 0,50–<0,60 artmış, ≥0,60 yüksek santral yağlanma.",
        limitations="NutriCore 20 yaş altını ve 0,40 altındaki oranları bu tabloda sınıflandırmaz.",
        status="reviewed",
    ),
    dict(
        id="glim_loss", name="GLIM • İstemsiz ağırlık kaybı",
        source_id="glim_2025", section="Weight loss • 2025 konsensüs güncellemesi",
        population="Yetişkinler. NutriCore eğitim profili 20+.",
        description="Son 6 ayda >%5 veya 6 aydan uzun sürede >%10 istemsiz kayıp.",
        limitations="Yalnızca fenotipik bir bulgu. Tarama, etiyolojik değerlendirme ve klinik doğrulama gerekir.",
        status="draft",
    ),
    dict(id="fm_index", name="FMI ve FFMI", source_id="fm1990", section="İndeks tanımları",
         population="Yetişkin eğitim vakaları", description="FM ve FFM ayrı ayrı boyun metre cinsinden karesine bölünür.",
         limitations="FFM kas kütlesine eşit değildir.", status="reviewed"),
    dict(id="muscle_strength", name="Kavrama gücü", source_id="ewgsop2", section="Tablo 3",
         population="Yaşlı yetişkinler", description="Erkek <27 kg, kadın <16 kg.",
         limitations="Standart dinamometre ölçümü gerekir. GLIM kas kütlesi yerine kullanılmaz. Türkiye çalışmaları ana menü 4 altında."),
    dict(id="asm_index", name="ASMI", source_id="ewgsop_fix", section="EWGSOP2 Tablo 3 düzeltmesi",
         population="Yaşlı yetişkinler", description="ASM/boy². Erkek <7,0 ve kadın <5,5 kg/m².",
         limitations="NutriCore yalnızca seçilmiş 65+ DXA örneklerini karşılaştırır. Sarkopenik obezite tanısı vermez."),
    dict(id="msj_rest",name="Mifflin–St Jeor",source_id="msj90",section="Özet",
         population="Eğitim modülü 20–78 yaş",description="Sadeleştirilmiş REE denklemi, kg ve cm.",
         limitations="Özgün çalışma 19–78 yaş sağlıklı erişkinleri içerir. Kişisel ölçüm değildir."),
    dict(id="pal_schofield",name="Schofield ve PAL",source_id="fao04",section="Bölüm 5",
         population="Genel yetişkin eğitim profili",description="TEE = BMR × PAL.",
         limitations="REE ile otomatik çarpılmaz. Ateş, stres ve egzersiz katsayısı eklenmez."),
])


def get_rule(rule_id):
    if rule_id not in RULES:
        raise KeyError(f"Kural bulunamadı: {rule_id}")
    return RULES[rule_id]


def get_rule_source(rule_id):
    return SOURCES[get_rule(rule_id).source_id]


def print_rule(rule_id):
    rule = get_rule(rule_id)
    source = get_rule_source(rule_id)
    print(f"\n{rule.name} | {source.author} ({source.year})")
    print(source.title, rule.section, sep="\n")
    print("Grup:", rule.population)
    print(rule.description)
    print("Sınırlılıklar:", rule.limitations)
    print("Kanıt düzeyi:", rule.evidence_grade or "Kaydedilmedi")
    print("Kayıt durumu:", rule.status, "| Kaynak kontrolü:", source.checked)
    if source.doi:
        print("DOI:", source.doi)
    if source.pmid:
        print("PMID:", source.pmid)
    print(source.url)

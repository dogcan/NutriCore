from app.clinical.rules import get_rule, get_rule_source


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

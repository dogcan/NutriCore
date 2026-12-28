from app.clinical.laboratory import FIELDS, MATCH, SAME, evaluate


def inputs(ask):
    print("Raporda bulunmayan sınırı boş bırak. Yalnız sayısal sonuç gir.")
    data = {key: ask(label) for key, label in FIELDS.items()}
    if data["low"]:
        data["left"] = ask("Alt işaret > veya >=").replace(">=", "≥")
    if data["high"]:
        data["right"] = ask("Üst işaret < veya <=").replace("<=", "≤")
    data["matched"] = ask(MATCH + " e/h", "h").lower() == "e"
    return data


def menu(ask):
    print("41 Biyokimyasal değerlendirme • Kurgusal rapor • Aktif vakadan bağımsız")
    data = inputs(ask)
    if ask("Önceki ölçüm de girilsin mi? e/h", "h").lower() == "e":
        data.update(previous=ask("Önceki sonuç"), prior_date=ask("Önceki tarih (YYYY-AA-GG)"),
                    same=ask(SAME + " e/h", "h").lower() == "e")
    out = evaluate(data)
    print(out["date"], out["test"], out["lab"], out["sample"])
    print(out["value"], out["unit"], "•", out["reference"], "•", out["state"])
    print("Fark (önceki tarih ve sonuç)", out["change"])
    print(out["note"], out["source"])

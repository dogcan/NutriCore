"""Kurgusal örnek. Tanımlayıcı hasta bilgisi kullanmayın."""
from datetime import date
from app.engine.weight_history import History, Interval, Weight, report
from app.services.rule_view import print_rule


def demo(patient):
    history = History(
        age=patient.age,
        current=Weight(day=date(2026, 12, 14), kg=patient.weight_kg, fluid="clear"),
        previous=(
            Interval(previous=Weight(day="2026-12-07", kg=96, fluid="edema")),
            Interval(previous=Weight(day="2026-11-14", kg=98, fluid="clear")),
            Interval(previous=Weight(day="2026-09-14", kg=100, fluid="clear"), intent="unplanned"),
            Interval(previous=Weight(day="2026-06-14", kg=102, fluid="clear"), intent="unplanned"),
            Interval(previous=Weight(day="2025-12-14", kg=108, fluid="clear"), intent="unknown"),
        ),
    )
    print("\nKURGUSAL VAKA • AĞIRLIK GEÇMİŞİ")
    print(report(history))
    print_rule("glim_loss")

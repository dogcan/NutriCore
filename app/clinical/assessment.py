"""Session-independent assessment, without CLI or storage dependencies."""
from dataclasses import dataclass
from decimal import Decimal as D

from app.clinical.activity import estimate
from app.clinical.energy_choice import Context
from app.clinical.goals import calculate_goal, eligibility
from app.engine.macros import PROFILES, distribute
from app.engine.protein import compare_protein


@dataclass(frozen=True)
class Preferences:
    method: str = "1"
    activity: str = "1"
    pal: str | None = None
    goal: str = "2"
    amount: str | None = None
    profile: str = "1"
    shares: tuple = ("55","17","28")
    protein: tuple = ()
    weight_percent: str | None = None
    context: Context | None = None


def compute(case, pref, *, stress=None):
    if stress is not None:
        raise ValueError("Aktif klinik stres sırasında genel hesaplama kapalı.")
    ctx = pref.context
    if (not isinstance(ctx, Context) or ctx.setting != "general"
            or ctx.nutrition_risk != "no" or ctx.measured_ree is not None):
        raise ValueError("Genel yetişkin uygunluğu ve risk değerlendirmesi doğrulanmalı.")
    eligibility(case)
    if pref.method not in ("1","2","3") or pref.profile not in PROFILES:
        raise ValueError("Yöntem veya makro profili geçersiz.")
    if pref.activity not in (("3",) if pref.method=="3" else ("1","2")):
        raise ValueError("Aktivite ve denklem uyuşmuyor.")
    r = estimate(case,ctx,pref.activity,pref.pal,equation="hb84" if pref.method=="2" else "msj90")
    goal = calculate_goal(case,r.total,pref.goal,pref.amount,pref.weight_percent)
    kcal = goal.energy.quantize(D("0.01"))
    bounds = PROFILES[pref.profile][1]
    macros = distribute(kcal,bounds,pref.shares)
    check = None
    if pref.protein:
        if len(pref.protein)!=2:
            raise ValueError("Protein için iki sınır gir.")
        check = compare_protein(case.patient.weight_kg,kcal,bounds,*pref.protein)
    return r,goal,macros,check

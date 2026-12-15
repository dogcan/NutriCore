"""Local desktop request handler. Only explicit save requests persist a case."""
import json
import sqlite3
import sys

from pydantic import ValidationError

from app.database import clients
from app.engine.weight_reference import adult_weight_range
from app.models.case import Case
from app.services.calculations import body_summary


def dispatch(payload):
    if not isinstance(payload, dict):
        raise ValueError
    action = payload.get("action")
    if action == "laboratory":
        from app.clinical.laboratory import evaluate
        try:
            return evaluate(payload.get("scenario"))
        except ValueError as exc:
            return {"error": str(exc)}
    if action == "kidney_options":
        from app.clinical.kidney import PROFILES, CHECKS, WEIGHTS
        return {"profiles": PROFILES, "checks": CHECKS, "weights": WEIGHTS}
    if action == "diabetes_options":
        from app.services.diabetes_view import SCOPE, MATCHED, FIELDS
        from app.clinical.insulin_exercise import METHODS, TYPES, WARNING, CONFIRM
        return {"scope": SCOPE, "matched": MATCHED, "fields": FIELDS, "methods": METHODS,
                "kinds": TYPES, "warning": WARNING, "confirm": CONFIRM}
    if action == "sports_options":
        from app.services.sports_view import options
        return options()
    if action == "review_options":
        from app.services.profile_view import options
        return options()
    if action in ("search", "plan", "kidney", "diabetes", "review", "sports", "optimize"):
        from app.services.desktop_plan import plan_request
        return plan_request(payload)
    if action == "list":
        return [{"id": key, "name": case.name, "day": case.day.isoformat(),
                 "patient": case.patient.model_dump()}
                for key, case in clients.records() if case]
    if action not in ("summary", "save"):
        raise ValueError
    data = payload["form"]
    if not isinstance(data, dict):
        raise ValueError
    if action == "save" and data.get("id"):
        case = next((case for key, case in clients.records() if key == data["id"]), None)
        if case is None:
            return {"error": "Kayıt açılamadı. Listeyi yenile."}
        case = case.correct(**data["patient"]).revise(name=data["name"])
    else:
        case = Case(name=data["name"], patient=data["patient"])
    if action == "save":
        if payload.get("confirmed") is not True:
            raise ValueError
        return {"id": clients.save(case), "day": case.day.isoformat()}
    body = body_summary(case)
    limits = adult_weight_range(case.patient)
    return {"bmi": str(body.bmi), "category": body.category,
            "low": str(limits.minimum_kg.normalize()), "high": str(limits.upper_exclusive_kg.normalize()),
            "within": limits.contains(case.patient.weight_kg)}


def respond(payload):
    try:
        return dispatch(payload)
    except (ValidationError, TypeError, KeyError, ArithmeticError):
        return {"error": "Vaka etiketi, yaş (20–120), boy (0–300 cm) ve ağırlığı (0–1000 kg) kontrol et. Boy ve ağırlık pozitif olmalı."}
    except (ValueError, sqlite3.Error, OSError):
        return {"error": "Yerel kayıtlar açılamadı."}


def main():
    payload = json.load(sys.stdin)
    json.dump(respond(payload), sys.stdout, ensure_ascii=False)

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
    if action in ("plan_list", "plan_open", "plan_changes", "plan_save", "plan_restore", "lab_save", "lab_list"):
        from app.services.desktop_workspace import handle
        try:
            return handle(payload)
        except ValidationError:
            return {"error": "Plan, tarih veya ölçüm bilgilerini kontrol et."}
        except ValueError as exc:
            return {"error": str(exc)}
        except (IndexError, TypeError, KeyError, AttributeError, ArithmeticError):
            return {"error": "Çalışma kaydı veya girdi geçersiz."}
    if action == "progress_report":
        from app.services.progress_report import ReportError, build
        try:
            return build(payload["client"], payload["case"])
        except ReportError as exc:
            return {"error": str(exc)}
    if action in ("followup_list", "followup_save"):
        from app.services.followup import handle
        try:
            return handle(payload)
        except ValidationError:
            return {"error": "Tarih, yaş, boy, ağırlık, çevre ve kompozisyon bilgilerini kontrol et."}
        except ValueError as exc:
            return {"error": str(exc)}
        except (TypeError, KeyError, ArithmeticError):
            return {"error": "Görüşme bilgileri eksik veya geçersiz."}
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
        workspace = clients.supports_workspace()
        return [{"id": key, "workspace": workspace, "revision": token, "name": case.name, "day": case.day.isoformat(),
                 "patient": case.patient.model_dump()}
                for key, token, case in clients.entries() if case]
    if action not in ("summary", "save", "update"):
        raise ValueError
    data = payload["form"]
    if not isinstance(data, dict):
        raise ValueError
    if action == "update" and not (data.get("id") and data.get("revision")):
        raise ValueError
    if action in ("save", "update") and data.get("id"):
        # Copy from the exact opened revision so hidden fields cannot drift.
        case = clients.load_version(data["id"], data.get("revision"))
        if case is None:
            return {"error": "Kayıt değişti veya açılamadı. Listeyi yenile."}
        case = case.correct(**data["patient"]).revise(name=data["name"])
    else:
        fields = {}
        if not data.get("id") and data.get("day"):
            from app.clinical.laboratory import stamp
            try:
                fields["day"] = stamp(data["day"])
            except ValueError as exc:
                return {"error": str(exc)}
        case = Case(name=data["name"], patient=data["patient"], **fields)
    if action in ("save", "update"):
        if payload.get("confirmed") is not True:
            raise ValueError
        if action == "update":
            key = data["id"]
            token = clients.revise(key, data["revision"], case)
        else:
            key, token = clients.save_versioned(case)
        return {"id": key, "revision": token, "day": case.day.isoformat(), "workspace": clients.supports_workspace()}
    body = body_summary(case)
    limits = adult_weight_range(case.patient)
    return {"bmi": str(body.bmi), "category": body.category,
            "low": str(limits.minimum_kg.normalize()), "high": str(limits.upper_exclusive_kg.normalize()),
            "within": limits.contains(case.patient.weight_kg)}


def respond(payload):
    try:
        return dispatch(payload)
    except (ValidationError, TypeError, KeyError, ArithmeticError):
        return {"error": "Görüşme tarihi, vaka etiketi, yaş (20–120), boy (0–300 cm) ve ağırlığı (0–1000 kg) kontrol et. Boy ve ağırlık pozitif olmalı."}
    except clients.RevisionConflict as exc:
        return {"error": str(exc)}
    except (ValueError, sqlite3.Error, OSError):
        return {"error": "Yerel kayıtlar açılamadı."}


def main():
    payload = json.load(sys.stdin)
    json.dump(respond(payload), sys.stdout, ensure_ascii=False)

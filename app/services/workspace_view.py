"""Console archive and linked laboratory measurements."""
from datetime import date

from app.clinical.laboratory import SAME, evaluate, stamp
from app.clinical.targets import case_targets
from app.database import clients
from app.engine.daily import Entry
from app.models.workspace import Plan
from app.services import workspace
from app.services.calculations import PlanReport
from app.services.daily_view import index, report
from app.services.lab_view import inputs
from app.services.target_view import display


def context(session):
    key, token = session.active, session.workspace.revision_id
    if not token or not clients.supports_workspace():
        raise ValueError("Önce v3 dosyasında danışan aç veya 37 → 7 ile kaydet.")
    if clients.load_version(key, token) != session.current:
        raise ValueError("Vaka bilgileri değişti. Önce 37 → 8 ile kaydet.")
    return key, token


def autosave(session):
    owner = context(session)
    state = session.workspace
    current = state.opened_plan
    plan = Plan(kind="draft", day=current.content.day if current else date.today(),
                title=current.content.title if current else "Günlük taslak",
                source_id=current.id if current else None, entries=tuple(state.daily_plan),
                targets=current.content.targets if current else ())
    row = workspace.store_plan(*owner, plan, clear_draft=state.draft_id)
    state.draft_id = row.id
    print("Korumalı taslak kaydedildi.")


def archive_menu(ask, session, pref=None, stress=None):
    owner = context(session)
    state = session.workspace
    rows = workspace.records(*owner)
    choices = [r for r in reversed(rows) if r.content.kind != "lab"]
    print(session.current.name, "• Açık plan", state.opened_plan.id[:8] if state.opened_plan else "yeni")
    names = {"draft": "Taslak", "meal": "Öğün", "plan": "Plan"}
    for i, row in enumerate(choices, 1):
        p = row.content
        print(i, names[p.kind], p.day, p.title, row.series[:8], f"v{row.revision}",
              row.id[:8], row.created.astimezone().strftime("%d.%m.%Y %H:%M"), p.note)
    print("9 Seçili planı güncel katalogla yeniden hesapla")
    print("1 Yeni plan / farklı tarihe kopya   2 Aç   3 Yeni sürüm   4 Eski sürümü geri yükle")
    op = ask("5 Menü 33 öğününü kaydet   6 Taslak kaydet   7 Otomatik taslak   8 İncele   0 Geri")
    if op in ("", "0"):
        return
    if op == "7":
        state.autosave = ask("34, 36, 43 dönüşünde değişen dolu planı şifreli taslak olarak kaydet? e/h", "h") == "e"
        return
    if op == "6":
        autosave(session)
        return
    if op in ("2", "4", "8", "9"):
        row = choices[index(ask, "Kayıt numarası", choices)]
        plan = row.content
        if op == "9":
            if plan.kind != "plan":
                raise ValueError("Kayıtlı bir plan seç.")
            plan = workspace.refresh_plan(plan)
        if plan.empty_meals:
            for empty in plan.empty_meals:
                print(f"{empty.position + 1}. {empty.name} {empty.at} · Boş öğün")
            if not plan.entries:
                print("Bu taslak yalnız boş öğünlerden oluşuyor. Düzenlemek için masaüstünde aç.")
                return
            if op == "2":
                print("Konsolda yalnız dolu öğünler açılır. Özgün taslak arşivde korunur.")
        report(plan.entries)
        if plan.targets:
            display(PlanReport(plan.entries).compare_targets(plan.targets), plan.entries)
        if op == "8":
            return
        if plan.kind == "meal":
            if op == "2" and ask("Menü 33 taslağı bu öğünle değişsin mi? e/h", "h") == "e":
                state.meal_lines[:] = plan.entries[0].lines
            return
        if ask("Açık günlük taslak değiştirilsin mi? e/h", "h") != "e":
            return
        if op == "9":
            state.daily_plan[:] = plan.entries
            state.opened_plan, state.draft_id = row, None
            print("Güncel değerler yalnız taslağa alındı. Kaydetmek için 44 → 3 veya 44 → 1.")
            return
        if op == "4":
            if ask("Geçmiş korunarak yeni sürüm eklensin mi? e/h", "h") != "e":
                return
            row = workspace.restore(*owner, row.id, workspace.latest(rows, row).id)
        state.daily_plan[:] = row.content.entries
        state.draft_id = row.id if plan.kind == "draft" and not plan.empty_meals else None
        state.opened_plan = row
        if plan.kind == "draft":
            state.opened_plan = workspace.find(rows, plan.source_id) if plan.source_id else None
        return
    if op not in ("1", "3", "5"):
        raise ValueError("Listeden seçim yap.")
    current = state.opened_plan if op != "5" else None
    if op == "3" and not current:
        raise ValueError("Önce kayıtlı plan aç.")
    day = current.content.day if op == "3" else stamp(ask("Tarih", date.today().isoformat()))
    title = ask("Başlık", current.content.title if current else "")
    note = ask("Açıklama")
    entries = (Entry(title, "", tuple(state.meal_lines)),) if op == "5" else tuple(state.daily_plan)
    targets = current.content.targets if current else ()
    if pref and op != "5" and ask("Menü 21 hedeflerini bu plana ekle? e/h", "h") == "e":
        targets = case_targets(session.current, pref, stress=stress)
    plan = Plan(kind="meal" if op == "5" else "plan", day=day, title=title, note=note,
                entries=entries, source_id=current.id if current else None, targets=targets)
    if ask("Bu danışana kaydet? e/h", "h") != "e":
        return
    result = workspace.store_plan(*owner, plan, base=current.id if op == "3" else None,
                                  clear_draft=state.draft_id if op != "5" else None)
    if op != "5":
        state.opened_plan, state.draft_id = result, None
    print("Kaydedildi", result.id[:8], "• sürüm", result.revision)


def lab_menu(ask, session):
    owner = context(session)
    rows = [r for r in workspace.records(*owner) if r.content.kind == "lab"]
    rows.sort(key=lambda r: r.content.data["date"], reverse=True)
    print(session.current.name, "• Kurgusal laboratuvar geçmişi")
    for i, row in enumerate(rows, 1):
        out = evaluate(row.content.data)
        print(i, *(out[k] for k in ("date", "test", "lab", "sample", "value", "unit", "reference", "state", "change")))
    if ask("1 Yeni ölçüm   0 Geri") != "1":
        return
    data = inputs(ask)
    prior = None
    if rows and ask("Geçmişten karşılaştırma seç? e/h", "h") == "e":
        prior = rows[index(ask, "Ölçüm numarası", rows)].id
        data["same"] = ask(SAME + " e/h", "h") == "e"
    _, out = workspace.lab_result(rows, data, prior)
    print(out["state"], out["change"], out["note"])
    if ask("Ölçümü bu danışana kaydet? e/h", "h") == "e":
        workspace.store_lab(*owner, data, prior)
        print("Ölçüm kaydedildi.")

import sqlite3
from dataclasses import replace
from app.engine.batch import BASE, Card, Line, standard
from app.database.batch_cards import setup, save, load
from app.database.filters import number
from app.database.catalog import catalog


def show(card, count):
    rows = [line.scale(count) for line in card.lines]
    print(f"\n{card.name} • {card.kind} • {count} kişi")
    print("Dayanak", card.source)
    print("Net miktarlar • Fire hazırlık aşamasına ait. — bilinmiyor veya uygulanmaz.")
    print(f"{'Malzeme':<28}{'Kişi başı':>13}{'Net toplam':>17}{'Fire %':>10}{'Brüt g':>15}{'Fire g':>14}")
    for pos, (line, (net, gross, loss)) in enumerate(zip(card.lines, rows), 1):
        tail = f"{'—':>10}{'—':>15}{'—':>14}" if gross is None else (
            f"{line.waste:10f}{gross:15.2f}{loss:14.2f}")
        print(f"{pos:2} {line.name:<25}{str(line.net)+' '+line.unit:>13}{str(net)+' '+line.unit:>17}"+tail)
    subtotal = sum(net for line,(net,_,_) in zip(card.lines,rows) if line.unit == "g")
    print(f"Gramlı kalemlerin net toplamı {subtotal:f} g • Adetler hariç.")
    if card.portion:
        print(f"Tanımlı porsiyon {card.portion:f} g • Hedef ürün {card.portion*count:f} g")
    else:
        print("Pişmiş/servise hazır porsiyon bilinmiyor. Su ve ürün verimini ayrıca kontrol et.")


def edit_line(ask, old=None):
    name = ask("Malzeme", old.name if old else "")
    unit = ask("g veya adet", old.unit if old else "g")
    value = number(ask("Kişi başı net", str(old.net) if old else ""))
    waste = None
    if unit == "g":
        default = str(old.waste) if old and old.waste is not None and old.name == name else "?"
        raw = ask("Hazırlık firesi % • bilinmiyorsa ?", default)
        waste = None if raw == "?" else number(raw)
    return Line(name, value, unit, waste)


def batch_menu(ask):
    try:
        with catalog() as db:
            setup(db)
            print("30 Gramaj planı • Menü 28 ve 29 kayıtlarından bağımsız. ! iptal.")
            op = ask("1 Bakanlık Ek 6   2 Yerel sürümler   3 Yeni kart   Enter geri")
            parent = None
            if not op:
                return
            if op == "1":
                print("Hafif aktif yetişkin örnekleri • Net çiğ girdi listeleri")
                for i, (name, page, _) in enumerate(BASE,1):
                    print(i, name, "s.", page)
                card = standard(int(ask("Liste numarası", "1")))
            elif op == "2":
                rows = db.execute("SELECT id,name,kind,revision,parent FROM batch_cards ORDER BY id DESC").fetchall()
                if not rows:
                    print("Henüz yerel kart yok.")
                    return
                for key,name,kind,rev,prev in rows:
                    print(key,name,kind,"sürüm",rev,"önceki",prev or "—")
                parent = int(ask("Kayıt numarası"))
                card = load(db,parent)
            elif op == "3":
                card = Card(ask("Ad"), ask("Ev veya TBS", "Ev"), ask("Kaynak veya ölçüm notu"), (edit_line(ask),))
            else:
                raise ValueError("1–3 arasında seç.")
            count = int(ask("Kişi sayısı", "100"))
            show(card,count)
            while True:
                print("1 Ölçekle   2 Satır düzenle   3 Ekle   4 Sil   5 Porsiyon tanımla")
                cmd = ask("6 Yerel kopya kaydet   7 Yeni revizyon kaydet   Enter kaydetmeden dön")
                if cmd in ("", "0"):
                    return
                try:
                    lines = list(card.lines)
                    if cmd == "1":
                        new_count = int(ask("Kişi sayısı"))
                        lines[0].scale(new_count)
                        count = new_count
                    elif cmd in ("2","3","4"):
                        if cmd == "3":
                            lines.append(edit_line(ask))
                        else:
                            pos = int(ask("Malzeme sırası"))-1
                            if not 0 <= pos < len(lines):
                                raise ValueError("Geçersiz sıra.")
                            if cmd == "2":
                                lines[pos] = edit_line(ask, lines[pos])
                            else:
                                lines.pop(pos)
                        card = replace(card, lines=tuple(lines), portion=None)
                        print("Değişiklik sonrası porsiyonu tekrar tanımla.")
                    elif cmd == "5":
                        card = replace(card, portion=number(ask("Servise hazır tek porsiyon g")))
                    elif cmd in ("6","7"):
                        if cmd == "7" and parent is None:
                            raise ValueError("Önce 6 ile yerel kopya oluştur.")
                        final = replace(card, name=ask("Yerel ad",card.name), kind=ask("Ev veya TBS",card.kind))
                        print("Yerel kart kaydedildi • ID", save(db,final,parent if cmd=="7" else None))
                        return
                    else:
                        raise ValueError("1–7 arasında seç.")
                    show(card,count)
                except ValueError as exc:
                    print("Girdiyi kontrol et.",exc)
    except (ValueError, OSError, sqlite3.Error) as exc:
        print("Gramaj planı açılamadı.",exc)

"""Explicit offline maintenance for fictional client databases."""
from argparse import ArgumentParser
import sqlite3

from app.database import client_migrations as migration
from app.database.client_switch import SwitchError, recover_interrupted, switch


def main(argv=None):
    parser = ArgumentParser(description="Çevrimdışı danışan dosyası bakımı. Önce NutriCore uygulamalarını kapat.")
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "backup", "restore", "migrate", "workspace"):
        command = commands.add_parser(action)
        command.add_argument("source")
        if action in ("migrate", "workspace"):
            command.add_argument("backup")
        if action != "verify":
            command.add_argument("output")
    for action in ("activate", "rollback"):
        command = commands.add_parser(action, allow_abbrev=False)
        command.add_argument("active", help="Etkin clients.sqlite3")
        command.add_argument("candidate", help="Hazırlanan v3 dosyası veya eski sürüm yedeği")
        command.add_argument("backup", help="İşlem öncesi tam yedek için kullanılmamış yol")
        command.add_argument("--apply", action="store_true", help="Yedek al ve değişikliği uygula")
        if action == "rollback":
            command.add_argument("--archive-newer", action="store_true",
                                 help="Sonraki verileri yalnız v3 yedeğinde bırak")
    recovery = commands.add_parser("recover-journal", allow_abbrev=False)
    recovery.add_argument("active")
    recovery.add_argument("backup", help="Kesilen işlemden önce alınmış doğrulanmış yedek")
    recovery.add_argument("--apply", action="store_true", required=True)
    args = parser.parse_args(argv)
    committed = False
    try:
        if args.action == "recover-journal":
            recover_interrupted(args.active, args.backup)
            path = args.active
        elif args.action in ("activate", "rollback"):
            result = switch(args.active, args.candidate, args.backup, rollback=args.action == "rollback",
                            apply=args.apply, archive_newer=getattr(args, "archive_newer", False))
            if not args.apply:
                print(f"Önizleme · v{result.current} → v{result.target} · Danışan {result.clients} → "
                      f"{result.target_clients} · Vaka sürümü {result.revisions} → {result.target_revisions} "
                      f"· Çalışma kaydı {result.workspace} → 0")
                if result.newer:
                    print("Sonraki veriler yalnız tam v3 yedeğinde kalacak.")
                print("Dosyalar değişmedi. Uygulamak için --apply kullan.")
                return
            committed = True
            path = args.active
        elif args.action == "migrate":
            path = migration.migrate_v1_to_v2(args.source, args.backup, args.output)
        elif args.action == "workspace":
            path = migration.migrate_v2_to_v3(args.source, args.backup, args.output)
        elif args.action == "backup":
            path = migration.backup_database(args.source, args.output)
        elif args.action == "restore":
            path = migration.restore_database(args.source, args.output)
        else:
            path = args.source
        version, count, revisions = migration.verify(path)
        if committed and (version, count, revisions) != (result.target, result.target_clients, result.target_revisions):
            raise ValueError
    except SwitchError as exc:
        parser.exit(1, f"{exc}\n")
    except FileExistsError:
        parser.exit(1, "Hedef zaten var. Yeni bir dosya adı seç.\n")
    except (ValueError, TypeError, OSError, sqlite3.Error):
        if committed:
            parser.exit(1, "Geçiş uygulandı ancak son denetim başarısız. Dosyaları koru ve yeniden doğrula.\n")
        parser.exit(1, "İşlem doğrulanamadı. Dosyaları, sürümü ve Windows profilini kontrol et. "
                       "Kısmi çıktıları kullanma.\n")
    print(f"Doğrulandı · v{version} · {count} danışan · {revisions} vaka kaydı")


if __name__ == "__main__":
    main()

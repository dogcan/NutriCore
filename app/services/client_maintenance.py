"""Explicit offline maintenance for fictional client databases."""
from argparse import ArgumentParser
import sqlite3

from app.database import client_migrations as migration


def main(argv=None):
    parser = ArgumentParser(description="Danışan dosyasını çevrimdışı doğrula veya ayrı hedefe kopyala.")
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("verify", "backup", "restore", "migrate", "workspace"):
        command = commands.add_parser(action)
        command.add_argument("source")
        if action in ("migrate", "workspace"):
            command.add_argument("backup")
        if action != "verify":
            command.add_argument("output")
    args = parser.parse_args(argv)
    try:
        if args.action == "migrate":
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
    except FileExistsError:
        parser.exit(1, "Hedef zaten var. Yeni bir dosya adı seç.\n")
    except (ValueError, TypeError, OSError, sqlite3.Error):
        parser.exit(1, "İşlem doğrulanamadı. Dosyaları, sürümü ve Windows profilini kontrol et. "
                       "Kısmi çıktıları kullanma.\n")
    print(f"Doğrulandı · v{version} · {count} danışan · {revisions} vaka kaydı")


if __name__ == "__main__":
    main()

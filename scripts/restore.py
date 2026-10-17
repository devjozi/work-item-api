"""Check a SQLite backup before replacing the configured database."""
from pathlib import Path
import shutil
import sqlite3
import sys

from app.config import get_settings


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m scripts.restore BACKUP_PATH")

    source = Path(sys.argv[1])
    if not source.exists():
        raise SystemExit(f"Backup does not exist: {source}")

    with sqlite3.connect(source) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SystemExit("Backup failed SQLite integrity_check")

    url = get_settings().database_url
    prefix = "sqlite:///"
    if not url.startswith(prefix):
        raise SystemExit("Built-in restore currently supports SQLite URLs only.")

    target = Path(url[len(prefix):])
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    print(target)


if __name__ == "__main__":
    main()

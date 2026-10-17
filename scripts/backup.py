"""Create a consistent backup of the configured SQLite database."""
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from app.config import get_settings


def main() -> None:
    url = get_settings().database_url
    prefix = "sqlite:///"
    if not url.startswith(prefix):
        raise SystemExit("Built-in backup currently supports SQLite URLs only.")

    source = Path(url[len(prefix):])
    if not source.exists():
        raise SystemExit(f"Database does not exist: {source}")

    target = Path("backups") / f"foundation-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.db"
    target.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(source) as src, sqlite3.connect(target) as dst:
        src.backup(dst)

    print(target)


if __name__ == "__main__":
    main()

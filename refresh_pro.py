"""Refresh the static site's latest published pro games."""
from datetime import datetime, timezone
import json
from pathlib import Path
import connectors


def main():
    data = {}
    for service in ("KifuDepot", "Tygem"):
        rows = connectors.pro_list(service)["games"][:5]
        for row in rows:
            row.update(connectors.record(dict(service=service, id=row["id"])))
        data[service] = rows
    data["updated"] = datetime.now(timezone.utc).date().isoformat()
    Path(__file__).with_name("latest.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()

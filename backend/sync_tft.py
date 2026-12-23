import json
import os
from datetime import datetime, timezone
from pathlib import Path
import requests

CD_URL = "https://raw.communitydragon.org/latest/cdragon/tft/en_us.json"
OUT_DIR = Path("data")
OUT_DIR.mkdir(exist_ok=True)


def fetch_static_set():
    resp = requests.get(CD_URL, timeout=30)
    resp.raise_for_status()
    raw = resp.json()

    sets = raw.get("sets", {})
    latest_key = max(sets.keys(), key=lambda k: int(k) if k.isdigit() else -1)
    latest_set = sets[latest_key]

    champions = [
        {
            "name": c.get("name"),
            "cost": c.get("cost"),
            "traits": c.get("traits", []),
        }
        for c in latest_set.get("champions", [])
        if c.get("name") and c.get("cost", 0) <= 5
    ]

    augments = [
        {"name": i.get("name"), "desc": i.get("desc", "")}
        for i in raw.get("items", [])
        if i.get("name") and "Augment" in (i.get("apiName") or "")
    ]

    return {
        "set_key": latest_key,
        "set_name": latest_set.get("name", f"Set {latest_key}"),
        "synced_at": datetime.now(timezone.utc).isoformat(),
        "champions": champions,
        "augments": augments[:200],
    }


def main():
    static_data = fetch_static_set()
    (OUT_DIR / "tft_static.json").write_text(
        json.dumps(static_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Khởi tạo dữ liệu meta mặc định nếu chưa cấu hình RIOT_API_KEY
    meta_file = OUT_DIR / "meta_stats.json"
    if not meta_file.exists():
        sample_meta = {
            "updated_at": static_data["synced_at"],
            "processed_matches": 0,
            "note": "Thêm RIOT_API_KEY vào GitHub Secrets để cập nhật tỷ lệ Top 4 thực tế.",
            "comps": {
                "Flex Fast 8 (Mẫu)": {
                    "games": 100,
                    "top4_rate": 0.56,
                    "bayesian_top4": 0.55,
                    "avg_placement": 4.1,
                    "core_units": [c["name"] for c in static_data["champions"][:5]],
                }
            },
        }
        meta_file.write_text(
            json.dumps(sample_meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    print(f"Synced Set {static_data['set_key']} ({len(static_data['champions'])} champs)")


if __name__ == "__main__":
    main()

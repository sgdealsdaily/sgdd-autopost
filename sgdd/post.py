"""Posting job: publishes one category from today's manifest to every enabled platform.

python -m sgdd.post --category food           # or let the cron schedule pick the category
python -m sgdd.post --category food --dry-run # show what would be posted
"""
import argparse
import json
import os
from datetime import date

from . import publish
from .config import CATEGORIES, CRON_TO_CATEGORY, raw_url, today_sgt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--category")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    key = a.category or CRON_TO_CATEGORY.get(os.environ.get("SCHEDULE", ""))
    if key not in CATEGORIES:
        raise SystemExit(f"Unknown category / schedule: {key!r}")
    label = CATEGORIES[key]["label"]

    if os.environ.get("AUTOPOST", "on").lower() == "off":
        publish.notify_admin(f"⏸ {label}: not posted because AUTOPOST=off")
        return

    today = today_sgt()
    path = os.path.join(ROOT, "posts", today.isoformat(), "manifest.json")
    if not os.path.exists(path):
        publish.notify_admin(f"⚠️ {label}: no posts generated for {today} – morning job failed? Nothing posted.")
        return
    manifest = json.load(open(path))
    e = manifest["categories"].get(key, {})
    if e.get("status") != "ready":
        print(f"{label} skipped today: {e.get('reason')}")
        return

    # last-second safety: drop the whole post if any deal has expired since the morning
    expired = [d["title"] for d in e["deals"] if date.fromisoformat(d["end_date"]) < today]
    if expired:
        publish.notify_admin(f"⚠️ {label}: not posted, deals expired: {', '.join(expired)}")
        return

    platforms = [p.strip() for p in os.environ.get("PLATFORMS", "telegram,instagram,facebook,threads").split(",") if p.strip()]
    img_url, img_path = raw_url(e["image"]), os.path.join(ROOT, e["image"])
    jobs = {
        "instagram": lambda: publish.instagram(img_url, e["caption"]),
        "facebook": lambda: publish.facebook(img_url, e["caption"]),
        "threads": lambda: publish.threads(img_url, e["threads_caption"]),
        "telegram": lambda: publish.telegram(img_path, e["telegram_caption"]),
    }
    results = []
    for p in platforms:
        if p in e["posted"]:
            results.append(f"• {p}: already posted")
            continue
        if a.dry_run:
            results.append(f"• {p}: dry run, image {img_url}")
            continue
        try:
            e["posted"][p] = jobs[p]()
            results.append(f"• {p}: ✅")
        except Exception as ex:  # noqa: BLE001
            results.append(f"• {p}: ❌ {str(ex)[:300]}")
    json.dump(manifest, open(path, "w"), ensure_ascii=False, indent=1)
    publish.notify_admin(f"{CATEGORIES[key]['emoji']} {label} post – {today}\n" + "\n".join(results))
    if any("❌" in r for r in results):
        raise SystemExit(1)   # makes the GitHub run show red


if __name__ == "__main__":
    main()

"""Morning job: research -> verify -> render -> captions -> posts/<date>/manifest.json

python -m sgdd.generate                       # real run (needs ANTHROPIC_API_KEY)
python -m sgdd.generate --fixture tests/fixture_deals.json   # offline test, no API calls
"""
import argparse
import json
import os
import traceback
from datetime import date, timedelta

from . import captions
from .config import CATEGORIES, MAX_DEALS, MIN_DEALS, SUB_MAX, TITLE_MAX, today_sgt
from .publish import notify_admin
from .render import render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ["id", "badge", "title", "subline", "caption_line", "brand", "end_date", "official_url"]


def problems(d: dict, today: date) -> list[str]:
    p = [f"missing {k}" for k in REQUIRED if not str(d.get(k, "")).strip()]
    if p:
        return p
    try:
        end = date.fromisoformat(d["end_date"])
        if end < today:
            p.append(f"expired {end}")
    except ValueError:
        p.append(f"bad end_date {d['end_date']!r}")
    if len(d["title"]) > TITLE_MAX:
        p.append(f"title {len(d['title'])} chars")
    if len(d["subline"]) > SUB_MAX:
        p.append(f"subline {len(d['subline'])} chars")
    if len(d["badge"]) > 7:
        p.append("badge too long")
    return p


def recent_deals(days=3):
    try:
        hist = json.load(open(os.path.join(ROOT, "data/history.json")))
    except (OSError, ValueError):
        return [], []
    cutoff = (today_sgt() - timedelta(days=days)).isoformat()
    return [h for h in hist if h["date"] >= cutoff], hist


def build_category(key, today, found, verified, log):
    """Pick up to 5 deals: main list first, then backups, only valid + confirmed ones."""
    picked, spare = [], []
    for d in found.get("deals", []) + found.get("backups", []):
        why = problems(d, today)
        v = verified.get(d.get("id")) if verified is not None else {"verdict": "confirmed"}
        if v is None or v.get("verdict") != "confirmed":
            why.append("not confirmed: " + (v or {}).get("reason", "not checked"))
        if why:
            log.append(f"  ✗ {key}: {d.get('title', '?')} – {'; '.join(why)}")
            continue
        (picked if len(picked) < MAX_DEALS else spare).append(d)
    return picked, spare[:2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", help="JSON file with pre-found deals (skips Claude research + verify)")
    ap.add_argument("--only", help="comma list of categories")
    a = ap.parse_args()

    today = today_sgt()
    day_label = f"{today:%a} {today.day} {today:%b}"
    out_dir = os.path.join("posts", today.isoformat())
    os.makedirs(os.path.join(ROOT, out_dir), exist_ok=True)
    fixture = json.load(open(a.fixture)) if a.fixture else None
    recent, history = recent_deals()
    manifest = {"date": today.isoformat(), "categories": {}}
    log = [f"SG Deals Daily – {day_label}: morning run"]

    for key in (a.only.split(",") if a.only else CATEGORIES):
        c = dict(CATEGORIES[key], top=f"{today:%a} {today.day:02d} {today:%b}".upper() + f" · {CATEGORIES[key]['tag']}")
        entry = {"status": "skipped"}
        try:
            if fixture:
                found, verified = fixture[key], None
            else:
                from .research import research, verify
                found = research(key, today, [f"{h['brand']} – {h['title']}" for h in recent if h["category"] == key])
                verified = verify(key, today, found.get("deals", []) + found.get("backups", []))
            deals, backups = build_category(key, today, found, verified, log)
            if len(deals) < MIN_DEALS:
                entry["reason"] = f"only {len(deals)} confirmed deals (need {MIN_DEALS})"
            else:
                img = f"{out_dir}/SG-Deals-Daily-{c['label']}-{today.day:02d}{today:%b}.jpg"
                while True:   # drop any row whose text overflows, re-render
                    probs = render(c, [(d["badge"], d["title"], d["subline"]) for d in deals], os.path.join(ROOT, img))
                    bad = sorted({int(p.split()[1]) - 1 for p in probs if p.startswith("row ")}, reverse=True)
                    if not bad or len(deals) - len(bad) < MIN_DEALS:
                        break
                    for i in bad:
                        log.append(f"  ✗ {key}: {deals.pop(i)['title']} – text too wide for the card")
                if probs:
                    entry["reason"] = "layout check failed: " + ", ".join(probs)
                else:
                    entry = {"status": "ready", "image": img, "deals": deals, "backups": backups,
                             "caption": captions.full_caption(c, day_label, deals),
                             "telegram_caption": captions.telegram_caption(c, day_label, deals),
                             "threads_caption": captions.threads_caption(c, day_label, deals),
                             "posted": {}}
                    history += [{"date": today.isoformat(), "category": key, "brand": d["brand"],
                                 "title": d["title"]} for d in deals]
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            entry = {"status": "skipped", "reason": f"error: {type(e).__name__}: {str(e)[:200]}"}
        manifest["categories"][key] = entry
        if entry["status"] == "ready":
            log.append(f"✅ {c['label']}: {len(entry['deals'])} deals ready, posts at {c['post_time']}")
            log += [f"   • {d['title']} ({d['brand']}, till {d['end_date']})" for d in entry["deals"]]
        else:
            log.append(f"⏭ {c['label']}: SKIPPED – {entry['reason']}")

    json.dump(manifest, open(os.path.join(ROOT, out_dir, "manifest.json"), "w"), ensure_ascii=False, indent=1)
    keep = (today - timedelta(days=14)).isoformat()
    json.dump([h for h in history if h["date"] >= keep], open(os.path.join(ROOT, "data/history.json"), "w"),
              ensure_ascii=False, indent=1)
    log.append("To pause all posting: GitHub repo → Settings → Variables → AUTOPOST = off")
    notify_admin("\n".join(log))


if __name__ == "__main__":
    main()

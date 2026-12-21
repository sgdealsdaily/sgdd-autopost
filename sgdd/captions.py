"""Caption builders per platform (limits: Instagram 2200, Telegram photo 1024, Threads 500)."""
from datetime import date

NUM = ["1⃣", "2⃣", "3⃣", "4⃣", "5⃣"]


def _short(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%b}"


def full_caption(c: dict, day_label: str, deals: list[dict]) -> str:
    lines = [f"{c['emoji']} {c['cat']} DEALS TODAY – {day_label}"]
    lines += [f"{NUM[i]} {d['caption_line']}" for i, d in enumerate(deals)]
    lines += [f"T&Cs apply. {c['check']}", f"📌 Save this · {c['cta']} 👇", "", c["hashtags"]]
    return "\n".join(lines)


def telegram_caption(c, day_label, deals):
    cap = full_caption(c, day_label, deals)
    if len(cap) <= 1024:
        return cap
    cap = full_caption(c, day_label, deals).rsplit("\n\n", 1)[0]          # drop hashtags first
    return cap if len(cap) <= 1024 else cap[:1020] + "…"


def threads_caption(c, day_label, deals):
    head = f"{c['emoji']} {c['cat']} DEALS TODAY – {day_label}"
    tail = f"T&Cs apply. {c['check']}\n#sgdeals"
    body = [f"{NUM[i]} {d['brand']}: {d['title']} (till {_short(d['end_date'])})" for i, d in enumerate(deals)]
    text = "\n".join([head, *body, tail])
    while len(text) > 500 and body:
        body.pop()
        text = "\n".join([head, *body, "More deals in the picture 👆", tail])
    return text[:500]

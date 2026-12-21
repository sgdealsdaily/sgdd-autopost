"""Publishing to Instagram, Facebook Page, Threads (Meta official APIs) and a Telegram channel."""
import os
import time

import requests

from .config import GRAPH_VERSION

FB = f"https://graph.facebook.com/{GRAPH_VERSION}"
TH = "https://graph.threads.net/v1.0"


def _check(r):
    try:
        j = r.json()
    except ValueError:
        j = {"raw": r.text[:300]}
    if r.status_code >= 400 or "error" in j:
        raise RuntimeError(f"{r.status_code}: {j.get('error', j)}")
    return j


def instagram(image_url: str, caption: str) -> str:
    ig, tok = os.environ["IG_USER_ID"], os.environ["META_PAGE_TOKEN"]
    cid = _check(requests.post(f"{FB}/{ig}/media", data={"image_url": image_url, "caption": caption,
                                                         "access_token": tok}, timeout=60))["id"]
    for _ in range(20):                       # wait until Instagram has fetched the image
        st = _check(requests.get(f"{FB}/{cid}", params={"fields": "status_code", "access_token": tok}, timeout=30))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram could not process the image: {st}")
        time.sleep(5)
    return _check(requests.post(f"{FB}/{ig}/media_publish", data={"creation_id": cid, "access_token": tok},
                                timeout=60))["id"]


def facebook(image_url: str, caption: str) -> str:
    page, tok = os.environ["FB_PAGE_ID"], os.environ["META_PAGE_TOKEN"]
    return _check(requests.post(f"{FB}/{page}/photos", data={"url": image_url, "message": caption,
                                                             "access_token": tok}, timeout=60))["id"]


def threads(image_url: str, text: str) -> str:
    uid, tok = os.environ["THREADS_USER_ID"], os.environ["THREADS_TOKEN"]
    cid = _check(requests.post(f"{TH}/{uid}/threads", data={"media_type": "IMAGE", "image_url": image_url,
                                                            "text": text, "access_token": tok}, timeout=60))["id"]
    time.sleep(30)                             # Meta recommends ~30s before publishing
    return _check(requests.post(f"{TH}/{uid}/threads_publish", data={"creation_id": cid, "access_token": tok},
                                timeout=60))["id"]


def telegram(image_path: str, caption: str) -> str:
    tok, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHANNEL"]
    with open(image_path, "rb") as f:
        j = _check(requests.post(f"https://api.telegram.org/bot{tok}/sendPhoto",
                                 data={"chat_id": chat, "caption": caption}, files={"photo": f}, timeout=60))
    return str(j["result"]["message_id"])


def notify_admin(text: str):
    """Private status message to Sri via the same bot. Never raises."""
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_ADMIN_CHAT_ID")
    print(text)
    if not (tok and chat):
        return
    try:
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                      data={"chat_id": chat, "text": text[:4000], "disable_web_page_preview": "true"}, timeout=30)
    except Exception as e:  # noqa: BLE001
        print("admin notify failed:", e)

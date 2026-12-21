"""Locked design + category settings for SG Deals Daily."""
import os
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
HANDLE = "@sgdealsdaily"
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v21.0")
REPO = os.environ.get("GITHUB_REPOSITORY", "")          # owner/name, set by GitHub Actions
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")

MIN_DEALS = 3     # fewer confirmed deals than this -> skip the category today
MAX_DEALS = 5
TITLE_MAX = 28
SUB_MAX = 50

CATEGORIES = {
    "food": dict(
        cat="FOOD", label="Food", emoji="🍜", tag="LUNCH LOBANG", foot="Tag your makan kaki",
        bg="#2E1710", card="#45251A", acc="#FFB570", sub="#E3CDBF",
        cta="Tag your makan kaki", check="Check before you go!",
        hashtags="#sgdeals #sgdealsdaily #sgfood #1for1 #sgfoodie #singaporefood #sgbuffet",
        scope="restaurants, cafes, bubble tea, buffets, fast food, bank-card dining deals",
        post_time="12:00"),
    "shopping": dict(
        cat="SHOPPING", label="Shopping", emoji="🛍️", tag="SHIOK LOBANG", foot="Save before it's gone",
        bg="#0E3B2E", card="#16503F", acc="#C6F36B", sub="#BFD9CF",
        cta="Tag a friend who needs this", check="Check before you buy!",
        hashtags="#sgdeals #sgdealsdaily #sgshopping #shopeesg #lazadasg #sgsales #lobang",
        scope="Shopee/Lazada/Amazon campaigns, groceries, home, electronics, delivery apps, bank-card shopping codes",
        post_time="16:00"),
    "travel": dict(
        cat="TRAVEL", label="Travel", emoji="✈️", tag="GETAWAY LOBANG", foot="Tag your travel kaki",
        bg="#13294B", card="#1D3A66", acc="#FF9F1C", sub="#C9D3E3",
        cta="Tag your travel kaki", check="Check before you book!",
        hashtags="#sgdeals #sgdealsdaily #sgtravel #flightdeals #travelsg #sgholiday",
        scope="flights, ferries, hotels, staycations, attractions, travel booking codes (Trip.com, Klook, Traveloka)",
        post_time="19:00"),
    "fashion": dict(
        cat="FASHION", label="Fashion", emoji="👗", tag="STYLE LOBANG", foot="Which one you getting?",
        bg="#5A0F1C", card="#741A2B", acc="#FFE3B3", sub="#E8C9CF",
        cta="Which one you getting?", check="Check before you buy!",
        hashtags="#sgdeals #sgdealsdaily #sgfashion #ootdsg #sgsale #uniqlosg",
        scope="clothes, shoes, bags, accessories; Uniqlo weekly Limited Offers (change every Friday), Zalora, H&M, Charles & Keith, sportswear",
        post_time="20:00"),
}

# GitHub cron (UTC) -> category. Keep in sync with .github/workflows/post.yml
CRON_TO_CATEGORY = {
    "53 3 * * *": "food",       # 11:53 SGT
    "53 7 * * *": "shopping",   # 15:53 SGT
    "53 10 * * *": "travel",    # 18:53 SGT
    "53 11 * * *": "fashion",   # 19:53 SGT
}


def today_sgt():
    return datetime.now(SGT).date()


def raw_url(path: str) -> str:
    """Public URL of a committed file (repo must be public for Instagram/Threads to fetch it)."""
    return f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{path}"

import os
import json
import base64
from datetime import datetime, timezone
import requests

EBAY_CLIENT_ID = os.environ["EBAY_CLIENT_ID"]
EBAY_CLIENT_SECRET = os.environ["EBAY_CLIENT_SECRET"]
EBAY_SELLER_USERNAME = os.environ["EBAY_SELLER_USERNAME"]

OUTPUT_PATH = "listings.json"
MAX_ITEMS = 24


def get_app_token() -> str:
    credentials = f"{EBAY_CLIENT_ID}:{EBAY_CLIENT_SECRET}"
    encoded = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")
    resp = requests.post(
        "https://api.ebay.com/identity/v1/oauth2/token",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {encoded}",
        },
        data={
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def fetch_seller_listings(token: str) -> list[dict]:
    resp = requests.get(
        "https://api.ebay.com/buy/browse/v1/item_summary/search",
        headers={
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_US",
        },
        params={
            "q": "card",  # Required by eBay Browse API alongside the seller filter
            "filter": f"sellers:{{{EBAY_SELLER_USERNAME}}}",
            "limit": MAX_ITEMS,
            "sort": "newlyListed",
        },
        timeout=30,
    )
    resp.raise_for_status()
    summaries = resp.json().get("itemSummaries", [])

    items = []
    for item in summaries:
        price_val = item.get("price", {}).get("value")
        items.append({
            "title": item.get("title", "Untitled Listing"),
            "price": float(price_val) if price_val is not None else 0.0,
            "url": item.get("itemWebUrl", ""),
            "image": item.get("image", {}).get("imageUrl", ""),
            "condition": item.get("condition", ""),
        })
    return items


def main():
    token = get_app_token()
    items = fetch_seller_listings(token)
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "items": items,
    }
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Saved {len(items)} listings to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

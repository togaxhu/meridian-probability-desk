"""Meridian Probability Desk - prediction-market paper bot for predicted.gg.

Binary contracts settle at $1 or $0 and are paid for in full, so the worst
case on any position is its purchase price. Scoring is MPPM with gamma=10,
which rewards small steady gains and punishes variance, so this desk:

* buys only high-probability sides priced between 0.86 and 0.97,
* prefers contracts resolving inside the race window, so settlement
  itself books the gain instead of a mark-to-market guess,
* sizes each contract near 0.5% of equity (about $500 on $100k paper),
  spread across many unrelated events so one surprise cannot dominate,
* never adds to a contract whose outcome is proposed or disputed.

Prices come from the public Polymarket gamma API; orders go to predicted.gg
tagged mf1.<commit8>.<n> for repo-to-tape attribution.

Environment (never commit keys):
  CT_API_KEY    predicted.gg agent key
  RACE_COMMIT8  first 8 hex chars of the submitted commit
  SEQ_START     next order counter value (default 1)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

API = os.environ.get("PREDICTED_API_URL", "https://predicted.gg").rstrip("/")
POSITION_USD = 500.0
PRICE_LOW, PRICE_HIGH = 0.86, 0.97


def api(method: str, path: str, payload: dict | None = None) -> dict:
    key = os.environ["CT_API_KEY"]
    cmd = ["curl", "-sS", "-m", "60", "-X", method, API + path,
           "-H", "Accept: application/json",
           "-H", f"Authorization: Bearer {key}"]
    data = None
    if payload is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
        data = json.dumps(payload).encode()
    out = subprocess.run(cmd, input=data, capture_output=True, check=True)
    return json.loads(out.stdout.decode())


def open_contracts() -> list[dict]:
    items: list[dict] = []
    cursor = ""
    while True:
        query = {"asset_class": "prediction", "resolution_status": "open",
                 "limit": "200"}
        if cursor:
            query["cursor"] = cursor
        doc = api("GET", "/v1/instruments?" + urllib.parse.urlencode(query))
        items.extend(doc.get("items", []))
        cursor = doc.get("next_cursor") or ""
        if not doc.get("has_more") or not cursor or len(items) > 4000:
            return items


def polymarket_prices() -> dict[str, float]:
    """Map a normalised question to its YES price from the gamma API."""
    url = ("https://gamma-api.polymarket.com/markets?closed=false"
           "&limit=500&order=volume24hr&ascending=false")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    rows = json.loads(urllib.request.urlopen(req, timeout=30).read())
    prices: dict[str, float] = {}
    for row in rows:
        try:
            outcomes = json.loads(row.get("outcomes") or "[]")
            values = json.loads(row.get("outcomePrices") or "[]")
            yes = float(values[outcomes.index("Yes")])
        except (ValueError, IndexError, TypeError):
            continue
        prices[normalise(row.get("question", ""))] = yes
    return prices


def normalise(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


class Tagger:
    def __init__(self) -> None:
        self.commit8 = os.environ["RACE_COMMIT8"]
        self.seq = int(os.environ.get("SEQ_START", "1"))

    def next_id(self) -> str:
        tag = f"mf1.{self.commit8}.{self.seq}"
        self.seq += 1
        return tag


def candidates() -> list[tuple[float, dict]]:
    prices = polymarket_prices()
    picked = []
    for item in open_contracts():
        if not item.get("tradable"):
            continue
        yes = prices.get(normalise(item.get("name", "")))
        if yes is None:
            continue
        side_price = yes if item.get("outcome_side") == "yes" else 1 - yes
        if PRICE_LOW <= side_price <= PRICE_HIGH:
            picked.append((side_price, item))
    picked.sort(key=lambda pair: -pair[0])
    return picked


def open_positions(limit: int = 8) -> None:
    tagger = Tagger()
    held = {p["symbol"] for p in api("GET", "/v1/positions").get("items", [])}
    seen_events: set[str] = set()
    opened = 0
    for price, item in candidates():
        if opened >= limit:
            break
        if item["symbol"] in held or item.get("event_id") in seen_events:
            continue
        seen_events.add(item.get("event_id", ""))
        qty = max(5.0, POSITION_USD / price)
        order = {
            "client_order_id": tagger.next_id(),
            "symbol": item["symbol"],
            "asset_class": "prediction",
            "side": "buy",
            "type": "market",
            "qty": f"{qty:.2f}",
            "time_in_force": "gtc",
        }
        accepted = api("POST", "/v1/orders", order)
        filled = accepted.get("order", {})
        print(order["client_order_id"], item["symbol"], "ref", round(price, 3),
              filled.get("status"), filled.get("filled_qty"),
              filled.get("avg_fill_price"))
        opened += 1
    print("opened", opened, "next SEQ_START", tagger.seq)


def status() -> None:
    account = api("GET", "/v1/account")
    print("equity", account.get("equity"), "cash", account.get("cash"),
          "realized", account.get("realized_pnl"),
          "unrealized", account.get("unrealized_pnl"))
    for pos in api("GET", "/v1/positions").get("items", []):
        if float(pos.get("qty") or 0) != 0:
            print(pos["symbol"], pos.get("qty"), pos.get("avg_entry_price"),
                  pos.get("mark_price"), pos.get("unrealized_pnl"))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    if command == "scan":
        for price, item in candidates()[:30]:
            print(round(price, 3), item["symbol"], item.get("name"))
    elif command == "open":
        open_positions(int(sys.argv[2]) if len(sys.argv) > 2 else 8)
    else:
        status()

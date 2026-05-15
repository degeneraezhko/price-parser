import argparse
import csv
import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path

import yaml
import requests
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


class PriceDB:
    def __init__(self, db_path: str = "prices.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT,
                url TEXT,
                price REAL,
                parsed_at TEXT
            )
        """)
        self.conn.commit()

    def add(self, name: str, url: str, price: float):
        self.conn.execute(
            "INSERT INTO price_history (product_name, url, price, parsed_at) VALUES (?, ?, ?, ?)",
            (name, url, price, datetime.now().isoformat())
        )
        self.conn.commit()

    def last_price(self, name: str) -> float | None:
        row = self.conn.execute(
            "SELECT price FROM price_history WHERE product_name = ? ORDER BY parsed_at DESC LIMIT 1",
            (name,)
        ).fetchone()
        return row[0] if row else None

    def get_history(self, name: str = None) -> list[dict]:
        if name:
            rows = self.conn.execute(
                "SELECT product_name, url, price, parsed_at FROM price_history WHERE product_name = ? ORDER BY parsed_at",
                (name,)
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT product_name, url, price, parsed_at FROM price_history ORDER BY parsed_at"
            ).fetchall()
        return [{"name": r[0], "url": r[1], "price": r[2], "date": r[3]} for r in rows]

    def close(self):
        self.conn.close()


def parse_price(url: str, selector: str) -> float | None:
    try:
        resp = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        })
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        el = soup.select_one(selector)
        if not el:
            logger.warning(f"Selector '{selector}' not found at {url}")
            return None
        text = el.get_text(strip=True).replace("\xa0", "").replace(" ", "").replace(",", ".")
        digits = "".join(c for c in text if c.isdigit() or c == ".")
        return float(digits) if digits else None
    except Exception as e:
        logger.error(f"Parse error for {url}: {e}")
        return None


def export_csv(data: list[dict], path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "url", "price", "date"])
        writer.writeheader()
        writer.writerows(data)
    logger.info(f"Exported {len(data)} records to {path}")


def export_json(data: list[dict], path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    logger.info(f"Exported {len(data)} records to {path}")


def run(config_path: str, export: str = None):
    with open(config_path) as f:
        config = yaml.safe_load(f)

    settings = config.get("settings", {})
    db = PriceDB(settings.get("db_path", "prices.db"))

    for product in config["products"]:
        name = product["name"]
        url = product["url"]
        selector = product["selector"]
        target = product.get("target_price")

        logger.info(f"Parsing: {name}")
        price = parse_price(url, selector)

        if price is None:
            continue

        prev = db.last_price(name)
        db.add(name, url, price)

        if prev and price < prev:
            logger.info(f"PRICE DROP: {name} — {last} → {price}")

        if target and price <= target:
            logger.info(f"TARGET REACHED: {name} — {price} <= {target}")

    if export:
        data = db.get_history()
        export_dir = settings.get("export_dir", "exports/")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if export == "csv":
            export_csv(data, f"{export_dir}prices_{timestamp}.csv")
        elif export == "json":
            export_json(data, f"{export_dir}prices_{timestamp}.json")

    db.close()


def main():
    parser = argparse.ArgumentParser(description="Price Parser")
    parser.add_argument("--config", required=True, help="Path to YAML config")
    parser.add_argument("--export", choices=["csv", "json"], help="Export format")
    parser.add_argument("--schedule", action="store_true", help="Run on schedule")
    parser.add_argument("--interval", type=int, default=6, help="Hours between runs")
    args = parser.parse_args()

    if args.schedule:
        from apscheduler.schedulers.blocking import BlockingScheduler
        sched = BlockingScheduler()
        sched.add_job(run, "interval", hours=args.interval, args=[args.config, args.export])
        logger.info(f"Scheduled: every {args.interval}h")
        sched.start()
    else:
        run(args.config, args.export)


if __name__ == "__main__":
    main()

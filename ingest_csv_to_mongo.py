# ingest_csv_to_mongo.py
import os, csv
from datetime import datetime
from decimal import Decimal
from pymongo import MongoClient, ASCENDING
from dotenv import load_dotenv

load_dotenv()
uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
dbn = os.getenv("MONGODB_DB", "marketdata")
client = MongoClient(uri)
db = client[dbn]

# Ensure index: 1 bar per (symbol, date)
db.bars.create_index([("symbol", ASCENDING), ("date", ASCENDING)], unique=True)

# Change these if you want different symbol/file
SYMBOL = "SP"
CSV = r"data\SP-Continuous-Panama.csv"

# Expect header: Date,Open,High,Low,Close  with Date like YYYYMMDD
with open(CSV, newline="") as f:
    r = csv.DictReader(f)
    docs = []
    for row in r:
        d = datetime.strptime(row["Date"], "%Y%m%d")
        docs.append({
            "symbol": SYMBOL,
            "date": d,
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low":  float(row["Low"]),
            "close":float(row["Close"]),
            "volume": None,   # add if you have it later
            "source": "csv",
        })

    # Upsert line by line to be safe/idempotent
    for doc in docs:
        db.bars.update_one(
            {"symbol": doc["symbol"], "date": doc["date"]},
            {"$set": doc},
            upsert=True
        )

print(f"Ingested {len(docs)} bars for {SYMBOL} into '{dbn}.bars'")

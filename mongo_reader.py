# mongo_reader.py
import os
from datetime import datetime
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()
def connect():
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    dbn = os.getenv("MONGODB_DB", "marketdata")
    client = MongoClient(uri)
    return client[dbn]

def prices_iterator(symbol: str, start=None, end=None):
    """
    Yields rows like csv.reader would:
    [YYYYMMDD, Open, High, Low, Close] as strings
    """
    db = connect()
    q = {"symbol": symbol}
    if start or end:
        q["date"] = {}
        if start: q["date"]["$gte"] = start
        if end:   q["date"]["$lte"] = end
    cur = db.bars.find(q, {"_id":0}).sort("date", 1)

    for doc in cur:
        dstr = doc["date"].strftime("%Y%m%d")
        yield [dstr,
               f'{doc["open"]}',
               f'{doc["high"]}',
               f'{doc["low"]}',
               f'{doc["close"]}']

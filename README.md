Ed Seykota EMA System (with MongoDB architecture)

This project is a Python implementation of Ed Seykota’s classic exponential moving average (EMA) crossover trading system.
It demonstrates how to backtest the system using price data stored and retrieved from a MongoDB database instead of static CSV files.

Overview

The system follows Seykota’s original EMA crossover method:

Fast EMA for short-term trend signals

Slow EMA for long-term direction

Trades triggered on crossovers

Position sizing based on “heat” (risk fraction of equity)

ATR-based volatility adjustment and slippage simulation

All trades, equity changes, and metrics are logged to plain text files for easy analysis.

Key Features

MongoDB integration for data storage and retrieval

Flexible start and end dates for backtesting

Realistic trade accounting (slippage, heat, ATR)

Separate trade, metrics, and equity logs

Modular architecture for future multi-symbol expansion

Project Structure

seykota_ema/
seykota_ema.py -> main backtest logic
ingest_csv_to_mongo.py -> loads CSV data into MongoDB
mongo_reader.py -> reads data from MongoDB
.env -> database connection (not committed)
.gitignore -> ignores logs, data, and secrets
README.md -> this file

Data Setup

Prepare your data file:
Place a CSV file at data/SP-Continuous-Panama.csv
Format: Date,Open,High,Low,Close

Ingest into MongoDB:
python ingest_csv_to_mongo.py

Run the backtest:
python seykota_ema.py

Requirements

Python 3.8+
Install dependencies:
pip install pandas numpy pymongo python-dotenv

Database Connection

For local MongoDB, use a .env file in the project root:
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=marketdata

Logs

After running, the following logs are generated:
metrics-log.txt
trade-log.txt
equity-log.txt

Design Notes

The system separates three layers:

Strategy logic (EMA crossover rules)

Data access (MongoDB queries)

Persistence (CSV ingestion)

This modular structure allows scalable multi-asset testing, cloud-based data access, and rapid iteration.

Future Enhancements

Multi-symbol portfolio backtests

Performance analytics (MAR, Calmar, Lake Ratio)

Visualization of equity curves

Web dashboard integration

Author

Brock Holcombe
Python | Quantitative Systems | Risk Engineering

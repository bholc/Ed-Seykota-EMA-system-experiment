#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
from datetime import datetime as _dt
from decimal import Decimal
from mongo_reader import prices_iterator

# === PARAMETERS ===
slow   = Decimal('150.0')
fast   = Decimal('15.0')
heat   = Decimal('0.10')
skid   = Decimal('0.50')
comm   = Decimal('0.00')
atrm   = Decimal('5.0')
atrt   = Decimal('20.0')
start_equity = Decimal('1000000.00')

TWO_PLACES   = Decimal('1.00')
THREE_PLACES = Decimal('1.000')

weekdays = {0:'M',1:'T',2:'W',3:'H',4:'F',5:'S',6:'U'}

# === HELPERS ===
def parse_date_arg(s):
    """Accept YYYY or YYYY-MM-DD; return datetime or None."""
    if not s:
        return None
    s = s.strip()
    if len(s) == 4 and s.isdigit():
        return _dt(int(s), 1, 1)
    return _dt.strptime(s, "%Y-%m-%d")

class Trade:
    def __init__(self, units, entry_price):
        self.units = int(units)
        self.entry = Decimal(entry_price)
        self.exit  = Decimal('0.00')
        self.pnl   = Decimal('0.00')
    def update(self, price):
        self.pnl = self.units * (Decimal(price) - self.entry)
        return self.pnl

class BackOffice:
    def __init__(self, initial_balance):
        self.balance  = Decimal(initial_balance)
        self.open_pnl = Decimal('0.00')
        self.equity   = self.balance
        self.trades   = []
    def open_trade(self, t):
        self.trades.append(t)
    def close_trade(self, t):
        self.trades.remove(t)
        self.balance += t.pnl
    def update(self, price):
        self.open_pnl = Decimal('0.00')
        for tr in self.trades:
            self.open_pnl += tr.update(price)
        self.equity = self.balance + self.open_pnl

def round_size(size):
    return int(round(Decimal(size) / 250) * 250)

# === MAIN ===
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Seykota EMA backtest (MongoDB).")
    ap.add_argument("--symbol", default="SP", help="Instrument symbol in Mongo (default: SP)")
    ap.add_argument("--start",  default=None, help="Start date (YYYY or YYYY-MM-DD)")
    ap.add_argument("--end",    default=None, help="End date (YYYY or YYYY-MM-DD)")
    args = ap.parse_args()

    SYMBOL = args.symbol
    start_dt = parse_date_arg(args.start) if args.start else None
    end_dt   = parse_date_arg(args.end) if args.end else None

    prices = prices_iterator(SYMBOL, start=start_dt, end=end_dt)

    bo = BackOffice(start_equity)
    with open("metrics-log.txt","w") as metrics_log, \
         open("trade-log.txt","w") as trade_log, \
         open("equity-log.txt","w") as equity_log:

        # Headers
        trade_log.write(f"{'UNITS':>6}  {'TYPE':<5}  {'DATE':<9}  {'PRICE':>10}  {'PNL':>12}\n")
        trade_log.write(f"{'-'*6}  {'-'*5}  {'-'*9}  {'-'*10}  {'-'*12}\n")
        equity_log.write(f"{'DATE':<9}  {'BALANCE':>12}  {'OPEN_PNL':>12}  {'EQUITY':>12}\n")
        equity_log.write(f"{'-'*9}  {'-'*12}  {'-'*12}  {'-'*12}\n")

        # Indicators & state
        ELf = ELs = ATR = None
        TCa = (atrt + 1) / 2
        TCf = (fast + 1) / 2
        TCs = (slow + 1) / 2
        CLa = Decimal('0.00')
        cro = ''

        MA_INIT, MA_FOS, MA_SOF = 0, 1, 2
        state = MA_INIT
        OUT, LONG = 0, 1
        mkt_state = OUT
        NONE, BUY, SELL = 0, 1, 2
        order_state = NONE

        warm, warm_cycles, i = True, 20, 0
        size = 0
        entry_price = Decimal('0.0')
        exit_price  = Decimal('0.0')
        t = None
        bar_count = 0

        for p in prices:
            bar_count += 1
            if i > warm_cycles:
                warm = False
            i += 1

            # p: [YYYYMMDD, Open, High, Low, Close]
            date = _dt.strptime(p[0].strip(), "%Y%m%d")
            op, hi, lo, cl = map(lambda x: Decimal(str(x).strip()), p[1:5])

            # Execute staged orders at bar open with skid
            if order_state == BUY:
                mkt_state = LONG
                order_state = NONE
                entry_price = op + skid * (hi - op)
                t = Trade(size, entry_price)
                bo.open_trade(t)
                trade_log.write(f"{size:6d}  {'ENTRY':<5}  {date:%y-%m-%d}  {entry_price:.3f}  {'':>12}\n")

            elif order_state == SELL:
                mkt_state = OUT
                order_state = NONE
                exit_price = op - skid * (op - lo)
                if t is not None:
                    t.update(exit_price)
                    bo.close_trade(t)
                    trade_log.write(f"{size:6d}  {'EXIT':<5}   {date:%y-%m-%d}  {exit_price:.3f}  {t.pnl:.2f}\n")
                    t = None

            # Mark-to-market on close
            bo.update(cl)
            equity_log.write(f"{date:%y-%m-%d}  {bo.balance:.2f}  {bo.open_pnl:.2f}  {bo.equity:.2f}\n")

            # Update indicators
            if ELf is None: ELf = cl
            if ELs is None: ELs = cl
            if ATR is None:
                ATR = hi - lo
            else:
                tr = max(hi, CLa) - min(lo, CLa)
                ATR += (tr - ATR) / TCa
            CLa = cl

            ELf += (cl - ELf) / TCf
            ELs += (cl - ELs) / TCs

            # Signals
            if ELf > ELs:
                if not warm and state == MA_SOF:
                    order_state = BUY
                    risk = atrm * ATR
                    size = round_size((bo.equity * heat) / risk) if risk > 0 else 0
                state = MA_FOS
                cro = " +"
            elif ELf < ELs:
                if not warm and state == MA_FOS and mkt_state == LONG:
                    order_state = SELL
                state = MA_SOF
                cro = " -"
            else:
                cro = ""

            # Metrics
            metrics_log.write(
                f"{date:%y-%m-%d}-{weekdays[date.weekday()]} Eq={bo.equity.quantize(TWO_PLACES)}  "
                f"OHLC:[ {op.quantize(TWO_PLACES)} {hi.quantize(TWO_PLACES)} "
                f"{lo.quantize(TWO_PLACES)} {cl.quantize(TWO_PLACES)} ] "
                f"slow={ELs.quantize(THREE_PLACES)} fast={ELf.quantize(THREE_PLACES)} "
                f"Atr={ATR.quantize(THREE_PLACES)}{cro}\n"
            )

    print(f"Done ({SYMBOL}). Bars processed: {bar_count}. See trade-log.txt, equity-log.txt, and metrics-log.txt.")

"""
Market Structure Strategy v5 - Clean and Corrected
Fixes: split-adj OHLC, monthly anomaly filter, daily anomaly filter,
       liquidity filter, max hold 20 days, holiday filter, candle filter
"""

import pandas as pd
import numpy as np
import os
import json
import sys
import datetime
import warnings
warnings.filterwarnings('ignore')

DATA_DIR              = r"E:\data\ohlcv\NSE"
DEFAULT_INDEX_CSV     = r"E:\man-machine\datalist\ind_nifty200Momentum30_list.csv"

LOOKBACK_YEARS        = 2
PIVOT_WINDOW          = 2
PIVOT_CONFIRM_SHIFT   = 2

MONTHLY_ANOMALY_PCT   = 0.15
DAILY_ANOMALY_PCT     = 0.20
ANOMALY_BUFFER_BEFORE = 5
ANOMALY_BUFFER_AFTER  = 2

MIN_AVG_VOLUME        = 50000
MAX_ENTRY_CANDLE_PCT  = 2.5
MAX_HOLD_DAYS         = 20
RSI_EXTREME_ENTER     = 85
RSI_EXTREME_EXIT      = 80
RSI_FAST_PERIOD       = 5

NSE_FIXED_HOLIDAYS    = {'01-01', '01-26', '08-15', '10-02'}


def calc_rsi(series, period):
    delta = series.diff()
    gain  = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss  = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs    = gain / loss
    return 100 - (100 / (1 + rs))


def get_pivots(df, window, close_col='Close'):
    highs, lows = [], []
    for i in range(window, len(df) - window):
        curr    = df.loc[i, close_col]
        is_high = all(curr > df.loc[i - j, close_col] and curr > df.loc[i + j, close_col]
                      for j in range(1, window + 1))
        is_low  = all(curr < df.loc[i - j, close_col] and curr < df.loc[i + j, close_col]
                      for j in range(1, window + 1))
        if is_high:
            highs.append({'index': i, 'price': curr})
        if is_low:
            lows.append({'index': i, 'price': curr})
    return highs, lows


def mark_anomaly_rows(df, date_col):
    exclude   = pd.Series(False, index=df.index)
    daily_ret = df['Close'].pct_change().abs()
    anom_idx  = daily_ret[daily_ret > DAILY_ANOMALY_PCT].index.tolist()
    for idx in anom_idx:
        pos   = df.index.get_loc(idx)
        start = max(0, pos - ANOMALY_BUFFER_BEFORE)
        end   = min(len(df), pos + ANOMALY_BUFFER_AFTER + 1)
        exclude.iloc[start:end] = True
    if 'Stock Splits' in df.columns:
        split_idx = df[df['Stock Splits'] != 0].index.tolist()
        for idx in split_idx:
            pos   = df.index.get_loc(idx)
            start = max(0, pos - ANOMALY_BUFFER_BEFORE)
            end   = min(len(df), pos + ANOMALY_BUFFER_AFTER + 1)
            exclude.iloc[start:end] = True
    exclude |= df[date_col].dt.strftime('%m-%d').isin(NSE_FIXED_HOLIDAYS)
    return exclude


def mark_bad_months(df, date_col):
    df = df.copy()
    df['__month']   = df[date_col].dt.to_period('M')
    monthly_ret     = (
        df.groupby('__month')['Close']
        .apply(lambda x: x.iloc[-1] / x.iloc[0] - 1 if len(x) > 1 else 0)
    )
    bad_months = monthly_ret[monthly_ret.abs() > MONTHLY_ANOMALY_PCT].index
    bad_mask   = df['__month'].isin(bad_months)
    bad_mask.index = df.index
    return bad_mask


def test_structure(filepath):
    try:
        df = pd.read_csv(filepath)
    except Exception:
        return 0, 0, 0, 0, []

    date_col = 'Date' if 'Date' in df.columns else df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.sort_values(date_col).reset_index(drop=True)

    cutoff = df[date_col].max() - pd.DateOffset(years=LOOKBACK_YEARS)
    df     = df[df[date_col] >= cutoff].reset_index(drop=True)
    if len(df) < 60:
        return 0, 0, 0, 0, []

    if 'Adj Close' not in df.columns:
        return 0, 0, 0, 0, []

    df['Adj Close'] = pd.to_numeric(df['Adj Close'], errors='coerce')
    df['Close']     = pd.to_numeric(df.get('Close', df['Adj Close']), errors='coerce')
    df['High']      = pd.to_numeric(df.get('High',  df['Adj Close']), errors='coerce')
    df['Low']       = pd.to_numeric(df.get('Low',   df['Adj Close']), errors='coerce')
    df['Volume']    = pd.to_numeric(df.get('Volume', pd.Series(0, index=df.index)), errors='coerce').fillna(0)
    if 'Stock Splits' not in df.columns:
        df['Stock Splits'] = 0.0
    else:
        df['Stock Splits'] = pd.to_numeric(df['Stock Splits'], errors='coerce').fillna(0)

    df.dropna(subset=['Adj Close', 'Close'], inplace=True)
    df.reset_index(drop=True, inplace=True)
    if len(df) < 60:
        return 0, 0, 0, 0, []

    ratio       = df['Adj Close'] / df['Close'].replace(0, np.nan)
    df['Close'] = df['Adj Close']
    df['High']  = df['High'] * ratio
    df['Low']   = df['Low']  * ratio

    df['__exclude_anomaly'] = mark_anomaly_rows(df, date_col)
    df['__exclude_month']   = mark_bad_months(df, date_col)
    df['__skip']            = df['__exclude_anomaly'] | df['__exclude_month']

    df['rsi_fast']   = calc_rsi(df['Close'], RSI_FAST_PERIOD)
    df['vol_sma_20'] = df['Volume'].rolling(20).mean()
    df['candle_pct'] = df['Close'].pct_change() * 100

    highs, lows = get_pivots(df, PIVOT_WINDOW)
    df['pivot_h'] = np.nan
    df['pivot_l'] = np.nan
    for h in highs:
        df.loc[h['index'], 'pivot_h'] = h['price']
    for l in lows:
        df.loc[l['index'], 'pivot_l'] = l['price']

    df['confirmed_h'] = df['pivot_h'].shift(PIVOT_CONFIRM_SHIFT)
    df['confirmed_l'] = df['pivot_l'].shift(PIVOT_CONFIRM_SHIFT)
    df['last_h']      = df['confirmed_h'].ffill()
    df['last_l']      = df['confirmed_l'].ffill()

    trade_records = []
    in_trade      = False
    entry_price   = 0.0
    entry_time    = None
    days_held     = 0
    rsi_ext_hit   = False
    trend_state   = 0
    prev_h        = 0.0
    prev_l        = 0.0

    start_i = max(PIVOT_WINDOW + PIVOT_CONFIRM_SHIFT + 10, 25)

    for i in range(start_i, len(df)):
        curr_close = df.loc[i, 'Close']
        if np.isnan(curr_close):
            continue

        if not np.isnan(df.loc[i - 1, 'pivot_h']):
            ph = df.loc[i - 1, 'pivot_h']
            if ph < prev_h and prev_h != 0:
                trend_state = -1
            prev_h = ph

        if not np.isnan(df.loc[i - 1, 'pivot_l']):
            pl = df.loc[i - 1, 'pivot_l']
            if pl > prev_l and prev_l != 0:
                if df['last_h'].iloc[i] > df['last_h'].iloc[max(0, i - 5)]:
                    trend_state = 1
            elif pl < prev_l and prev_l != 0:
                trend_state = -1
            prev_l = pl

        if in_trade:
            days_held  += 1
            curr_rsi    = df.loc[i, 'rsi_fast']
            if not np.isnan(curr_rsi) and curr_rsi > RSI_EXTREME_ENTER:
                rsi_ext_hit = True

            rsi_exit       = rsi_ext_hit and (not np.isnan(curr_rsi)) and (curr_rsi < RSI_EXTREME_EXIT)
            structure_exit = (not np.isnan(df.loc[i, 'last_l'])) and (curr_close < df.loc[i, 'last_l'])
            trend_exit     = (trend_state == -1)
            max_hold_exit  = (days_held >= MAX_HOLD_DAYS)

            if rsi_exit or structure_exit or trend_exit or max_hold_exit:
                profit = (curr_close / entry_price) - 1
                if max_hold_exit and not (rsi_exit or structure_exit or trend_exit):
                    reason = 'max_hold'
                elif rsi_exit:
                    reason = 'rsi_exhaust'
                elif structure_exit:
                    reason = 'structure_violation'
                else:
                    reason = 'trend_break'
                trade_records.append({
                    'entry_time':  entry_time,
                    'entry_price': round(entry_price, 4),
                    'exit_time':   df.loc[i, date_col].strftime('%Y-%m-%d'),
                    'exit_price':  round(curr_close, 4),
                    'profit':      profit,
                    'exit_reason': reason,
                    'days_held':   days_held
                })
                in_trade    = False
                rsi_ext_hit = False
        else:
            if df.loc[i, '__skip']:
                continue
            vol_ok = (not np.isnan(df.loc[i, 'vol_sma_20'])) and df.loc[i, 'vol_sma_20'] >= MIN_AVG_VOLUME
            if not vol_ok:
                continue
            if abs(df.loc[i, 'candle_pct']) > MAX_ENTRY_CANDLE_PCT:
                continue
            last_h_val = df.loc[i, 'last_h']
            if np.isnan(last_h_val) or last_h_val == 0:
                continue
            is_crossover = df.loc[i - 1, 'Close'] <= last_h_val
            if trend_state == 1 and curr_close > last_h_val and is_crossover:
                in_trade    = True
                entry_price = curr_close
                entry_time  = df.loc[i, date_col].strftime('%Y-%m-%d')
                days_held   = 0
                rsi_ext_hit = False

    if not trade_records:
        return 0, 0, 0, 0, []

    profits  = np.array([t['profit'] for t in trade_records])
    wins     = profits[profits > 0]
    win_rate = (len(wins) / len(profits)) * 100
    avg_ret  = profits.mean() * 100
    return len(trade_records), win_rate, avg_ret, 0, trade_records


if __name__ == '__main__':
    index_csv = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INDEX_CSV
    try:
        idx_df  = pd.read_csv(index_csv)
        sym_col = [c for c in idx_df.columns if 'Symbol' in c][0]
        symbols = idx_df[sym_col].dropna().tolist()
        stocks  = [str(s).strip() + '.csv' for s in symbols]
    except Exception as e:
        print(f"Error loading index CSV: {e}")
        sys.exit(1)

    stocks    = [s for s in stocks if os.path.exists(os.path.join(DATA_DIR, s))]
    list_name = os.path.basename(index_csv).replace('.csv', '')

    print(f"\nMarket Structure v5 - Clean Run")
    print(f"Universe : {list_name} ({len(stocks)} stocks)")
    print(f"Period   : Last {LOOKBACK_YEARS} years per stock")
    print(f"Filters  : monthly>{MONTHLY_ANOMALY_PCT*100:.0f}% | daily>{DAILY_ANOMALY_PCT*100:.0f}% | "
          f"vol>{MIN_AVG_VOLUME:,} | maxhold={MAX_HOLD_DAYS}d | candle<{MAX_ENTRY_CANDLE_PCT}%\n")

    total_trades = 0
    total_wins   = 0
    sum_rets     = 0.0
    all_records  = {}
    all_wins_l   = []
    all_loss_l   = []
    skipped      = 0

    for s in stocks:
        fp         = os.path.join(DATA_DIR, s)
        stock_name = s.replace('.csv', '')
        trades, wr, ret, _, records = test_structure(fp)
        if trades == 0:
            skipped += 1
            continue
        all_records[stock_name] = records
        total_trades += trades
        total_wins   += int(trades * wr / 100)
        sum_rets     += trades * ret
        for r in records:
            (all_wins_l if r['profit'] > 0 else all_loss_l).append(r)

    print('=' * 65)
    print(f"RESULTS  {list_name}  (last {LOOKBACK_YEARS}y, v5 clean)")
    print('=' * 65)
    if total_trades == 0:
        print("No trades triggered.")
    else:
        wr_overall  = (total_wins / total_trades) * 100
        avg_overall = sum_rets / total_trades
        avg_win     = np.mean([r['profit'] for r in all_wins_l]) * 100 if all_wins_l else 0
        avg_loss    = np.mean([r['profit'] for r in all_loss_l]) * 100 if all_loss_l else 0
        rr_ratio    = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        avg_days_w  = np.mean([r['days_held'] for r in all_wins_l]) if all_wins_l else 0
        avg_days_l  = np.mean([r['days_held'] for r in all_loss_l]) if all_loss_l else 0

        print(f"Stocks traded      : {len(all_records)}  (no-trade: {skipped})")
        print(f"Total trades       : {total_trades}")
        print(f"Win rate           : {wr_overall:.2f}%")
        print(f"Avg return/trade   : {avg_overall:.3f}%")
        print(f"Avg win            : +{avg_win:.2f}%   avg days: {avg_days_w:.1f}")
        print(f"Avg loss           : {avg_loss:.2f}%   avg days: {avg_days_l:.1f}")
        print(f"Reward/Risk        : {rr_ratio:.2f}x")

        all_flat = all_wins_l + all_loss_l
        print("\nBy exit reason:")
        for reason in ['rsi_exhaust', 'structure_violation', 'trend_break', 'max_hold']:
            g = [r for r in all_flat if r['exit_reason'] == reason]
            if g:
                wr_r = sum(1 for r in g if r['profit'] > 0) / len(g) * 100
                av_r = np.mean([r['profit'] for r in g]) * 100
                print(f"  {reason:<22}: {len(g):>4} trades | WR {wr_r:.1f}% | avg {av_r:+.2f}%")

        profits = [r['profit'] * 100 for r in all_flat]
        print("\nProfit distribution:")
        for label, lo, hi in [('<-10%',-999,-10),('-10 to -5%',-10,-5),('-5 to 0%',-5,0),
                               ('0 to 3%',0,3),('3 to 8%',3,8),('8 to 15%',8,15),
                               ('15 to 30%',15,30),('>30%',30,9999)]:
            n = sum(1 for p in profits if lo < p <= hi)
            print(f"  {label:<14}: {n:>4} ({n/len(profits)*100:.1f}%)")

        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        out_path  = fr"E:\github\ohlcv\strategies\reports\ms_v5_{list_name}_last{LOOKBACK_YEARS}y_{timestamp}.json"
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        bundle = {
            'strategy_name':   f'Market Structure v5 (clean) - {list_name} last {LOOKBACK_YEARS}y',
            'run_timestamp':   timestamp,
            'config': {
                'lookback_years': LOOKBACK_YEARS,
                'monthly_anomaly_pct': MONTHLY_ANOMALY_PCT,
                'daily_anomaly_pct': DAILY_ANOMALY_PCT,
                'min_avg_volume': MIN_AVG_VOLUME,
                'max_hold_days': MAX_HOLD_DAYS,
            },
            'results_summary': {
                'total_stocks':       len(all_records),
                'total_trades':       total_trades,
                'win_rate':           round(wr_overall, 2),
                'avg_return_pct':     round(avg_overall, 3),
                'avg_win_pct':        round(avg_win, 3),
                'avg_loss_pct':       round(avg_loss, 3),
                'rr_ratio':           round(rr_ratio, 2),
                'avg_days_held_win':  round(avg_days_w, 1),
                'avg_days_held_loss': round(avg_days_l, 1),
            },
            'trade_log': all_records
        }
        with open(out_path, 'w') as f:
            json.dump(bundle, f, indent=2)
        print(f"\nSaved: {out_path}")

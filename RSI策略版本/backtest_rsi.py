#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RSI Mean-Reversion Backtester
-----------------------------
策略逻辑（长/空仓）
- RSI < lower（默认30）：次日开仓做多（或维持多头）
- RSI > upper（默认70）：次日清仓（或维持空仓/空仓）
- 其余情况：维持上一日仓位

参数：period=14, lower=30, upper=70
注意：该示例为教学用途，不构成投资建议。

用法：
    python backtest_rsi.py --csv data/sample_prices.csv --period 14 --lower 30 --upper 70 --fee 0.001 --slippage 0.0005
"""
import argparse
from dataclasses import dataclass
from typing import Optional
import numpy as np
import pandas as pd

TRADING_DAYS = 252

@dataclass
class Metrics:
    total_return: float
    annual_return: float
    sharpe: float
    max_drawdown: float
    win_rate: float
    trades: int

def read_prices(csv_path: Optional[str], n_days: int = 756, seed: int = 11) -> pd.DataFrame:
    if csv_path:
        df = pd.read_csv(csv_path, parse_dates=['date'])
        if 'close' not in df.columns:
            raise ValueError("CSV 必须包含列 'close'")
        return df.sort_values('date').reset_index(drop=True)
    # 生成几何布朗运动数据
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n_days)
    mu = 0.08 / TRADING_DAYS
    sigma = 0.2 / np.sqrt(TRADING_DAYS)
    rets = rng.normal(mu, sigma, size=len(dates))
    price = 100 * (1 + pd.Series(rets, index=dates)).cumprod()
    return pd.DataFrame({'date': dates, 'close': price.round(2)})

def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder's RSI（使用EMA近似平滑）"""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    # Wilder 平滑：alpha = 1/period
    avg_gain = gain.ewm(alpha=1/period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, adjust=False).mean()
    rs = avg_gain / (avg_loss.replace(0, np.nan))
    rsi_val = 100 - (100 / (1 + rs))
    return rsi_val.fillna(50)  # 起始值设为中性

def position_from_rsi(rsi_ser: pd.Series, lower: float, upper: float) -> pd.Series:
    """根据 RSI 生成仓位：1=多头，0=空仓（或现金）"""
    pos = pd.Series(index=rsi_ser.index, dtype=float)
    pos.iloc[0] = 0.0
    for i in range(1, len(rsi_ser)):
        prev = pos.iloc[i-1]
        if rsi_ser.iloc[i-1] < lower:
            pos.iloc[i] = 1.0
        elif rsi_ser.iloc[i-1] > upper:
            pos.iloc[i] = 0.0
        else:
            pos.iloc[i] = prev
    return pos

def compute_metrics(close: pd.Series, position: pd.Series, fee: float, slippage: float) -> Metrics:
    ret = close.pct_change().fillna(0.0)
    strat_ret = ret * position
    turnover = position.diff().abs().fillna(0.0)
    costs = turnover * (fee + slippage)
    net_ret = strat_ret - costs

    total_return = (1 + net_ret).prod() - 1
    ann_return = (1 + total_return) ** (TRADING_DAYS / max(len(net_ret), 1)) - 1
    sharpe = 0.0
    if net_ret.std(ddof=0) > 1e-12:
        sharpe = (net_ret.mean() / net_ret.std(ddof=0)) * np.sqrt(TRADING_DAYS)

    equity = (1 + net_ret).cumprod()
    peak = equity.cummax()
    drawdown = (equity / peak - 1).fillna(0.0)
    max_dd = float(drawdown.min())

    trades = int(turnover.sum())
    active = net_ret[position.shift(1).fillna(0) > 0]
    win_rate = float((active > 0).mean()) if len(active) else 0.0

    return Metrics(total_return, ann_return, sharpe, max_dd, win_rate, trades)

def main():
    p = argparse.ArgumentParser(description="RSI 反转策略回测")
    p.add_argument("--csv", type=str, default=None, help="历史数据CSV路径（列含：date, close）。缺省则用随机数据")
    p.add_argument("--period", type=int, default=14, help="RSI周期（默认14）")
    p.add_argument("--lower", type=float, default=30, help="超卖阈值（默认30）")
    p.add_argument("--upper", type=float, default=70, help="超买阈值（默认70）")
    p.add_argument("--fee", type=float, default=0.001, help="单边手续费（默认0.001）")
    p.add_argument("--slippage", type=float, default=0.0005, help="滑点（默认0.0005）")
    args = p.parse_args()

    df = read_prices(args.csv)
    r = rsi(df['close'], args.period)
    df['rsi'] = r
    df['position'] = position_from_rsi(r, args.lower, args.upper)

    m = compute_metrics(df['close'], df['position'], args.fee, args.slippage)

    print("===== 回测结果（RSI 反转）=====")
    print(f"样本区间：{df['date'].min().date()} ~ {df['date'].max().date()}  （{len(df)} 交易日）")
    print(f"参数：period={args.period}, lower={args.lower}, upper={args.upper}, fee={args.fee}, slippage={args.slippage}")
    print(f"累计收益：{m.total_return:.2%}")
    print(f"年化收益：{m.annual_return:.2%}")
    print(f"夏普比率：{m.sharpe:.2f}")
    print(f"最大回撤：{m.max_drawdown:.2%}")
    print(f"交易次数：{m.trades}")
    print(f"胜率：{m.win_rate:.2%}")
    print("\n提示：以上仅为教学示例，不构成任何投资建议。")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple Secondary Market Trading Backtester
------------------------------------------
特性：
- 读入CSV（列：date, close），或自动生成随机价格序列
- 简易“均线金叉/死叉”策略（短均线上穿长均线做多；否则空仓）
- 交易成本/滑点模拟
- 输出常用绩效指标（累计收益、年化、夏普、最大回撤）

用法：
    python backtest.py --csv data/sample_prices.csv --short 5 --long 20 --fee 0.001 --slippage 0.0005

CSV格式：
    date,close
    2023-01-02,100.12
    2023-01-03,100.89
    ...

授权：MIT
"""
import argparse
import sys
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

def read_prices(csv_path: Optional[str], n_days: int = 756, seed: int = 7) -> pd.DataFrame:
    if csv_path:
        df = pd.read_csv(csv_path, parse_dates=['date'])
        if 'close' not in df.columns:
            raise ValueError("CSV 必须包含列 'close'")
        return df.sort_values('date').reset_index(drop=True)
    # Fallback: 生成几何布朗运动的示例数据
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n_days)
    mu = 0.08 / TRADING_DAYS
    sigma = 0.2 / np.sqrt(TRADING_DAYS)
    rets = rng.normal(mu, sigma, size=len(dates))
    price = 100 * (1 + pd.Series(rets, index=dates)).cumprod()
    return pd.DataFrame({'date': dates, 'close': price.round(2)})

def moving_average_crossover(close: pd.Series, short: int = 5, long: int = 20) -> pd.Series:
    if short >= long:
        raise ValueError("--short 必须小于 --long")
    ma_s = close.rolling(short).mean()
    ma_l = close.rolling(long).mean()
    signal = (ma_s > ma_l).astype(int)  # 1=持有，0=空仓
    # 为了避免未来函数：滞后一日执行
    return signal.shift(1).fillna(0)

def compute_metrics(close: pd.Series, position: pd.Series, fee: float, slippage: float) -> Metrics:
    # 日收益
    ret = close.pct_change().fillna(0.0)
    strat_ret = ret * position  # 用昨日仓位乘今日涨跌
    # 成本：换手时扣（买入或卖出都算一次，合计为|Δposition|）
    turnover = position.diff().abs().fillna(0.0)
    costs = turnover * (fee + slippage)
    net_ret = strat_ret - costs

    # 绩效
    total_return = (1 + net_ret).prod() - 1
    ann_return = (1 + total_return) ** (TRADING_DAYS / max(len(net_ret), 1)) - 1
    sharpe = 0.0
    if net_ret.std(ddof=0) > 1e-12:
        sharpe = (net_ret.mean() / net_ret.std(ddof=0)) * np.sqrt(TRADING_DAYS)

    equity = (1 + net_ret).cumprod()
    peak = equity.cummax()
    drawdown = (equity / peak - 1).fillna(0.0)
    max_dd = drawdown.min()

    # 交易统计（信号变化的次数）
    trades = int(turnover.sum())
    # 粗略胜率：仅计算有持仓的日收益>0的比例
    active = net_ret[position.shift(1).fillna(0) > 0]
    win_rate = float((active > 0).mean()) if len(active) else 0.0

    return Metrics(total_return, ann_return, sharpe, float(max_dd), win_rate, trades)

def main():
    p = argparse.ArgumentParser(description="简单二级市场交易回测（均线交叉）")
    p.add_argument("--csv", type=str, default=None, help="历史数据CSV路径（列含：date, close）。缺省则用随机数据")
    p.add_argument("--short", type=int, default=5, help="短均线窗口（默认：5）")
    p.add_argument("--long", type=int, default=20, help="长均线窗口（默认：20）")
    p.add_argument("--fee", type=float, default=0.001, help="单边手续费（默认：0.001=万一）")
    p.add_argument("--slippage", type=float, default=0.0005, help="滑点假设（默认：0.0005）")
    args = p.parse_args()

    try:
        df = read_prices(args.csv)
    except Exception as e:
        print(f"读取数据失败：{e}", file=sys.stderr); sys.exit(1)

    df = df.copy()
    df['position'] = moving_average_crossover(df['close'], args.short, args.long)
    m = compute_metrics(df['close'], df['position'], args.fee, args.slippage)

    # 输出摘要
    print("===== 回测结果（均线交叉）=====")
    print(f"样本区间：{df['date'].min().date()} ~ {df['date'].max().date()}  （{len(df)} 交易日）")
    print(f"参数：short={args.short}, long={args.long}, fee={args.fee}, slippage={args.slippage}")
    print(f"累计收益：{m.total_return:.2%}")
    print(f"年化收益：{m.annual_return:.2%}")
    print(f"夏普比率：{m.sharpe:.2f}")
    print(f"最大回撤：{m.max_drawdown:.2%}")
    print(f"交易次数：{m.trades}")
    print(f"胜率：{m.win_rate:.2%}")
    print("\n提示：以上仅为教学示例，不构成任何投资建议。")

if __name__ == "__main__":
    main()

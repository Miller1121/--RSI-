# secondary-trading-sim

一个**超简洁**的二级市场交易回测小脚本，用于演示最常见的“均线金叉/死叉”策略。适合放在 GitHub 作为学习示例或个人练手项目。

> 免责声明：本项目仅用于教学展示，不构成任何投资建议。作者与贡献者对使用本项目造成的任何损失不承担责任。

## 功能
- 读取 CSV（`date, close`）或自动生成随机价格数据
- 均线交叉策略（短均线上穿长均线持有，反之空仓）
- 简易成本模型：手续费 + 滑点
- 输出核心绩效：累计/年化收益、夏普、最大回撤、交易次数、胜率

## 快速开始
```bash
pip install -r requirements.txt

# 使用项目自带示例数据
python backtest.py --csv data/sample_prices.csv --short 5 --long 20 --fee 0.001 --slippage 0.0005

# 或者不传CSV，自动生成随机数据
python backtest.py
```

## CSV格式
```csv
date,close
2024-01-02,100.12
2024-01-03,100.89
...
```

## 参数说明
- `--short`：短均线窗口（默认 5）
- `--long`：长均线窗口（默认 20，且需大于 short）
- `--fee`：单边手续费比例（默认 0.001）
- `--slippage`：滑点比例（默认 0.0005）

## 结果样例
![](https://dummyimage.com/800x240/efefef/333&text=Run+the+script+to+see+metrics)

## 目录结构
```
secondary-trading-sim/
├── backtest.py
├── data/
│   └── sample_prices.csv
├── requirements.txt
├── LICENSE
└── README.md
```

## 许可证
本项目采用 MIT License。

## 新增：RSI 反转策略

运行：
```bash
python backtest_rsi.py --csv data/sample_prices.csv --period 14 --lower 30 --upper 70 --fee 0.001 --slippage 0.0005
```
策略逻辑：
- RSI < lower（默认30）→ 次日做多/持有多头
- RSI > upper（默认70）→ 次日空仓
- 其他情况维持上一日仓位

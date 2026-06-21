"""Task001 回归测试 —— 多 ETF 验证

验证 4 只 ETF 的数据解析正确性。
所有校验均为通用规则，不依赖硬编码价格区间。
用法: python test_regression.py
"""
import sys
sys.path.insert(0, ".")

import io
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    except AttributeError:
        pass

from collector.etf_collector import get_etf_quote

TEST_CODES = [
    "512930",   # AIETF
    "510300",   # 沪深300ETF
    "159915",   # 创业板ETF
    "588000",   # 科创50ETF
]

passed = 0
failed = 0
errors = 0

print("=" * 60)
print("  Task001 回归测试 -- 多 ETF 验证")
print("=" * 60)

for code in TEST_CODES:
    print()
    print("-" * 60)
    print(f"  [{code}]")
    print("-" * 60)

    quote = get_etf_quote(code)

    if quote is None:
        print(f"  [ERROR] 获取失败，请检查网络连接")
        errors += 1
        continue

    print(f"  名称:       {quote.name}")
    print(f"  时间:       {quote.timestamp}")
    print(f"  数据源:     {quote.source}")
    print(f"  最新价:     {quote.current_price:.3f}")
    print(f"  涨跌幅:     {quote.change_percent:+.2f}%")
    print(f"  涨跌额:     {quote.change:+.3f}")
    print(f"  开盘:       {quote.open_price:.3f}")
    print(f"  最高:       {quote.high_price:.3f}")
    print(f"  最低:       {quote.low_price:.3f}")
    print(f"  昨收:       {quote.prev_close:.3f}")
    print(f"  成交量:     {quote.volume:,}")

    checks = []

    # 通用校验 1: 最新价 > 0
    if quote.current_price > 0:
        checks.append(f"[OK] 最新价 > 0 ({quote.current_price:.3f})")
    else:
        checks.append(f"[FAIL] 最新价 > 0 (实际={quote.current_price:.3f})")

    # 通用校验 2: 昨收 > 0
    if quote.prev_close > 0:
        checks.append(f"[OK] 昨收 > 0 ({quote.prev_close:.3f})")
    else:
        checks.append(f"[FAIL] 昨收 > 0 (实际={quote.prev_close:.3f})")

    # 通用校验 3: 开盘 > 0
    if quote.open_price > 0:
        checks.append(f"[OK] 开盘 > 0 ({quote.open_price:.3f})")
    else:
        checks.append(f"[FAIL] 开盘 > 0 (实际={quote.open_price:.3f})")

    # 通用校验 4: 最低 <= 最新 <= 最高
    if quote.high_price == 0 and quote.low_price == 0:
        checks.append("[OK] 高低价范围 (停牌/未开盘)")
    elif quote.low_price <= quote.current_price <= quote.high_price:
        checks.append(f"[OK] 高低价范围 ({quote.low_price:.3f} <= {quote.current_price:.3f} <= {quote.high_price:.3f})")
    else:
        checks.append(f"[FAIL] 高低价范围 (低={quote.low_price:.3f} 现={quote.current_price:.3f} 高={quote.high_price:.3f})")

    # 通用校验 5: 成交量 > 0
    if quote.volume > 0:
        checks.append(f"[OK] 成交量 > 0 ({quote.volume:,})")
    else:
        checks.append(f"[FAIL] 成交量 > 0 (实际={quote.volume})")

    # 通用校验 6: 名称非空
    if quote.name.strip():
        checks.append(f"[OK] 名称非空 ({quote.name})")
    else:
        checks.append("[FAIL] 名称非空")

    # 通用校验 7: 涨跌幅交叉验证
    if quote.prev_close > 0:
        expected_pct = (quote.current_price - quote.prev_close) / quote.prev_close * 100
        diff = abs(expected_pct - quote.change_percent)
        if diff < 0.5:
            checks.append(f"[OK] 涨跌幅交叉验证 (API={quote.change_percent:.2f}% 计算={expected_pct:.3f}% diff={diff:.4f}%)")
        else:
            checks.append(f"[FAIL] 涨跌幅交叉验证 (API={quote.change_percent:.2f}% 计算={expected_pct:.3f}% diff={diff:.4f}%)")

    # 通用校验 8: 时间有效（格式 YYYY-MM-DD HH:MM:SS）
    ts = quote.timestamp
    parts = ts.split(" ")
    if len(parts) == 2 and len(parts[0]) == 10 and len(parts[1]) == 8:
        checks.append(f"[OK] 时间有效 ({ts})")
    else:
        checks.append(f"[FAIL] 时间有效 (实际={ts})")

    # 通用校验 9: ETFQuote.is_valid() 内置校验
    if quote.is_valid():
        checks.append("[OK] data校验 (ETFQuote.is_valid)")
    else:
        checks.append("[FAIL] data校验 (ETFQuote.is_valid)")

    for c in checks:
        print(f"  {c}")

    all_ok = all("FAIL" not in c for c in checks)

    if all_ok:
        print(f"  --> PASS")
        passed += 1
    else:
        print(f"  --> FAIL")
        failed += 1

print()
print("=" * 60)
total = passed + failed + errors
print(f"  结果: {passed}/{total} PASS, {failed}/{total} FAIL, {errors}/{total} ERROR")
print("=" * 60)

if failed > 0 or errors > 0:
    sys.exit(1)

"""ETF 行情采集验证脚本

用于验证数据采集模块的正确性。
当接口字段发生变化时可快速发现问题。

用法：
    python validate.py          # 验证 512930
    python validate.py 159919   # 验证指定代码
"""

import sys
from collector.etf_collector import get_etf_quote, get_provider


def validate(code: str) -> bool:
    """验证指定 ETF 的数据采集是否正确。"""
    provider = get_provider()
    print(f"\n数据源：{provider.name}")
    print(f"ETF 代码：{code}")
    print("-" * 40)

    quote = get_etf_quote(code)

    if quote is None:
        print("❌ 获取数据失败")
        return False

    # 输出关键数据
    print(f"  名称：{quote.name}")
    print(f"  代码：{quote.code}")
    print(f"  时间：{quote.timestamp}")
    print(f"  最新价：{quote.current_price:.3f}")
    print(f"  涨跌幅：{quote.change_percent:+.2f}%")
    print(f"  涨跌额：{quote.change:+.3f}")
    print(f"  昨收：{quote.prev_close:.3f}")
    print(f"  开盘：{quote.open_price:.3f}")
    print(f"  最高：{quote.high_price:.3f}")
    print(f"  最低：{quote.low_price:.3f}")
    print(f"  成交量：{quote.volume:,} 手")

    # 执行校验
    valid = quote.is_valid()

    if valid:
        print("\n✅ 数据校验通过 —— 价格、涨跌幅、时间均合理")
        print(f"   价格范围检查：{quote.low_price:.3f} ≤ {quote.current_price:.3f} ≤ {quote.high_price:.3f}")
        if quote.prev_close > 0:
            expected = (quote.current_price - quote.prev_close) / quote.prev_close * 100
            print(f"   涨跌幅交叉验证：接口={quote.change_percent:.2f}%  预期={expected:.2f}%  偏差={abs(expected - quote.change_percent):.4f}%")
        return True
    else:
        print("\n❌ 数据校验未通过！请检查接口字段是否发生变化。")
        return False


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "512930"
    success = validate(target)
    sys.exit(0 if success else 1)

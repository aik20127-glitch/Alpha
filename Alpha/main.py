"""Alpha —— AI 投资分析系统

ETF 行情采集入口模块。
"""
import sys
from collector.etf_collector import get_etf_quote, get_provider


def display_quote(code: str) -> None:
    """获取并格式化输出 ETF 行情信息，包含数据验证。"""
    provider = get_provider()

    print(f"\n{'=' * 50}")
    print(f"  Alpha ETF 行情查询")
    print(f"  数据源：{provider.name}")
    print(f"{'=' * 50}")

    quote = get_etf_quote(code)

    if quote is None:
        print(f"\n  获取 ETF {code} 行情失败，请检查网络或代码是否正确。\n")
        sys.exit(1)

    # ---- 行情数据输出 ----
    change_sign = "+" if quote.change_percent >= 0 else ""
    change_str = f"{change_sign}{quote.change_percent:.2f}%"

    print(f"  ETF 名称      {quote.name}")
    print(f"  ETF 代码      {quote.code}")
    print(f"  行情时间      {quote.timestamp}")
    print(f"  {'─' * 40}")
    print(f"  最新价格      {quote.current_price:.3f} 元")
    print(f"  涨跌幅        {change_str}")
    print(f"  涨跌额        {quote.change:+.3f}")
    print(f"  {'─' * 40}")
    print(f"  昨收          {quote.prev_close:.3f} 元" if quote.prev_close > 0 else "  昨收          N/A")
    print(f"  开盘价        {quote.open_price:.3f} 元")
    print(f"  最高价        {quote.high_price:.3f} 元")
    print(f"  最低价        {quote.low_price:.3f} 元")
    print(f"  成交量        {quote.volume:,} 手")
    print(f"  {'─' * 40}")

    # ---- 数据验证 ----
    valid = quote.is_valid()
    status = "✓ 通过" if valid else "✗ 未通过"
    print(f"  数据校验      {status}")

    if not valid:
        print(f"\n  ⚠ 数据合理性校验未通过，可能原因：")
        if quote.prev_close > 0:
            expected_pct = (quote.current_price - quote.prev_close) / quote.prev_close * 100
            print(f"    涨跌幅预期 {expected_pct:.2f}%，接口返回 {quote.change_percent:.2f}%")
        if quote.low_price > 0 and quote.current_price < quote.low_price:
            print(f"    最新价 {quote.current_price} < 最低价 {quote.low_price}")
        if quote.high_price > 0 and quote.current_price > quote.high_price:
            print(f"    最新价 {quote.current_price} > 最高价 {quote.high_price}")

    print(f"{'=' * 50}\n")


def main() -> None:
    """程序主入口。"""
    display_quote("512930")


if __name__ == "__main__":
    main()

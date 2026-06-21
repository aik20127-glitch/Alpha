"""东方财富 ETF 行情 Provider

数据来源：https://push2.eastmoney.com/api/qt/stock/get

字段依据（通过 2026-06-21 实际 API 返回值与东方财富网页 512930 行情逐字段对比验证）：

===== 价格类（API 返回"厘"单位，即 1/1000 元，需 ÷1000）=====
f43: 最新价        f44: 最高价         f45: 最低价
f46: 今开          f60: 昨收

===== 涨跌类 =====
f169: 涨跌额（API 返回厘单位，需 ÷1000 转为元）
f170: 涨跌幅（API 返回 % × 100，如 504 表示 5.04%，需 ÷100）

===== 成交类 =====
f48: 成交量（手，无需转换）

===== 标识类 =====
f57: 代码          f58: 名称

===== 时间类 =====
f86: 时间字符串（HH:MM:SS）  f124: Unix 时间戳（秒，无需转换）

===== 验证记录 =====
日期：2026-06-21  ETF：512930（AIETF）
API 返回：f43=750, f60=714, f169=36, f170=504
网页显示：0.750元, 0.714元, 0.036元, 5.04%
结论：价格 ÷1000, 涨跌幅 ÷100
"""

import json
import urllib.request
import urllib.error
from datetime import datetime
from typing import Optional

from ..base import QuoteProvider, ETFQuote


# API 基础 URL
EASTMONEY_QUOTE_URL = "https://push2.eastmoney.com/api/qt/stock/get"

# push2 API 价格字段为交易所内部"厘"单位（1/1000 元）
_PRICE_SCALE = 1000

# f170 涨跌幅为百分比值 × 100 的整数表示（如 504 → 5.04%）
_CHANGE_PCT_SCALE = 100

# 请求字段列表（按功能分组，便于维护）
QUOTE_FIELDS = (
    # 标识
    "f57,f58,"
    # 价格（厘）
    "f43,f44,f45,f46,f60,"
    # 涨跌
    "f169,f170,"
    # 成交
    "f48,"
    # 时间
    "f86,f124"
)

# 网络请求超时（秒）
REQUEST_TIMEOUT = 10


class EastMoneyProvider(QuoteProvider):
    """东方财富行情数据源。

    通过 push2.eastmoney.com 公开接口获取 A 股 ETF 实时行情。
    自动处理价格单位转换（厘 → 元）和涨跌幅缩放。

    需要网络访问。
    """

    @property
    def name(self) -> str:
        return "eastmoney"

    def market_id(self, code: str) -> str:
        """转换为东方财富 secid 格式。

        上交所 → 1.{code}  深交所 → 0.{code}
        """
        if code.startswith("5"):
            return f"1.{code}"
        elif code.startswith("1"):
            return f"0.{code}"
        return f"1.{code}"  # 默认上交所

    def fetch(self, code: str) -> Optional[ETFQuote]:
        """通过东方财富 API 获取 ETF 行情。"""
        secid = self.market_id(code)
        url = self._build_url(secid)
        raw = self._http_get(url)

        if raw is None:
            return None

        return self._parse(raw, code)

    # ---- 内部方法 ----

    def _build_url(self, secid: str) -> str:
        """构建完整请求 URL（含缓存破坏参数）。"""
        params = urllib.parse.urlencode({
            "secid": secid,
            "fields": QUOTE_FIELDS,
            "_": str(int(datetime.now().timestamp() * 1000)),
        })
        return f"{EASTMONEY_QUOTE_URL}?{params}"

    def _http_get(self, url: str) -> Optional[dict]:
        """执行 HTTP GET 并解析 JSON。

        网络异常时打印清晰错误信息并返回 None。
        """
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36"
                    ),
                    "Referer": "https://quote.eastmoney.com/",
                },
            )
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
                return json.loads(resp.read().decode("utf-8"))

        except urllib.error.URLError as exc:
            print(f"[{self.name}] 网络请求失败：{exc.reason}")
            return None
        except json.JSONDecodeError as exc:
            print(f"[{self.name}] 响应 JSON 解析失败：{exc}")
            return None
        except Exception as exc:
            print(f"[{self.name}] 未知错误：{exc}")
            return None

    def _parse(self, data: dict, code: str) -> Optional[ETFQuote]:
        """解析东方财富 API 响应为 ETFQuote。

        push2 API 返回价格单位为"厘"（1/1000 元），需除以 _PRICE_SCALE。
        f170 涨跌幅为百分比 × 100，需除以 _CHANGE_PCT_SCALE。
        """
        try:
            d = data.get("data")
            if d is None:
                print(f"[{self.name}] 未查询到代码 {code} 的行情数据")
                return None

            # ---- 价格解析 ----
            # push2 API 返回的是交易所内部单位"厘"（1/1000 元）
            # 验证依据：2026-06-21 512930 API f43=750 → 网页 0.750 元
            price = self._safe_float(d.get("f43")) / _PRICE_SCALE
            prev_close = self._safe_float(d.get("f60")) / _PRICE_SCALE
            open_price = self._safe_float(d.get("f46")) / _PRICE_SCALE
            high = self._safe_float(d.get("f44")) / _PRICE_SCALE
            low = self._safe_float(d.get("f45")) / _PRICE_SCALE

            # f169 涨跌额：同价格单位（厘）
            change = self._safe_float(d.get("f169")) / _PRICE_SCALE

            # f170 涨跌幅：百分比 × 100（如 504 → 5.04%）
            change_pct = self._safe_float(d.get("f170")) / _CHANGE_PCT_SCALE

            # f48 成交量：手，无需转换
            volume = self._safe_int(d.get("f48"))

            # ---- 时间解析 ----
            timestamp = self._parse_timestamp(d)

            return ETFQuote(
                code=str(d.get("f57", code)),
                name=str(d.get("f58", "")),
                current_price=round(price, 3),
                change=round(change, 3),
                change_percent=round(change_pct, 2),
                open_price=round(open_price, 3),
                high_price=round(high, 3),
                low_price=round(low, 3),
                volume=volume,
                prev_close=round(prev_close, 3),
                timestamp=timestamp,
                source=self.name,
            )

        except (ValueError, TypeError, KeyError) as exc:
            print(f"[{self.name}] 数据结构异常：{exc}")
            return None

    def _parse_timestamp(self, d: dict) -> str:
        """从 API 返回数据中提取行情时间。

        优先级：f124（Unix 秒时间戳） > f86（HH:MM:SS） > 系统当前时间
        """
        # 方案 A：f124 Unix 秒时间戳
        ts = d.get("f124")
        if ts and isinstance(ts, (int, float)) and ts > 0:
            try:
                return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
            except (OSError, ValueError):
                pass

        # 方案 B：f86 时间字符串（如 "15:00:02"）+ 当日日期
        time_str = d.get("f86")
        if time_str and isinstance(time_str, str) and ":" in time_str:
            today = datetime.now().strftime("%Y-%m-%d")
            return f"{today} {time_str}"

        # 方案 C：回退
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

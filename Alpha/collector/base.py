"""数据采集抽象层

定义统一的行情数据结构和 Provider 抽象接口。
所有具体数据源（东方财富、新浪、腾讯等）均实现 QuoteProvider。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


# ---------- 统一数据结构 ----------

@dataclass
class ETFQuote:
    """ETF 行情数据结构（与数据源无关）

    所有 Provider 必须返回此结构的实例。
    """
    code: str              # ETF 代码，如 "512930"
    name: str              # ETF 名称，如 "AIETF"
    current_price: float   # 最新价格（元）
    change: float          # 涨跌额（元）
    change_percent: float  # 涨跌幅（%），如 2.15 表示 +2.15%
    open_price: float      # 开盘价（元）
    high_price: float      # 最高价（元）
    low_price: float       # 最低价（元）
    volume: int            # 成交量（手）
    prev_close: float      # 昨日收盘价（元），用于交叉验证
    timestamp: str         # 行情时间，格式 "YYYY-MM-DD HH:MM:SS"
    source: str = ""       # 数据来源标识，如 "eastmoney" / "sina"

    def is_valid(self) -> bool:
        """对行情数据进行合理性校验。

        规则：
        - 价格必须 > 0
        - 最低价 ≤ 最新价 ≤ 最高价 或 三者均为 0（停牌/未开盘）
        - 涨跌幅 = (最新价 - 昨收) / 昨收（允许微小误差）
        """
        if self.current_price <= 0:
            return False
        if self.low_price > 0 and self.current_price < self.low_price:
            return False
        if self.high_price > 0 and self.current_price > self.high_price:
            return False
        if self.prev_close > 0:
            expected = (self.current_price - self.prev_close) / self.prev_close * 100
            if abs(expected - self.change_percent) > 0.5:
                return False
        return True


# ---------- Provider 抽象基类 ----------

class QuoteProvider(ABC):
    """行情数据源抽象基类。

    新增数据源时：
    1. 继承此类
    2. 实现 fetch() 和解析方法
    3. 在 etf_collector.py 中注册即可
    """

    @abstractmethod
    def fetch(self, code: str) -> Optional[ETFQuote]:
        """获取指定 ETF 代码的最新行情。

        Args:
            code: 纯数字 ETF 代码（如 "512930"）

        Returns:
            ETFQuote 对象，失败返回 None
        """
        ...

    @abstractmethod
    def market_id(self, code: str) -> str:
        """将 ETF 代码转换为数据源所需的市场 ID 格式。

        例如：
        - 东方财富：1.512930（1=上交所）
        - 新浪：sh512930
        - 腾讯：sh512930

        Args:
            code: 纯数字 ETF 代码
        Returns:
            数据源所需的代码格式
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """数据源名称，如 "eastmoney" """
        ...

    @staticmethod
    def _safe_float(value, default: float = 0.0) -> float:
        """安全地将值转为 float，异常时返回默认值。"""
        if value is None:
            return default
        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def _safe_int(value, default: int = 0) -> int:
        """安全地将值转为 int，异常时返回默认值。"""
        if value is None:
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            return default

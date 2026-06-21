"""ETF 行情采集模块（门面层）

对上层提供统一的 get_etf_quote() 接口。
内部委托给注册的 QuoteProvider 实现。
"""

from typing import Optional

from .base import ETFQuote, QuoteProvider
from .providers.eastmoney import EastMoneyProvider


# ---------- Provider 注册 ----------

# 当前启用的数据源（后续可扩展为多源切换/链式回退）
_provider: QuoteProvider = EastMoneyProvider()


def get_provider() -> QuoteProvider:
    """返回当前使用的行情 Provider。"""
    return _provider


def set_provider(provider: QuoteProvider) -> None:
    """切换行情数据源。

    Example:
        from collector.providers.sina import SinaProvider
        set_provider(SinaProvider())
    """
    global _provider
    _provider = provider


# ---------- 统一接口（保持向后兼容）----------

def get_etf_quote(code: str) -> Optional[ETFQuote]:
    """获取指定 ETF 代码的最新行情。

    自动解析市场前缀：sh/sz 或纯数字代码。

    Args:
        code: ETF 代码，如 "512930" / "sh512930"

    Returns:
        ETFQuote 对象，失败返回 None
    """
    code_clean = _parse_code(code)
    return _provider.fetch(code_clean)


def _parse_code(raw_code: str) -> str:
    """清洗并提取纯数字 ETF 代码。"""
    code = raw_code.strip().lower()
    if code.startswith("sh") or code.startswith("sz"):
        return code[2:]
    return code


# ---------- 保留旧版异常类 ----------

class ETFCollectorError(Exception):
    """ETF 采集模块异常基类"""
    pass

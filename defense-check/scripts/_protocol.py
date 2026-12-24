"""Shared UTF-8 stdin/stdout contract. Never echo raw input or host paths."""

import json
import math
import sys
from decimal import Decimal, DecimalException


class ProtocolError(Exception):
    def __init__(self, code, need):
        super().__init__(code)
        self.code = code
        self.need = need


def invalid(need="请检查 JSON 对象及字段类型、取值范围"):
    return ProtocolError("INVALID_VALUE", need)


def require_fields(obj, *fields):
    if not isinstance(obj, dict):
        raise invalid("请提供一个 JSON 对象")
    if any(field not in obj for field in fields):
        raise ProtocolError("MISSING_FIELD", "请补齐接口要求的必填字段")


def string(value, *, nonempty=True):
    if not isinstance(value, str) or (nonempty and not value.strip()):
        raise invalid("请提供有效的文本字段")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise invalid("请提供有效的 UTF-8 文本") from None
    return value


def positive_int(value):
    if type(value) is not int or value < 1:
        raise invalid("请提供从 1 开始的正整数")
    return value


def _reject_constant(_value):
    raise invalid("不接受 NaN 或 Infinity 等非有限数值")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise invalid("JSON 对象中的字段名不得重复")
        result[key] = value
    return result


def number(value):
    if type(value) not in (int, Decimal):
        raise invalid("数值字段必须是有限数字，不能是布尔值或字符串")
    result = Decimal(value)
    if not result.is_finite():
        raise invalid("数值必须有限")
    try:
        as_float = float(result)
    except (ValueError, OverflowError):
        raise invalid("数值超出可表示范围") from None
    if not math.isfinite(as_float) or (result != 0 and as_float == 0):
        raise invalid("数值超出可表示范围")
    return result


def json_number(value):
    """Return a finite JSON number; preserve exact integer results."""
    value = number(value)
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def run(handler):
    try:
        raw = sys.stdin.buffer.read().decode("utf-8-sig")
        obj = json.loads(raw, parse_float=Decimal, parse_constant=_reject_constant,
                         object_pairs_hook=_unique_object)
        data = handler(obj)
        response = {"ok": True, "data": data}
        encoded = json.dumps(response, ensure_ascii=False, allow_nan=False).encode("utf-8")
        code = 0
    except ProtocolError as exc:
        response = {"ok": False, "code": exc.code, "need": exc.need}
        encoded = json.dumps(response, ensure_ascii=False).encode("utf-8")
        code = 1
    except (UnicodeError, ValueError, DecimalException, OverflowError, RecursionError):
        response = {"ok": False, "code": "INVALID_VALUE", "need": "请提供可处理的 UTF-8 JSON 对象和有效字段"}
        encoded = json.dumps(response, ensure_ascii=False).encode("utf-8")
        code = 1
    sys.stdout.buffer.write(encoded + b"\n")
    return code

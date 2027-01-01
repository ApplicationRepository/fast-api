import json
import logging
import sys

from app.core.logging import JsonFormatter


def _record(msg: str = "request", level: int = logging.INFO, exc_info=None) -> logging.LogRecord:
    return logging.LogRecord("app.access", level, __file__, 1, msg, None, exc_info)


def test_json_formatter_basic_fields():
    record = _record()
    record.rid = "abc123"
    record.method = "GET"
    record.path = "/api/v1/items"
    record.status = 200
    record.durationMs = 1.2
    entry = json.loads(JsonFormatter().format(record))
    assert entry["level"] == "INFO"
    assert entry["logger"] == "app.access"
    assert entry["msg"] == "request"
    assert entry["rid"] == "abc123"
    assert entry["status"] == 200
    assert entry["durationMs"] == 1.2
    assert "ts" in entry


def test_json_formatter_exception():
    try:
        raise ValueError("boom")
    except ValueError:
        record = _record("err", logging.ERROR, sys.exc_info())
    entry = json.loads(JsonFormatter().format(record))
    assert entry["level"] == "ERROR"
    assert "ValueError: boom" in entry["exc"]


def test_json_formatter_chinese_not_escaped():
    entry = json.loads(JsonFormatter().format(_record("用户名或密码错误")))
    assert entry["msg"] == "用户名或密码错误"

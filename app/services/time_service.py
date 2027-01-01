from datetime import datetime


def current_time_str() -> str:
    """当前时间字符串：YYYY-MM-DD HH:MM:SS。"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def current_date_str() -> str:
    """当前日期字符串：YYYY-MM-DD。"""
    return datetime.now().strftime("%Y-%m-%d")

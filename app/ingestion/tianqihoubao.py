"""历史天气抓取与解析（天气后报，整月页）。

选源说明：
- NASA POWER（境外）在当前网络 TLS 被阻断；lishi.tianqi.com 免费版每月只给约 10 天。
- 天气后报按整月提供日观测（最高/最低气温、天气、风向），可支撑积温与生育期推算。
- 数据性质：第三方转述的日观测值；界面必须注明来源域名与采集时间，不用于法定气象证明。
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Iterable

import httpx

BASE_URL = "http://www.tianqihoubao.com/lishi/{city}/month/{yyyymm}.html"
SOURCE = "tianqihoubao.com"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) zhongde-yuntian-collector"

_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_TR_RE = re.compile(
    r"<td>\s*(\d{4})年(\d{1,2})月(\d{1,2})日\s*</td>\s*"
    r"<td>\s*([^<]*?)\s*</td>\s*"
    r'<td>\s*<span class="temp-high">\s*(-?\d+(?:\.\d+)?)℃\s*</span>\s*/\s*'
    r'<span class="temp-low">\s*(-?\d+(?:\.\d+)?)℃\s*</span>\s*</td>\s*'
    r"<td>\s*([^<]*?)\s*</td>",
    re.S,
)


@dataclass(frozen=True)
class DailyWeather:
    obs_date: date
    temp_max_c: float
    temp_min_c: float
    weather: str
    wind: str
    city: str
    source: str = SOURCE
    fetched_at: str = ""


def parse_month_html(html: str, city: str = "ganzhou") -> list[DailyWeather]:
    cleaned = _COMMENT_RE.sub("", html)
    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows: list[DailyWeather] = []
    for match in _TR_RE.finditer(cleaned):
        year, month, day, weather, tmax, tmin, wind = match.groups()
        rows.append(
            DailyWeather(
                obs_date=date(int(year), int(month), int(day)),
                temp_max_c=float(tmax),
                temp_min_c=float(tmin),
                weather=weather.strip(),
                wind=wind.strip(),
                city=city,
                fetched_at=fetched_at,
            )
        )
    return dedupe(rows)


def fetch_month(city: str, year: int, month: int, timeout: float = 20.0) -> list[DailyWeather]:
    url = BASE_URL.format(city=city, yyyymm=f"{year}{month:02d}")
    response = httpx.get(
        url,
        timeout=timeout,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT, "Referer": "http://www.tianqihoubao.com/lishi/"},
    )
    response.raise_for_status()
    return parse_month_html(response.text, city=city)


def fetch_range(
    city: str,
    start: tuple[int, int],
    end: tuple[int, int],
    sleep_s: float = 0.4,
    until: date | None = None,
) -> tuple[list[DailyWeather], list[str]]:
    """按自然月抓取，返回 (数据, 失败月份)。未来日期会被剔除。"""
    cutoff = until or date.today()
    rows: list[DailyWeather] = []
    failed: list[str] = []
    cursor = date(start[0], start[1], 1)
    last = date(end[0], end[1], 1)
    while cursor <= last:
        label = f"{cursor.year}-{cursor.month:02d}"
        try:
            month_rows = fetch_month(city, cursor.year, cursor.month)
            if not month_rows:
                failed.append(label)
            rows.extend(row for row in month_rows if row.obs_date <= cutoff)
        except Exception:  # noqa: BLE001 - 单月失败不中断整体采集
            failed.append(label)
        if cursor.month == 12:
            cursor = date(cursor.year + 1, 1, 1)
        else:
            cursor = date(cursor.year, cursor.month + 1, 1)
        time.sleep(sleep_s)
    return dedupe(rows), failed


def dedupe(rows: Iterable[DailyWeather]) -> list[DailyWeather]:
    seen: dict[date, DailyWeather] = {}
    for row in rows:
        seen[row.obs_date] = row
    return [seen[key] for key in sorted(seen)]
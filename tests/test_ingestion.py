"""历史天气解析器测试（离线样本，不依赖网络）。"""

from __future__ import annotations

from datetime import date

from app.ingestion.tianqihoubao import dedupe, parse_month_html

SAMPLE_HTML = """
<table>
<thead><tr><th>日期</th><th>天气状况</th><th>最高/最低气温</th><th>风力风向(白天/夜间)</th></tr></thead>
<tbody>
<tr><td><!--<a href='/lishi/ganzhou/20241101.html'>-->2024年11月01日</td>
    <td> 阴 /  多云   </td>
    <td><span class="temp-high">22℃</span> / <span class="temp-low">17℃</span></td>
    <td>东北风 1-3级 / 东北风 1-3级</td></tr>
<tr><td>2024年11月02日</td>
    <td> 多云 /  多云   </td>
    <td><span class="temp-high">25℃</span> / <span class="temp-low">16℃</span></td>
    <td>北风 2级 / 北风 1级</td></tr>
</tbody>
</table>
"""


def test_parse_month_html() -> None:
    rows = parse_month_html(SAMPLE_HTML, city="ganzhou")
    assert len(rows) == 2
    first = rows[0]
    assert first.obs_date == date(2024, 11, 1)
    assert first.temp_max_c == 22.0
    assert first.temp_min_c == 17.0
    assert first.weather == "阴 /  多云"
    assert first.source == "tianqihoubao.com"
    assert first.fetched_at


def test_parse_negative_temperature() -> None:
    html = (
        '<tr><td>2024年1月20日</td><td>晴</td>'
        '<td><span class="temp-high">-1℃</span> / <span class="temp-low">-5℃</span></td>'
        "<td>北风 3级</td></tr>"
    )
    rows = parse_month_html(html)
    assert rows[0].temp_max_c == -1.0
    assert rows[0].temp_min_c == -5.0


def test_parse_ignores_broken_rows() -> None:
    broken = "<tr><td>2024年11月03日</td><td>无数据</td></tr>"
    assert parse_month_html(broken) == []


def test_dedupe_keeps_last_by_date() -> None:
    rows = parse_month_html(SAMPLE_HTML)
    result = dedupe(rows + [rows[0]])
    assert [row.obs_date for row in result] == [date(2024, 11, 1), date(2024, 11, 2)]
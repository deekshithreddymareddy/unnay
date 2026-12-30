"""How exact a birth time has to be (vama/time_check.py)."""

from datetime import datetime, timedelta

import pytest
from book_checks import random_charts
from test_free_tools import BIRTH, Site, check_wording

from vama import calculate_chart
from vama.navamsa import calculate_navamsa
from vama.time_check import check_birth_time
from vama_web.kundli_view import time_check_view


@pytest.fixture(scope="module")
def checks():
    """Gives 60 random charts with their time checks."""
    return [(chart, check_birth_time(chart)) for chart in random_charts(60)]


def chart_at(chart, moment):
    """Takes a chart and another moment. Gives the chart of that moment."""
    return calculate_chart(
        moment.replace(tzinfo=None), chart.latitude, chart.longitude,
        utc_offset=moment.utcoffset(),
    )


def parts_of(chart):
    """Gives the four parts of a chart that the check looks at."""
    moon = chart.planets["Moon"].point
    return {
        "lagna": chart.lagna.point.sign_index, "moon_sign": moon.sign_index,
        "star": moon.nakshatra_index,
        "navamsa_lagna": calculate_navamsa(chart).lagna_sign_index,
    }


def test_nothing_changes_up_to_the_edge_and_everything_after_it(checks):
    """The chart itself is the judge, one minute inside and outside."""
    for chart, check in checks:
        here = parts_of(chart)
        for name in here:
            stays = getattr(check, name)
            for edge, step in ((stays.since, -1), (stays.until, 1)):
                inside = parts_of(chart_at(chart, edge))
                outside = parts_of(
                    chart_at(chart, edge + timedelta(minutes=step))
                )
                assert inside[name] == here[name], name
                assert outside[name] != here[name], name


def test_the_dasha_days_are_those_of_a_later_chart(checks):
    for chart, check in checks:
        later = chart_at(chart, chart.local_time + timedelta(minutes=10))
        if later.dasha.birth_lord != chart.dasha.birth_lord:
            continue
        moved = chart.dasha.mahadashas[0].end - later.dasha.mahadashas[0].end
        assert abs(moved / timedelta(days=1) - check.dasha_days) < 1


def test_the_answer_names_the_nearer_edge(checks):
    for chart, check in checks:
        view = time_check_view(chart)
        room = check.lagna.room(chart.local_time)
        assert len(view["rows"]) == 4
        if room >= 15:
            assert f"wrong by {room} minutes" in view["answer"]
            continue
        side = 1 if "later" in view["answer"] else -1
        moment = chart.local_time + timedelta(minutes=side * (room + 1))
        other = chart_at(chart, moment)
        assert parts_of(other)["lagna"] != parts_of(chart)["lagna"]


def test_both_times_have_a_date_when_one_is_on_another_day(checks):
    """A birth star read "1:29 AM to 3:10 AM, 13 Mar" for a birth at 10:42 AM
    on 12 March: the first time is of the 12th, and nothing said so."""
    kinds = set()
    for chart, check in checks:
        born = chart.local_time.date()
        rows = time_check_view(chart)["rows"]
        parts = (
            check.lagna, check.moon_sign, check.star, check.navamsa_lagna,
        )
        for row, stays in zip(rows, parts, strict=True):
            if row["hours"] == "all day":
                continue
            first, last = row["hours"].split(" to ")
            away = [stays.since.date() != born, stays.until.date() != born]
            dated = ["," in first, "," in last]
            assert dated == [any(away)] * 2, row["hours"]
            if any(away):
                assert first.endswith(f", {stays.since.day} "
                                      f"{stays.since:%b}")
                assert last.endswith(f", {stays.until.day} {stays.until:%b}")
            kinds.add(sum(away))
    assert kinds == {0, 1, 2}


def test_far_north_nothing_breaks():
    for hour in range(0, 24, 3):
        chart = calculate_chart(
            chart_time(hour), 65.5, 14.5, tz="Europe/Oslo"
        )
        assert time_check_view(chart)["answer"]


def chart_time(hour):
    """Gives an hour of a winter day."""
    return datetime(1999, 12, 20, hour, 5)


def test_the_kundli_page_shows_it(database):
    site = Site(database)
    page = site.client.get(
        site.client.post("/kundli", data=BIRTH).location
    ).text
    assert "How exact must your birth time be?" in page
    check_wording(page)

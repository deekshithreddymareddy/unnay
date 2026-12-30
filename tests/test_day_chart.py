"""What a birth date shows without a time (vama/day_chart.py)."""

import random
from datetime import datetime, timedelta, timezone

import pytest
from test_job_timing import people

from vama import calculate_chart
from vama.constants import NAKSHATRAS, SIGNS
from vama.day_chart import PARTS, merged, read_day

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)
MINUTE = timedelta(minutes=1)


def value_at(spans, moment):
    """Gives the value that holds at a moment."""
    return next(span.value for span in spans
                if span.start <= moment < span.end)


@pytest.mark.parametrize("part", list(PARTS))
def test_every_moment_of_the_day_agrees_with_the_chart(part):
    """A chart for any minute has the star, sign and lagna of this list."""
    chooser = random.Random(3)
    for chart in people(25, 61, NOW):
        day = read_day(chart, part)
        assert day.start.date() == chart.local_time.date()
        minutes = int((day.end - day.start) / MINUTE)
        moment = day.start + MINUTE * chooser.randrange(1, minutes - 1)
        moment = moment.replace(second=0, microsecond=0)
        other = calculate_chart(
            moment.replace(tzinfo=None), chart.latitude, chart.longitude,
            tz=chart.local_time.tzinfo.key,
        )
        moon = other.planets["Moon"].point
        pada = NAKSHATRAS.index(moon.nakshatra) * 4 + moon.pada - 1
        assert value_at(day.padas, moment) == pada
        assert value_at(day.stars, moment) == pada // 4
        assert SIGNS[value_at(day.signs, moment)] == moon.sign
        assert SIGNS[value_at(day.lagnas, moment)] == other.lagna.point.sign
        for name, spans in day.planets.items():
            assert SIGNS[value_at(spans, moment)] == (
                other.planets[name].point.sign
            ), name


def test_the_spans_follow_each_other_without_a_gap():
    for chart in people(40, 62, NOW):
        day = read_day(chart)
        for spans in (day.padas, day.stars, day.signs, day.lagnas,
                      *day.planets.values()):
            assert spans[0].start == day.start and spans[-1].end == day.end
            for one, other in zip(spans, spans[1:]):
                assert one.end == other.start and one.value != other.value
        # The Moon is in one or two signs a day, and all twelve signs rise.
        assert len(day.signs) <= 2 and len(day.stars) <= 3
        assert {span.value for span in day.lagnas} == set(range(12))


def test_a_day_on_which_the_clocks_change_has_all_its_hours():
    """New York, 14 March 2027 has 23 hours and 7 November 2027 has 25."""
    for month, day, hours in ((3, 14, 23), (11, 7, 25)):
        chart = calculate_chart(
            datetime(2027, month, day, 12), 40.71, -74.0,
            tz="America/New_York",
        )
        read = read_day(chart)
        length = read.end.astimezone(timezone.utc) - read.start.astimezone(
            timezone.utc
        )
        assert length == timedelta(hours=hours)
        assert read.lagnas[-1].end == read.end


def test_padas_make_stars_and_signs():
    day = read_day(people(1, 63, NOW)[0])
    assert merged(day.padas, 1) == day.padas
    assert [span.value for span in day.stars] == sorted(
        {span.value // 4 for span in day.padas},
        key=[span.value // 4 for span in day.padas].index,
    )

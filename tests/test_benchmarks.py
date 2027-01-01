"""Benchmarks run via pytest-codspeed."""

from __future__ import annotations

import io

import pytest
from test_prettytable import CITY_DATA, CITY_DATA_HEADER

from prettytable import (
    HRuleStyle,
    PrettyTable,
    TableStyle,
    VRuleStyle,
    from_csv,
    from_html,
    from_json,
    from_mediawiki,
    prettytable,
)
from prettytable.colortable import ColorTable, Themes

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any

    from pytest_codspeed import BenchmarkFixture

HEADER = ["ID", "City name", "Description", "Area", "Population", "Annual Rainfall"]
CITIES = [row[0] for row in CITY_DATA] + ["Canberra", "東京", "Zürich", "Αθήνα"]
WORDS = [
    "spam",
    "eggs",
    "bacon",
    "sausage",
    "lobster",
    "thermidor",
    "crevettes",
    "mornay",
    "truffle",
    "pâté",
]


def make_rows(count: int) -> list[list[Any]]:
    # Deterministic, and each row differs from the others:
    # identical cells would be served from the caches.
    return [
        [
            n,
            f"{CITIES[n % len(CITIES)]} {n}",
            " ".join(WORDS[(n + i) % len(WORDS)] for i in range(n % 7 + 1)),
            n * 37 % 6000,
            n * 104_729 % 5_000_000,
            n * 31.7 % 2000,
        ]
        for n in range(count)
    ]


def make_table(
    rows: list[list[Any]], cls: type[PrettyTable] = PrettyTable, **kwargs: Any
) -> PrettyTable:
    table = cls(HEADER, **kwargs)
    table.add_rows(rows)
    return table


ROWS = make_rows(100)
MULTILINE_ROWS = [
    [n, city, description.replace(" ", "\n"), *rest]
    for n, city, description, *rest in ROWS
]
WIDE_ROWS = [
    [n, "東京都 " * (n % 3 + 1), "寿司とラーメン 🍣🍜 " * (n % 4 + 1), *rest]
    for n, _, _, *rest in ROWS
]

CSV_STRING = make_table(ROWS).get_csv_string()
JSON_STRING = make_table(ROWS).get_json_string()
HTML_STRING = make_table(ROWS).get_html_string()
MEDIAWIKI_STRING = make_table(ROWS).get_mediawiki_string()


# Found by introspection so the benchmarks keep working when these are renamed.
CACHED_FUNCTIONS = [
    function
    for function in vars(prettytable).values()
    if hasattr(function, "cache_clear")
]


def clear_caches() -> None:
    for function in CACHED_FUNCTIONS:
        function.cache_clear()


def run(
    benchmark: BenchmarkFixture, function: Callable[..., Any], *args: Any, **kwargs: Any
) -> None:
    # Clear the caches so each benchmark round does the work again.
    def target() -> None:
        clear_caches()
        function(*args, **kwargs)

    benchmark(target)


@pytest.fixture
def small_table() -> PrettyTable:
    table = PrettyTable(CITY_DATA_HEADER)
    table.add_rows(CITY_DATA)
    return table


@pytest.fixture
def table() -> PrettyTable:
    return make_table(ROWS)


class TestBuild:
    def test_add_row(self, benchmark: BenchmarkFixture) -> None:
        def add_row() -> None:
            table = PrettyTable(HEADER)
            for row in ROWS:
                table.add_row(row)

        run(benchmark, add_row)

    def test_add_rows(self, benchmark: BenchmarkFixture) -> None:
        run(benchmark, make_table, ROWS)

    def test_add_column(self, benchmark: BenchmarkFixture) -> None:
        columns = list(zip(*ROWS))

        def add_column() -> None:
            table = PrettyTable()
            for fieldname, column in zip(HEADER, columns):
                table.add_column(fieldname, column)

        run(benchmark, add_column)

    def test_getitem_slice(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        run(benchmark, table.__getitem__, slice(10, 60))

    def test_copy(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.copy)


class TestGetString:
    def test_small(self, benchmark: BenchmarkFixture, small_table: PrettyTable) -> None:
        run(benchmark, small_table.get_string)

    def test_default(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.get_string)

    def test_1000_rows(self, benchmark: BenchmarkFixture) -> None:
        run(benchmark, make_table(make_rows(1000)).get_string)

    @pytest.mark.parametrize(
        "style",
        # test_default covers DEFAULT, and RANDOM is not deterministic.
        [
            style
            for style in TableStyle
            if style not in (TableStyle.DEFAULT, TableStyle.RANDOM)
        ],
        ids=lambda style: style.name.lower(),
    )
    def test_style(
        self, benchmark: BenchmarkFixture, table: PrettyTable, style: TableStyle
    ) -> None:
        table.set_style(style)
        run(benchmark, table.get_string)

    def test_title(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.get_string, title="Cities of the world")

    def test_no_border(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.get_string, border=False)

    def test_all_rules(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.get_string, hrules=HRuleStyle.ALL, vrules=VRuleStyle.ALL)

    def test_fields(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.get_string, fields=["City name", "Population"])

    def test_start_end(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.get_string, start=10, end=60)

    def test_sortby(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.get_string, sortby="Population", reversesort=True)

    def test_sort_key(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        # The key is given the row with the sortby field prepended.
        run(
            benchmark,
            table.get_string,
            sortby="City name",
            sort_key=lambda row: row[0].casefold(),
        )

    def test_row_filter(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.get_string, row_filter=lambda row: row[3] > 3000)

    def test_align(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        table.align = "r"
        table.align["City name"] = "l"
        table.align["Description"] = "c"
        run(benchmark, table.get_string)

    def test_formats(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        table.int_format = "08"
        table.float_format = "10.2"
        run(benchmark, table.get_string)

    def test_custom_format(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        table.custom_format["Population"] = lambda field, value: f"{value:,}"
        run(benchmark, table.get_string)

    def test_max_width(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        # Wraps the description column.
        table.max_width = 12
        run(benchmark, table.get_string)

    def test_max_table_width(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        table.max_table_width = 60
        run(benchmark, table.get_string)

    def test_multiline(self, benchmark: BenchmarkFixture) -> None:
        run(benchmark, make_table(MULTILINE_ROWS).get_string)

    def test_wide_characters(self, benchmark: BenchmarkFixture) -> None:
        run(benchmark, make_table(WIDE_ROWS).get_string)

    def test_row_numbers_and_dividers(self, benchmark: BenchmarkFixture) -> None:
        table = PrettyTable(HEADER)
        for n, row in enumerate(ROWS):
            table.add_row(row, divider=n % 10 == 9)
        table.add_autoindex()
        run(benchmark, table.get_string)

    def test_paginate(self, benchmark: BenchmarkFixture, table: PrettyTable) -> None:
        run(benchmark, table.paginate, page_length=20)

    def test_colortable(self, benchmark: BenchmarkFixture) -> None:
        table = make_table(ROWS, ColorTable, theme=Themes.OCEAN)
        run(benchmark, table.get_string)


class TestOutputFormats:
    def test_get_csv_string(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        run(benchmark, table.get_csv_string)

    def test_get_json_string(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        run(benchmark, table.get_json_string)

    def test_get_html_string(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        run(benchmark, table.get_html_string)

    def test_get_html_string_format(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        run(benchmark, table.get_html_string, format=True)

    def test_get_latex_string(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        run(benchmark, table.get_latex_string)

    def test_get_latex_string_format(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        run(benchmark, table.get_latex_string, format=True)

    def test_get_mediawiki_string(
        self, benchmark: BenchmarkFixture, table: PrettyTable
    ) -> None:
        run(benchmark, table.get_mediawiki_string)


class TestInputFormats:
    def test_from_csv(self, benchmark: BenchmarkFixture) -> None:
        def parse() -> None:
            from_csv(io.StringIO(CSV_STRING))

        run(benchmark, parse)

    def test_from_json(self, benchmark: BenchmarkFixture) -> None:
        run(benchmark, from_json, JSON_STRING)

    def test_from_html(self, benchmark: BenchmarkFixture) -> None:
        run(benchmark, from_html, HTML_STRING)

    def test_from_mediawiki(self, benchmark: BenchmarkFixture) -> None:
        run(benchmark, from_mediawiki, MEDIAWIKI_STRING)

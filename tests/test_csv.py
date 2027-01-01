from __future__ import annotations

import io
from pathlib import Path
from typing import TextIO

import pytest

from prettytable import from_csv


@pytest.mark.parametrize("preamble", ["", "report;daily\n", "报告\nmetadata;ignored\n"])
@pytest.mark.parametrize("explicit_fields", [False, True])
@pytest.mark.parametrize("explicit_delimiter", [False, True])
@pytest.mark.parametrize("on_disk", [False, True])
def test_from_csv_preserves_starting_position(
    preamble: str,
    explicit_fields: bool,
    explicit_delimiter: bool,
    on_disk: bool,
    tmp_path: Path,
) -> None:
    content = ("" if explicit_fields else "city;population\n") + "Perth;10\n"
    text = preamble + content
    stream: TextIO
    if on_disk:
        path = tmp_path / "report.csv"
        path.write_text(text, encoding="utf-8")
        stream = path.open(encoding="utf-8", newline="")
    else:
        stream = io.StringIO(text)

    with stream:
        for _ in preamble.splitlines():
            stream.readline()
        table = from_csv(
            stream,
            field_names=["city", "population"] if explicit_fields else None,
            **({"delimiter": ";"} if explicit_delimiter else {}),
        )

    assert table.field_names == ["city", "population"]
    assert table.rows == [["Perth", "10"]]

from __future__ import annotations

from io import StringIO

import pytest

from prettytable import from_csv


def test_explicit_field_names_keep_first_record() -> None:
    data = StringIO("Paris;France\nLima;Peru\n")
    table = from_csv(data, field_names=["City", "Country"], delimiter=";")

    assert table.field_names == ["City", "Country"]
    assert table.rows == [["Paris", "France"], ["Lima", "Peru"]]


def test_sniff_tab_delimiter_and_strip_whitespace() -> None:
    data = StringIO(" City \t Country \n Paris \t France \n")
    table = from_csv(data)

    assert table.field_names == ["City", "Country"]
    assert table.rows == [["Paris", "France"]]


def test_custom_quote_character_preserves_embedded_delimiter() -> None:
    data = StringIO("name,score\n'Doe, Jane',3\n")
    table = from_csv(data, quotechar="'")

    assert table.rows == [["Doe, Jane", "3"]]


def test_quoted_multiline_field() -> None:
    data = StringIO('id,note\n1,"first line\nsecond line"\n')
    table = from_csv(data, delimiter=",")

    assert table.rows == [["1", "first line\nsecond line"]]


def test_reject_inconsistent_column_count() -> None:
    data = StringIO("name,score\nJane,3,extra\n")
    with pytest.raises(ValueError, match="number of values"):
        from_csv(data, delimiter=",")

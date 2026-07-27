from banglaocr2md.tables.to_markdown import rows_to_markdown


def test_basic_table():
    rows = [["জেলা", "জনসংখ্যা"], ["ঢাকা", "২,২০,০০,০০০"]]
    md = rows_to_markdown(rows)
    lines = md.splitlines()
    assert lines[0] == "| জেলা | জনসংখ্যা |"
    assert lines[1] == "| --- | --- |"
    assert lines[2] == "| ঢাকা | ২,২০,০০,০০০ |"


def test_empty_rows_returns_empty_string():
    assert rows_to_markdown([]) == ""


def test_ragged_rows_are_padded():
    rows = [["a", "b", "c"], ["1", "2"]]
    md = rows_to_markdown(rows)
    lines = md.splitlines()
    assert lines[2] == "| 1 | 2 |  |"


def test_pipe_and_newline_escaped():
    rows = [["h"], ["a|b\nsecond line"]]
    md = rows_to_markdown(rows)
    assert "a\\|b<br>second line" in md


def test_no_header_synthesizes_blank_header_row():
    rows = [["x", "y"]]
    md = rows_to_markdown(rows, header=False)
    lines = md.splitlines()
    assert lines[0] == "|  |  |"
    assert lines[2] == "| x | y |"


def test_none_cells_become_empty_strings():
    rows = [["a", None], [None, "b"]]
    md = rows_to_markdown(rows)
    assert "|  |" in md.splitlines()[2]

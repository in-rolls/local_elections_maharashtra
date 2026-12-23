import openpyxl
import pytest

from local_elections_maharashtra.build.rti_inventory import (
    FIELDS,
    compare_sheet,
    remaining,
)


def test_unreviewed_rows():
    blank = dict.fromkeys(FIELDS, "")
    first = blank | {"LBName": "One", "2005-10": "GEN "}
    last = blank | {"LBName": "Two", "2021-25": "SC "}
    used = first | {"original_row_number": "1"}
    rows = [first, blank, last]
    assert list(remaining(rows, [used])) == [last | {"original_row_number": 3}]
    for bad in [
        [used, used],
        [used | {"original_row_number": "2"}],
        [used | {"2005-10": "ST"}],
    ]:
        with pytest.raises(ValueError, match="original workbook row"):
            list(remaining(rows, bad))


def test_worksheet_alignment(tmp_path):
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Reservation Data"
    sheet.append(FIELDS)
    sheet.append(["District"])
    sheet.append([None, None, None, None, "SC"])
    path = tmp_path / "original.xlsx"
    book.save(path)
    row = dict.fromkeys(FIELDS, "") | {"Districtname": "District"}
    second = dict.fromkeys(FIELDS, "") | {"2005-10": "SC "}
    compare_sheet(path, [row, second])
    with pytest.raises(ValueError, match="Extra Excel data"):
        compare_sheet(path, [row])
    with pytest.raises(ValueError, match="differs"):
        compare_sheet(path, [row, row])

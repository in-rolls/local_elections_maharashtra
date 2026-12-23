import openpyxl
import pytest

from local_elections_maharashtra.build.rti_inventory import (
    FIELDS,
    compare_cells,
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


def test_distinguish_location_round_and_sec_event():
    row = dict.fromkeys(FIELDS, "") | {
        "original_row_number": 1,
        "Districtname": "A",
        "SubDistrictname": "B",
        "LBName": "Ambarle",
        "LBName_LL": "अंबर्ले",
        "2015-20": "SC (W)",
        "2021-25": "BCC",
    }
    place = {"district": "a", "block": "B "}
    roster = [
        place
        | {
            "gram_panchayat": "अंबर्ले",
            "gram_panchayat_devanagari": "अंबर्ले",
            "roster_year": 2015,
        }
    ]
    event = place | {
        "gram_panchayat": "Ambarle",
        "year": 2022,
        "election_type": "General Election",
        "reserved_caste": "BC",
        "reserved_woman": 0,
        "seat_event_id": "one",
        "reserved_raw": "B.C.C.",
    }

    def check(events, workbook=None):
        return list(compare_cells([row], workbook or [row], roster, events))

    first, second = check(
        [event, event | {"year": 2020}, event | {"election_type": "By Election"}]
    )
    assert first["same_roster_round"] and not second["same_roster_round"]
    assert first["sec_check"] == "no_match"
    assert second["sec_check"] == "agree"
    assert second["other_period_agrees"] is False
    assert check([event | {"reserved_woman": 1}])[1]["sec_check"] == "disagree"
    assert check([event, event])[1]["sec_check"] == "ambiguous"
    assert check([event], [row, row])[1]["sec_check"] == "ambiguous"
    assert check([event | {"year": None}])[1]["sec_check"] == "no_match"

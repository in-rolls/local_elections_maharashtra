import io
import unittest
from datetime import date

from local_elections_maharashtra.build import expiry as MODULE

HEADERS = [
    ["GramPanchayat Data"],
    [
        "Sr.No.",
        "LBID",
        "Local Body Name",
        "Local Body Name In Marathi",
        "District",
        "Taluka",
        "Expiry Date",
        "Election Due Before",
    ],
    ["Date", "Month", "Year", "Month", "Year"],
]


class ExpiryTests(unittest.TestCase):
    def test_printed_cells_survive_name_cleanup_and_date_conversion(self):
        row = [
            " 0007 ",
            " A   B ",
            "अ",
            " D ",
            "B",
            "31",
            " December ",
            "2023",
            "December",
            "2023",
        ]
        out = MODULE.parse_rows(HEADERS + [row])[0]
        self.assertEqual(out["lbid"], "0007")
        self.assertEqual(out["lbid_raw"], " 0007 ")
        self.assertEqual(out["panchayat"], "A B")
        self.assertEqual(out["panchayat_raw"], " A   B ")
        self.assertEqual(out["expiry_month_raw"], " December ")
        self.assertEqual(out["expiry_date"], date(2023, 12, 31))

    def test_multiple_expiry_records_are_preserved(self):
        row = ["0007", "A", "अ", "D", "B", "31", "December", "2023", "December", "2023"]
        later = row.copy()
        later[7] = "2028"
        out = MODULE.parse_rows(HEADERS + [row, later])
        self.assertEqual([r["lbid"] for r in out], ["0007", "0007"])
        self.assertEqual(out[0]["expiry_date"], date(2023, 12, 31))
        self.assertEqual(out[1]["expiry_date"], date(2028, 12, 31))

    def test_invalid_calendar_dates_are_flagged_without_repair(self):
        row = ["7", "A", "अ", "D", "B", "31", "February", "2023", "February", "2023"]
        out = MODULE.parse_rows(HEADERS + [row])[0]
        self.assertIsNone(out["expiry_date"])
        self.assertEqual(out["expiry_day_raw"], "31")
        self.assertIsNotNone(out["date_issue"])

    def test_changed_row_width_is_not_silently_skipped(self):
        with self.assertRaises(ValueError):
            MODULE.parse_rows(HEADERS + [["7", "A"]])

    def test_parser_ignores_other_tables_and_decodes_entities(self):
        raw = (
            "<table><tr><td>ignore</td></tr></table>"
            '<table id="ContentPlaceHolder1_GVReport">'
            "<tr><td>A&amp;B</td><td> अ </td></tr></table>"
        ).encode()
        self.assertEqual(MODULE.report_rows(io.BytesIO(raw)), [["A&B", " अ "]])

    def test_recover_missing_end_tag_and_check_serial(self):
        header = (
            '<table id="ContentPlaceHolder1_GVReport">' + "<tr><th>header</th></tr>" * 3
        )
        raw = (
            header + "<tr><td>1<td>070</td>" + "<td>A</td>" * 9 + "</tr></table>"
        ).encode()
        self.assertEqual(MODULE.report_rows(io.BytesIO(raw))[3][0], "070")
        with self.assertRaises(ValueError):
            MODULE.report_rows(io.BytesIO(raw.replace(b">1<", b">2<")))


if __name__ == "__main__":
    unittest.main()

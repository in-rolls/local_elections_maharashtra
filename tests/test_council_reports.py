import hashlib

import pandas as pd
import pytest

from local_elections_maharashtra.collect.council_reports import (
    inspect_report,
    inventory,
    reconcile,
)
from local_elections_maharashtra.paths import RAW


def test_archived_programs():
    targets, _ = inventory()
    jan = targets[targets.program.str.endswith("01-2021")]
    assert len(jan) == 10 and jan.ward_files.sum() == 11
    assert jan.expected_rows.sum() == 123777
    assert jan.counting_max.sum() == 302673
    assert jan.possible_truncation.sum() == 1
    assert jan.loc[jan.possible_truncation, "counting_max"].item() == 86836
    assert jan.loc[jan.possible_truncation, "counting_min"].item() == 65535


def test_real_direct_report_is_not_council_evidence():
    path = next((RAW / "sec/ward_seat").glob("*prog375.xls"))
    with pytest.raises(ValueError, match="sarpanch seat"):
        inspect_report(
            path.read_bytes(),
            "GP Khuneshwar Taluka Mohol Dist Solapur Sarpanch "
            "General Election Poll Date 11-09-2024",
            1,
        )


def test_private_intake(tmp_path):
    program = "Example 15-01-2021"
    table = pd.DataFrame(
        {
            "Election Program Name": [program] * 2,
            "District": ["D"] * 2,
            "Taluka": ["B"] * 2,
            "LocalBody Name": ["X"] * 2,
            "Ward No": ["1", "2"],
            "Reservation": ["GEN", "SC"],
            "Male Voters": [42, 88],
            "Ward Name": ["One", "Two"],
        }
    )

    def encode(t):
        return t.to_html(index=False).encode("utf-16")

    data = encode(table)
    digest = hashlib.sha256(data).hexdigest()
    targets = pd.DataFrame([dict(program=program, expected_rows=2)])
    log = pd.DataFrame(
        [
            dict(
                election_programme=program,
                sha256=digest,
                original_filename="archive.xls",
                bytes=len(data),
            )
        ]
    )
    registry = pd.DataFrame(
        [
            dict(
                lbid="001",
                district="D",
                block="B",
                gram_panchayat="x",
                candidate_2021=True,
            )
        ]
    )

    def run():
        return reconcile(tmp_path, targets, log, registry)

    assert run()[0].status.item() == "missing"
    copy = tmp_path / (program + ".xls")
    copy.write_bytes(encode(table.iloc[::-1]))
    assert run()[0].status.item() == "structure_only"
    (tmp_path / "renamed.xls").write_bytes(data)
    summary, output = run()
    assert summary.status.item() == "archived_hash"
    assert output.lbid.item() == "001" and output.source_rows.item() == 2
    assert "Reservation" not in output and "Ward No" not in output
    registry.loc[1] = ["002", "D", "B", "X", False]
    assert run()[1].link.item() == "ambiguous"
    copy.write_bytes(encode(table.assign(Reservation="SC")))
    with pytest.raises(ValueError, match="Conflicting exports"):
        run()
    with pytest.raises(ValueError, match="row count"):
        inspect_report(data, program, 1)

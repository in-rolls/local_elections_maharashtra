"""Reconcile projected workbook dates and check published gazette entries."""

import hashlib
from datetime import date

import pandas as pd
import pdfplumber
import pytest

from local_elections_maharashtra.build.history import add_terms
from local_elections_maharashtra.collect.thane import ORIGINAL, PUBLIC
from local_elections_maharashtra.paths import CHECKS, MANUAL, RELEASE, ROOT


def test_receipts():
    folder = MANUAL / "rti_rosters"
    files = pd.read_csv(folder / "source_inventory.csv")
    assert len(files) == files.sha256.nunique() == 78
    assert files.copies.sum() == 102
    documents = pd.read_csv(folder / "documents.csv")
    assert set(files.loc[files.in_roster_manifest, "sha256"]) == set(documents.sha256)
    assert files.loc[~files.in_roster_manifest, "pages"].sum() == 1482


def test_terms():
    history = pd.read_parquet(CHECKS / "gp_history.parquet")
    terms = pd.read_csv(
        MANUAL / "rti_rosters/workbook_terms.csv", dtype=str, keep_default_na=False
    )
    assert len(terms) == 27933
    indexed = terms[terms.LBID.ne("")].set_index("LBID")
    assert indexed.index.is_unique
    assert len(indexed) == len(history) == 27813
    for r in history.itertuples():
        source = indexed.loc[r.lbid]
        assert r.original_row_number == int(source.original_row_number)
        for prefix, value in (
            ("", r.workbook_expiry_date),
            ("Due", r.workbook_due_expiry_date),
        ):
            day = source[prefix + "ExpiryDate"]
            if not day:
                assert pd.isna(value)
            else:
                assert value.day == int(day)
                assert value.strftime("%B") == source[prefix + "ExpiryMonth"]
                assert value.year == int(source[prefix + "ExpiryYear"])
    assert history.workbook_expiry_date.count() == 27561
    assert history.workbook_due_expiry_date.count() == 27813
    assert history.workbook_expiry_date.eq(history.sec_expiry_date).sum() == 21810
    sample = history.set_index("lbid").loc["25276"]
    assert sample.workbook_expiry_date == date(2021, 7, 15)
    assert sample.sec_expiry_date == date(2027, 10, 9)
    broken = terms.head(2).copy()
    broken.loc[0, "LBID"] = "bad"
    with pytest.raises(ValueError, match="differs"):
        add_terms(
            history.head(2)[["original_row_number", "lbid", "workbook_expiry_year"]],
            broken.to_dict("records"),
        )


def test_printed_sequences():
    for office, last, missing, counts in [
        ("zp_member", 53, {38}, [1, 13, 12, 14, 12]),
        ("block_member", 106, {75, 76}, [9, 14, 14, 15, 14, 14, 15, 9]),
    ]:
        path = RELEASE / "2017" / f"{office}_reservations.parquet"
        df = pd.read_parquet(path).query("district == 'Thane'")
        assert df.constituency_number.tolist() == sorted(
            set(range(1, last + 1)) - missing
        )
        assert df.groupby("source_page").size().tolist() == counts
        assert not df.duplicated(["source_page", "source_table_row"]).any()
        assert df.tier.eq(office).all() and df.record_type.eq("reservation").all()
        source = ROOT / df.source_path.unique().item()
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        assert df.source_sha256.unique().item() == digest
        register = pd.read_csv(MANUAL / "rti_rosters/source_inventory.csv")
        assert (
            register.loc[register.sha256 == ORIGINAL, "filename"].item()
            == "GazetteSearch.pdf"
        )
        seats = df.set_index("constituency_number")
        # Printed column 5, pages 2, 4, 6 and 11. No inference from winner names.
        examples = (
            [(2, 2, "ST", 1), (5, 2, "ST", 0), (37, 4, "BCC", 0), (39, 4, "BCC", 1)]
            if office == "zp_member"
            else [
                (1, 6, "ST", 0),
                (74, 11, "ST", 1),
                (77, 11, "BCC", 0),
                (78, 11, "GEN", 0),
            ]
        )
        for number, page, label, woman in examples:
            r = seats.loc[number]
            assert (r.source_page, r.reserved_caste_local, r.reserved_woman) == (
                page,
                label,
                woman,
            )


def test_public_copy():
    with pdfplumber.open(PUBLIC) as pdf:
        assert len(pdf.pages) == 13
        for page in pdf.pages:
            (table,) = page.find_tables()
            assert all(len(row) == 7 and not any(row[5:]) for row in table.extract())
            left = table.rows[-1].cells[5][0]
            assert not page.within_bbox(
                (left, table.bbox[1], page.width, table.bbox[3])
            ).chars


def test_majalgaon():
    from local_elections_maharashtra.collect.majalgaon import ORIGINAL as source_hash

    original = pd.read_csv(MANUAL / "rti_rosters/source_inventory.csv")
    assert original.loc[original.sha256.eq(source_hash), "pages"].item() == 26
    schedule = pd.read_csv(MANUAL / "majalgaon_2018.csv")
    heads = schedule[schedule.office.eq("gp_head")].set_index("gram_panchayat")
    sec = pd.read_parquet(RELEASE / "sarpanch_results.parquet")
    other = sec[
        (sec.block == "Majalgaon")
        & (sec.district == "Beed")
        & (sec.year == 2018)
        & sec.election_type.eq("General Election")
    ].set_index("gram_panchayat")
    assert len(heads) == len(other) == 8
    for gp, r in heads.iterrows():
        assert other.loc[gp, "reserved_caste_local"].replace(".", "") == r.category
        assert other.loc[gp, "reserved_woman"] == r.women
        assert str(other.loc[gp, "programme_date"]) == "2018-02-25"
    df = pd.read_parquet(RELEASE / "2018/gp_ward_reservations.parquet").query(
        "district == 'Beed'"
    )
    assert df.tier.eq("gp_ward").all() and df.body_type.eq("gram_panchayat").all()
    assert df.schedule_date_raw.eq("27/02/2018").all()
    assert len(df) == 80 and df.reserved_woman.sum() == 44
    assert df.groupby("gp_number").size().tolist() == [9, 17, 11, 11, 7, 11, 7, 7]
    assert df.groupby(["gp_number", "ward_number"]).size().value_counts().to_dict() == {
        3: 20,
        2: 10,
    }
    assert df.source_page.eq(df.original_page - 22).all()
    assert not df.duplicated(["source_page", "source_table_row"]).any()
    # The third member of Pimpri ward 1 appears after the page break.
    cross = df[(df.gp_number == 7) & (df.ward_number == 1)]
    assert cross.source_page.tolist() == [3, 3, 4]
    assert cross.reserved_caste_local.tolist() == ["BCC", "GEN", "GEN"]
    assert cross.reserved_woman.tolist() == [1, 0, 1]
    for r in df.itertuples():
        row = schedule.loc[
            (schedule.original_page == r.original_page)
            & (schedule.row_on_page == r.source_table_row)
        ].squeeze()
        assert (row.gram_panchayat, row.ward, row.category, row.women) == (
            r.gram_panchayat,
            r.ward_number,
            r.reserved_caste_local,
            r.reserved_woman,
        )


def test_majalgaon_2017():
    df = pd.read_parquet(RELEASE / "2017/gp_ward_reservations.parquet").query(
        "district == 'Beed'"
    )
    assert len(df) == 674
    assert not df.duplicated(["source_page", "source_table_row"]).any()
    assert (df.original_page == df.source_page + 1).all()
    assert df.groupby("schedule_date_raw").gp_number.nunique().tolist() == [44, 34]
    assert df.groupby("schedule_date_raw").size().tolist() == [358, 316]
    assert df.groupby(["schedule_date_raw", "gp_number", "ward_number"]).ngroups == 252
    assert df.reserved_caste_local.value_counts().to_dict() == dict(
        GEN=373, BCC=174, SC=123, ST=4
    )
    assert df.reserved_woman.sum() == 370
    raw = pd.read_csv(MANUAL / "majalgaon_2017.csv")
    heads = raw.query("office=='gp_head' and schedule_date_raw=='27/12/2017'")
    sec = pd.read_parquet(RELEASE / "sarpanch_results.parquet")
    dec = sec.query("district=='Beed' and block=='Majalgaon' and year==2017")
    both = heads.merge(dec, on="gram_panchayat", validate="1:1")
    assert len(both) == len(heads) == len(dec) == 34
    assert both.programme_date.astype(str).eq("2017-12-26").all()
    assert both.category.eq(
        both.reserved_caste_local.str.replace(".", "", regex=False)
    ).all()
    gaps = both[both.women != both.reserved_woman]
    assert gaps.gram_panchayat.tolist() == ["Talewadi"]
    assert (gaps.women.item(), gaps.reserved_woman.item()) == (0, 1)


def test_original_counts(tmp_path):
    from local_elections_maharashtra.collect.rti_sources import original_counts

    files = [{"path": "a", "sha256": "x"}, {"path": "b", "sha256": "y"}]
    manifest = tmp_path / "paths.csv"
    header = "original_path,retained_path,sha256\n"
    rows = "a,a,x\nb,b,y\nold/a,a,x\n"
    manifest.write_text(header + rows)
    assert original_counts(files, manifest) == {"x": 2, "y": 1}
    for bad in [rows + "a,a,x\n", rows + "c,b,x\n", rows.replace("b,b,y\n", "")]:
        manifest.write_text(header + bad)
        with pytest.raises(ValueError):
            original_counts(files, manifest)

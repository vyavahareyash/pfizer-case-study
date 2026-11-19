import pandas as pd

from eda.common import fy_quarter, parse_dates, to_number


def test_parse_dates_reads_all_three_export_formats_as_day_first():
    s = pd.Series(
        ["01-04-2024", "2024-04-01", "01-Apr-2024", "05-03-2025", "", "31/12/2024"]
    )
    out = parse_dates(s)
    assert (out[:3] == pd.Timestamp("2024-04-01")).all()
    assert out[3] == pd.Timestamp("2025-03-05")  # 5 March, not 3 May
    assert out[4:].isna().all()  # blank and unknown formats are not guessed


def test_to_number_strips_commas_and_keeps_blanks_empty():
    out = to_number(pd.Series(["3,936.80", "4558.4", ""]))
    assert out[0] == 3936.8 and out[1] == 4558.4 and pd.isna(out[2])


def test_fy_quarter_uses_indian_financial_year():
    d = pd.Series(
        pd.to_datetime(["2024-04-01", "2024-12-31", "2025-03-31", "2025-04-01"])
    )
    assert fy_quarter(d).tolist() == ["FY25Q1", "FY25Q3", "FY25Q4", "FY26Q1"]

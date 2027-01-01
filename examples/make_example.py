"""Write a small denial file with a year of months and one of every problem.

    python examples/make_example.py
    python -m denialtrend examples/denials.csv --as-of 2027-01-01
"""

from __future__ import annotations

import csv
import pathlib

COLUMNS = ["claim_id", "denial_date", "carc", "group", "payer", "denied_amount",
           "recovered_amount", "status", "note"]

# Six months of denials for two payers. CARC 45 (charge exceeds fee schedule)
# climbs month on month so the trend alert has something to find, CARC 16
# (claim lacks information) stays flat, and the last rows carry the problems:
# an unknown CARC, a bad group code, a negative amount, a zero amount, a
# recovery bigger than the denial, a duplicate row, a date that will not parse
# and a missing amount. October is left out on purpose, to show the month gap.
ROWS = [
    ["D1001", "2026-08-04", "45", "CO", "Aetna", "1200.00", "0", "open", ""],
    ["D1002", "2026-08-11", "16", "CO", "Aetna", "640.00", "0", "open", ""],
    ["D1003", "2026-08-19", "18", "CO", "BCBS", "320.00", "320.00", "paid", "duplicate filed twice"],

    ["D1004", "2026-09-02", "45", "CO", "Aetna", "1450.00", "0", "appealed", ""],
    ["D1005", "2026-09-15", "16", "CO", "Aetna", "610.00", "0", "open", ""],
    ["D1006", "2026-09-22", "197", "CO", "BCBS", "980.00", "0", "open", "auth missing"],

    ["D1007", "2026-11-03", "45", "CO", "Aetna", "1900.00", "0", "appealed", ""],
    ["D1008", "2026-11-12", "16", "CO", "Aetna", "655.00", "0", "open", ""],
    ["D1009", "2026-11-20", "197", "CO", "BCBS", "1420.00", "0", "open", ""],

    ["D1010", "2026-12-02", "45", "CO", "Aetna", "2350.00", "500.00", "paid", "part recovered"],
    ["D1011", "2026-12-09", "16", "CO", "Aetna", "648.00", "0", "open", ""],
    ["D1012", "2026-12-14", "197", "CO", "BCBS", "1610.00", "0", "open", ""],
    ["D1013", "2026-12-18", "252", "CO", "BCBS", "275.00", "0", "open", "records requested"],

    ["D1014", "2027-01-05", "45", "CO", "Aetna", "3600.00", "0", "open", ""],
    ["D1015", "2027-01-08", "16", "CO", "Aetna", "662.00", "0", "open", ""],
    ["D1016", "2027-01-12", "197", "CO", "BCBS", "2200.00", "0", "open", ""],
    ["D1017", "2027-01-15", "252", "CO", "BCBS", "410.00", "0", "open", ""],
    ["D1018", "2027-01-19", "45", "PR", "Aetna", "180.00", "0", "open", "patient responsibility"],

    ["D1019", "2027-01-21", "999", "CO", "Aetna", "520.00", "0", "open", "code outside the common list"],
    ["D1020", "2027-01-22", "16", "ZZ", "Aetna", "300.00", "0", "open", "group code typed wrong"],
    ["D1021", "2027-01-23", "16", "CO", "Aetna", "-75.00", "0", "open", "negative amount"],
    ["D1022", "2027-01-24", "18", "CO", "BCBS", "0", "0", "closed", "no dollars on the denial"],
    ["D1023", "2027-01-25", "197", "CO", "BCBS", "400.00", "650.00", "paid", "recovered more than denied"],
    ["D1018", "2027-01-19", "45", "PR", "Aetna", "180.00", "0", "open", "same line entered twice"],
    ["D1027", "2027-01-27", "A12", "CO", "Aetna", "260.00", "0", "open", "CARC typed with a letter"],
    ["D1025", "not a date", "16", "CO", "Aetna", "500.00", "0", "open", "date typed wrong"],
    ["D1026", "2027-01-28", "16", "CO", "Aetna", "", "0", "open", "amount left blank"],
]


def main() -> int:
    target = pathlib.Path(__file__).with_name("denials.csv")
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(ROWS)
    print(f"wrote {target} ({len(ROWS)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

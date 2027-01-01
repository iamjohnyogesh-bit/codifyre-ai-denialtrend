# denialtrend

Where denial dollars are going, month by month, and what changed.

A denial report tells you what was denied this month. It does not tell you that CARC 45 has doubled since November, that October has no denials in the file at all, or that the code you keep appealing now costs more than the one you fixed. `denialtrend` reads a plain CSV of denial lines, rolls it up by month and by code, and points at the movers.

Built by [Codifyre AI](https://codifyre.ai).

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-denialtrend.git
cd codifyre-ai-denialtrend
python -m pip install -e .

# six months of denials with one of every problem in it
python examples/make_example.py

python -m denialtrend examples/denials.csv --as-of 2027-01-01
```

Real output on the generated example file:

```
denialtrend 1.0.0  as of 2027-01-01
27 denials, $23,195.00 denied, $1,470.00 recovered (6.3%)
5 errors, 4 warnings, 18 clean rows
verdict: fix the errors first

month      denials     denied   recovered   recovery
2026-08        3   $2,160.00     $320.00     14.8%
2026-09        3   $3,040.00       $0.00      0.0%
2026-11        3   $3,975.00       $0.00      0.0%
2026-12        4   $4,883.00     $500.00     10.2%
2027-01       13   $8,637.00     $650.00      7.5%

top codes by denied dollars
    45    7 lines  $10,860.00    up  Charge exceeds fee schedule or contracted amount
   197    5 lines   $6,610.00    up  Precertification absent for this provider type
    16    9 lines   $3,940.00    up  Claim lacks information
   252    2 lines     $685.00    up  An attachment or report is required
   999    1 line     $520.00    up  unknown code
    18    2 lines     $320.00  flat  Duplicate claim or service
   A12    1 line     $260.00    up  unknown code

what changed
  warning a month with no denials in the range: no denials in 2026-10 between the first and last month on the file
  warning a code whose denied dollars jumped: CARC 45 (Charge exceeds fee schedule or contracted amount) denied dollars moved 69% month on month, 1,610.00 more, 10,860.00 in total
  warning a code whose denied dollars jumped: CARC 197 (Precertification absent for this provider type) denied dollars moved 61% month on month, 990.00 more, 6,610.00 in total
  warning a code whose denied dollars jumped: CARC 16 (Claim lacks information) denied dollars moved 37% month on month, 239.00 more, 3,940.00 in total
```

Exit codes: `0` no errors, `1` findings at or above `--fail-on`, `2` the file could not be read.

## Input format

One row per denied line.

| column | needed | example | notes |
| --- | --- | --- | --- |
| `claim_id` | yes | `D1001` | your claim or encounter id |
| `denial_date` | yes | `2026-11-03` | `YYYY-MM-DD`, `MM/DD/YYYY`, or `YYYY-MM` for a month |
| `carc` | yes | `45` | the claim adjustment reason code |
| `denied_amount` | yes | `1200.00` | `$1,200.50` and `(75.00)` are read |
| `group` | no | `CO` | CO, PR, OA or PI |
| `payer` | no | `Aetna` | carried through to the output |
| `recovered_amount` | no | `500.00` | what came back after appeal or rebill |
| `status` | no | `open` | carried through to the output |
| `note` | no | `auth missing` | carried through to the output |

## What it works out

- **Month by month**: denials, dollars denied, dollars recovered, and the recovery rate.
- **Codes by denied dollars**: the CARCs carrying the money, with a month-on-month change and a trend.
- **What changed**: a month with no denials inside the range, and any code whose denied dollars grew by more than `--alert-pct` (default 25%) while sitting above `--min-dollars` (default 1,000).

## What it checks

| rule | severity | what it catches |
| --- | --- | --- |
| `bad_date` | error | a denial date that will not parse |
| `bad_carc` | error | missing, or a CARC that is not a number |
| `carc_unknown` | warning | a CARC outside the built-in list; it still counts in every total |
| `bad_group` | warning | a group code that is not CO, PR, OA or PI |
| `amount_missing` | error | a denied or recovered amount that will not parse |
| `amount_negative` | error | a negative denied amount |
| `zero_amount` | warning | a denial with no dollars on it |
| `recovered_gt_denied` | error | recovered more than was denied |
| `duplicate_row` | warning | the same claim, code and date twice |
| `month_gap` | warning | a month with no denials between the first and last month |
| `trend_alert` | warning | a code whose denied dollars jumped |

## Other output

```bash
# machine readable
python -m denialtrend denials.csv --format json > denials.json
python -m denialtrend denials.csv --format csv  > denials.csv.out

# a dashboard you can open or attach to an email
python -m denialtrend denials.csv --html dashboard.html

# tighten the alert for a review meeting
python -m denialtrend denials.csv --alert-pct 10 --min-dollars 500

# a gate in a script: fail on warnings too, print nothing on success
python -m denialtrend denials.csv --fail-on warning --quiet

# the CARC list this tool knows
python -m denialtrend --list-carcs
```

The dashboard is one self-contained file, light by default with a dark toggle, and no network calls except the font.

## What it does not do

- It does not read an 835 or a remit file. It reads the CSV you export from one.
- The reasons it prints for a CARC are short working labels, not the official CARC wording.
- **The CARC table is 47 codes, not the full published set.** It holds the codes a biller meets most often, with the plain-English reason for each. It is not the complete CARC list, it is not a coding authority, and it does not replace the payer's own remittance advice. A code outside the 47 is still counted in every total and printed as `unknown code`, so a row never silently disappears; the tool tells you it saw the code and did not recognise it. `python -m denialtrend --list-carcs` prints exactly what is in the table.
- It does not decide why a denial happened or whether an appeal is worth it. It shows the money and the movement; the reason still needs a human read.
- Month-on-month is the latest month on the file against the one before it. A payer that posts late can make the last month look like a jump.

## Tests

```bash
python -m unittest discover -s tests -t .
```

116 tests, standard library only, no network.

## License

MIT, Copyright (c) 2026 Yogesh Ramasubbu. See [LICENSE](LICENSE).

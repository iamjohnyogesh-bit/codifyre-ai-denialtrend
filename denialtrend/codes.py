"""Reference tables for denial analysis."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

# Group codes that carry a denial on an 835 or a remit.
GROUP_CODES: Dict[str, str] = {
    "CO": "Contractual obligation",
    "PR": "Patient responsibility",
    "OA": "Other adjustment",
    "PI": "Payer initiated reduction",
}

# Common claim adjustment reason codes, with the short reason a biller uses.
# Anything not here still counts in the numbers; it is only flagged so nobody
# assumes the list is complete.
CARC_REASONS: Dict[str, str] = {
    "1": "Deductible",
    "2": "Coinsurance",
    "3": "Copay",
    "4": "Procedure code inconsistent with modifier",
    "5": "Procedure code inconsistent with place of service",
    "6": "Procedure code inconsistent with patient age",
    "7": "Procedure code inconsistent with diagnosis",
    "8": "Procedure code inconsistent with provider type",
    "9": "Patient enrolled in a managed care plan",
    "10": "Service not covered, diagnosis",
    "11": "Diagnosis inconsistent with procedure",
    "12": "Diagnosis required",
    "13": "Missing patient's signature",
    "14": "Missing provider's signature",
    "15": "Missing authorization number",
    "16": "Claim lacks information",
    "17": "Requested information not provided",
    "18": "Duplicate claim or service",
    "19": "Claim denied, wrong payer",
    "20": "Service not covered by this payer",
    "21": "Service not covered, notice given",
    "22": "Service not covered, not a benefit",
    "23": "Service not covered, prior process",
    "24": "Service not covered, not medically necessary",
    "25": "Payment adjusted, coverage terminated",
    "26": "Expenses incurred after coverage terminated",
    "27": "Expenses incurred before coverage began",
    "28": "Coverage not in effect",
    "29": "Time limit for filing expired",
    "31": "Patient cannot be identified",
    "32": "Patient not covered for this service",
    "45": "Charge exceeds fee schedule or contracted amount",
    "49": "Non-covered, not a benefit",
    "50": "Not deemed a medical necessity",
    "51": "Precertification or authorization absent",
    "96": "Non-covered charge",
    "97": "Benefit included in payment of another service",
    "109": "Claim not covered by this payer or contractor",
    "119": "Benefit maximum for this time period reached",
    "131": "Claim specific negotiated discount",
    "151": "Charge included in payment of another service",
    "177": "Invalid or missing NDC",
    "181": "Procedure code invalid on the date of service",
    "197": "Precertification absent for this provider type",
    "204": "Service, equipment or drug not on the covered list",
    "234": "Procedure not paid separately",
    "252": "An attachment or report is required",
}

# This is a working list of common claim adjustment reason codes, not the whole
# published set. Real remits carry codes outside it, plus local payer variants
# and free text, so an unknown code is counted in every number and flagged as
# unknown rather than dropped or guessed at.
KNOWN_CARC_COUNT = len(CARC_REASONS)


def carc_reason(code: str) -> Optional[str]:
    return CARC_REASONS.get((code or "").strip().upper())


def group_label(code: str) -> Optional[str]:
    return GROUP_CODES.get((code or "").strip().upper())


def is_known_group(code: str) -> bool:
    return group_label(code) is not None


def all_group_codes() -> List[Tuple[str, str]]:
    return sorted(GROUP_CODES.items())

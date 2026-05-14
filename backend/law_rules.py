"""Traffic law metadata used in reports and violation records."""

HELMET_VIOLATION = {
    "violation_type": "no_helmet",
    "display_name": "Riding without protective headgear",
    "law_section": "Motor Vehicles Act, 1988 - Sections 129 and 194D",
    "law_description": (
        "Section 129 requires protective headgear for motorcycle riders and "
        "pillion riders. Section 194D prescribes the penalty for contravention."
    ),
    "fine_amount": 1000,
    "currency": "INR",
    "penalty_note": "May include licence disqualification for three months.",
}
def get_violation_law(violation_type: str) -> dict:
    """Return law metadata for a supported violation type."""
    if violation_type == "no_helmet":
        return HELMET_VIOLATION.copy()
    return {
        "violation_type": violation_type,
        "display_name": violation_type.replace("_", " ").title(),
        "law_section": "N/A",
        "law_description": "No legal rule configured for this violation type.",
        "fine_amount": 0,
        "currency": "INR",
        "penalty_note": "",
    }

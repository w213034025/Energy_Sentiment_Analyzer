def validate_payload(record: dict) -> tuple[bool, str]:
    """
    Validates incoming news wire records.
    Returns (is_valid, reason).
    """
    headline = str(record.get("headline", "")).strip()
    source = str(record.get("source", "")).strip()
    credibility = record.get("credibility_weight", None)

    if not headline or len(headline) < 15 or headline.endswith("..."):
        return False, "Incomplete or truncated headline payload"
    if not source or credibility is None or float(credibility) < 0.5:
        return False, "Source credibility rating unverified"
    return True, "Valid"

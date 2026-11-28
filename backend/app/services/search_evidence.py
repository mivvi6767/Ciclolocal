from app.schemas import DiscoveryOutcome, Recommendations

GAP_OUTCOMES = {"no_suitable_option", "outside_budget"}


def classify(result: Recommendations) -> DiscoveryOutcome:
    if result.coverage:
        if result.coverage.status in {"ambiguous", "unverified"}:
            return "location_unresolved"
        if result.is_sample and not result.coverage.sample_regions:
            return "limited_coverage"
    if result.matches:
        return "suitable"
    if result.budget_conversion_unavailable:
        return "unknown"
    if any(set(option.reasons) <= {"over_budget", "care_available"} for option in result.over_budget):
        return "outside_budget"
    if any(option.stock_status in {"unknown", "outdated"} for option in result.verify_first):
        return "availability_unknown"
    if any(
        option.stock_status == "insufficient"
        and set(option.reasons) <= {"stock_insufficient", "care_available"}
        for option in result.verify_first
    ):
        return "no_suitable_option"
    if not (result.verify_first or result.over_budget):
        return "limited_coverage"
    return "unknown"

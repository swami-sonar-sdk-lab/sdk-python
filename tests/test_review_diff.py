from uuid import uuid4

from proofline import CustomerFinding, FindingMatch, diff_findings
from proofline._generated.types import UNSET, Unset


def finding(
    fingerprint: str | None | Unset = UNSET,
    severity: str = "WARNING",
) -> CustomerFinding:
    return CustomerFinding(
        claim="A sample row is formatted incorrectly",
        comment_reactions=[],
        evidence_refs=[],
        id=uuid4(),
        impact="Report output is harder to read",
        lifecycle_state="NEW",
        risk_domain="correctness",
        rule_refs=[],
        severity=severity,
        symbols=[],
        finding_fingerprint=fingerprint,
    )


def test_pairs_unique_fingerprints_despite_changed_occurrence_ids_and_severity() -> None:
    older = finding("carry")
    newer = finding("carry", severity="SERIOUS")
    old_only, new_only = finding("old"), finding("new")
    delta = diff_findings(iter((old_only, older)), iter((new_only, newer)))
    assert older.id != newer.id
    assert delta.matched == (FindingMatch(older, newer),)
    assert delta.only_before == (old_only,)
    assert delta.only_after == (new_only,)
    assert not delta.uncomparable_before
    assert not delta.uncomparable_after


def test_legacy_and_duplicate_fingerprints_are_uncorrelated_on_both_sides() -> None:
    missing, null, blank = finding(), finding(None), finding("  ")
    duplicate_a, duplicate_b, ambiguous = finding("x"), finding("x"), finding("x")
    delta = diff_findings((missing, duplicate_a, duplicate_b), (null, ambiguous, blank))
    assert delta.uncomparable_before == (missing, duplicate_a, duplicate_b)
    assert delta.uncomparable_after == (null, ambiguous, blank)
    assert not delta.matched
    assert not delta.only_before
    assert not delta.only_after


def test_duplicate_in_after_prevents_matching_and_match_order_uses_before() -> None:
    first, second, amb = finding("a"), finding("b"), finding("dup")
    new_first, new_second = finding("a"), finding("b")
    dup_1, dup_2 = finding("dup"), finding("dup")
    delta = diff_findings((first, second, amb), (dup_1, new_second, dup_2, new_first))
    assert delta.matched == (FindingMatch(first, new_first), FindingMatch(second, new_second))
    assert delta.uncomparable_before == (amb,)
    assert delta.uncomparable_after == (dup_1, dup_2)


def test_empty_snapshots_and_opaque_fingerprints() -> None:
    assert not diff_findings([], []).matched
    lower, upper = finding("x"), finding("X")
    delta = diff_findings((lower,), (upper,))
    assert delta.only_before == (lower,)
    assert delta.only_after == (upper,)

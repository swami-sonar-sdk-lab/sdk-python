"""Compare two finding snapshots without treating missing evidence as a fix."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from ._generated.models.customer_finding import CustomerFinding


@dataclass(frozen=True)
class FindingMatch:
    """A unique fingerprint observed in both snapshots."""

    before: CustomerFinding
    after: CustomerFinding


@dataclass(frozen=True)
class FindingDiff:
    """Comparison within a single pull request and the same assessment scope.

    Only-before does not mean fixed; only-after does not mean newly introduced.
    Unmatched legacy or ambiguous findings are kept in the uncomparable groups.
    """

    matched: tuple[FindingMatch, ...]
    only_before: tuple[CustomerFinding, ...]
    only_after: tuple[CustomerFinding, ...]
    uncomparable_before: tuple[CustomerFinding, ...]
    uncomparable_after: tuple[CustomerFinding, ...]


def _fingerprint(finding: CustomerFinding) -> str | None:
    value = finding.finding_fingerprint
    return value if isinstance(value, str) and value.strip() else None


def diff_findings(
    before: Iterable[CustomerFinding], after: Iterable[CustomerFinding]
) -> FindingDiff:
    """Compare same-scope findings by the server's opaque fingerprint.

    Refuse to match blank or duplicate fingerprints. Preserve input order within
    each output group, using before order for matches. Occurrence IDs, claims
    and severity are never used as substitute identities.
    """
    before_rows = [(finding, _fingerprint(finding)) for finding in before]
    after_rows = [(finding, _fingerprint(finding)) for finding in after]
    before_counts = Counter(key for _, key in before_rows if key is not None)
    after_counts = Counter(key for _, key in after_rows if key is not None)
    ambiguous = {key for key, count in before_counts.items() if count > 1}
    ambiguous.update(key for key, count in after_counts.items() if count > 1)
    comparable_after = {
        key: finding for finding, key in after_rows if key is not None and key not in ambiguous
    }
    matched: list[FindingMatch] = []
    only_before: list[CustomerFinding] = []
    uncomparable_before: list[CustomerFinding] = []
    for finding, key in before_rows:
        if key is None or key in ambiguous:
            uncomparable_before.append(finding)
        elif key in comparable_after:
            matched.append(FindingMatch(finding, comparable_after[key]))
        else:
            only_before.append(finding)
    return FindingDiff(
        matched=tuple(matched),
        only_before=tuple(only_before),
        only_after=tuple(
            finding
            for finding, key in after_rows
            if key is not None and key not in ambiguous and key not in before_counts
        ),
        uncomparable_before=tuple(uncomparable_before),
        uncomparable_after=tuple(
            finding for finding, key in after_rows if key is None or key in ambiguous
        ),
    )

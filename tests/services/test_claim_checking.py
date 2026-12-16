"""Tests for flagging cited sentences that may not match their sources."""

import pytest

from app.models import CitationWarning, Passage
from app.services.claim_checking import check_claims

CONTENT = """The 18 MeV protons were degraded using a stack of
aluminium foils. The molar mass was 99.901(20) g/mol, charac-
terized with ICP-MS at the University of Bern. An N-
type HPGe detector was used. Eight technologies, including
AC-LGADs, were tested with 1,250 events at energy 𝐸𝐶𝑀 and 7.87 MeV of 100Mo."""

SOURCES = [
    Passage("S1", 1, "paper.pdf", "2. Setup", (1,), CONTENT),
    Passage("S2", 2, "other.pdf", None, (4,), "The Oslo method was used with TALYS 2.0."),
]


def missing(text: str) -> list[str]:
    """Return everything flagged in a text."""
    return [item for warning in check_claims(text, SOURCES) for item in warning.missing]


@pytest.mark.parametrize(
    "text",
    [
        "The protons had 18 MeV [S1].",
        "The material used was aluminium. [S1]",
        "The molar mass was 99.901 g/mol, or about 99.9 [S1].",
        "It was Characterized at the University of Bern [S1].",  # Split across lines in the source.
        "An N-type HPGe detector was used [S1].",
        "It tested 8 technologies, such as an AC-LGAD [S1].",
        "There were 1250 events, or 1,250 [S1].",
        "The energy ECM was about 7.9 MeV [S1].",
        "The target was Mo-100 [S1].",
        "1. The protons had 18 MeV [S1].\n2. Aluminium foils were used [S1].",
        "It used TALYS 2.0 and 18 MeV protons [S1, S2].",
        "Results: However, foils were used [S1].",
    ],
)
def test_supported_sentence_is_not_flagged(text: str) -> None:
    assert missing(text) == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("The protons had 30 MeV [S1].", ["30"]),
        ("The protons had 30 MeV. [S1]", ["30"]),
        ("The molar mass was 95.901 g/mol [S1].", ["95.901"]),
        ("It was measured at CERN [S1].", ["CERN"]),
        ("It was measured in Zurich in 2020 [S1].", ["2020", "Zurich"]),
        ("It used TALYS [S1].", ["TALYS"]),  # Only the other source mentions it.
    ],
)
def test_unsupported_number_or_name_is_flagged(text: str, expected: list[str]) -> None:
    assert missing(text) == expected


def test_warning_names_only_the_sentence_at_fault() -> None:
    text = "The protons had 18 MeV [S1]. The method used 5 models [S2]. Foils were used [S1]."

    assert check_claims(text, SOURCES) == [CitationWarning("The method used 5 models.", ["S2"], ["5"])]


def test_sentence_without_a_citation_is_not_checked() -> None:
    assert check_claims("It cost 99 dollars. The protons had 18 MeV [S1].", SOURCES) == []

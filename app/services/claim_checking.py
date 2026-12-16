"""Flags cited sentences whose numbers or names do not appear in their sources.

This is a quick text comparison, not proof. It cannot notice reversed meanings or wrong
ordinary words, and a flagged sentence may still be correct, so results are warnings.
"""

import logging
import re
import unicodedata
from collections.abc import Sequence
from decimal import Decimal

from app.models import CitationWarning, Passage

logger = logging.getLogger(__name__)

_CITATION = re.compile(r"\s*\[S\d+(?:\s*,\s*S\d+)*\]")
# A citation may follow the full stop, as in "It is 18 MeV. [S1]", and stays with its sentence.
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[^\Wa-z_])|(?<=\])\s+(?=[A-Z])|\n+(?!\s*\[S\d)")
_LIST_MARKER = re.compile(r"^\s*(?:\d{1,2}[.)]|[-*•])\s+")
_SUPERSCRIPT = re.compile(r"[⁰¹²³⁴-⁹]+")
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_LINE_HYPHEN = re.compile(r"(?<=\w)-[ \t]*\n\s*(?=\w)")
_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_WORD = re.compile(r"[^\W\d_]+")
_MIN_NAME_LENGTH = 3  # Shorter ones are mostly chemical symbols, which are written in many ways.
_NUMBER_WORDS = {
    word: Decimal(value)
    for value, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve".split()
    )
}


def check_claims(text: str, sources: Sequence[Passage]) -> list[CitationWarning]:
    """Return a warning for each cited sentence with a number or name its sources lack.

    Sentences without a citation are not checked.

    Args:
        text: An answer whose citations are already known to exist.
        sources: The passages it cites.
    """
    passages = {passage.source_id: passage for passage in sources}
    warnings: list[CitationWarning] = []
    for sentence in _SENTENCE_BREAK.split(text):
        cited = [
            source_id
            for source_id in dict.fromkeys(re.findall(r"S\d+", " ".join(_CITATION.findall(sentence))))
            if source_id in passages
        ]
        if not cited:
            continue
        claim = _LIST_MARKER.sub("", _CITATION.sub("", sentence)).strip()
        missing = _find_missing(claim, [passages[source_id] for source_id in cited])
        if missing:
            warnings.append(CitationWarning(claim, cited, missing))
    if warnings:
        logger.warning("%d cited sentences may not match their sources", len(warnings))
    return warnings


def _find_missing(claim: str, sources: Sequence[Passage]) -> list[str]:
    """Return the claim's numbers and names that none of the sources contain."""
    source_text = "\n".join(f"{p.file_name}\n{p.section or ''}\n{p.content}" for p in sources)
    # A hyphen at the end of a line may split a word or belong to it, so accept both readings.
    source_text = _normalize(f"{source_text}\n{_LINE_HYPHEN.sub('', source_text)}")
    words = {_stem(word) for word in _WORD.findall(source_text)}
    numbers = {Decimal(number) for number in _NUMBER.findall(source_text)}
    numbers |= {value for word, value in _NUMBER_WORDS.items() if _stem(word) in words}

    claim = _normalize(claim)
    missing = [number for number in _NUMBER.findall(claim) if not _has_number(Decimal(number), numbers)]
    missing += [name for name in _names(claim) if _stem(name) not in words]
    return list(dict.fromkeys(missing))


def _normalize(text: str) -> str:
    """Use plain characters, so that ``𝐸`` matches ``E`` and ``1,000`` matches ``1000``."""
    text = _SUPERSCRIPT.sub(lambda match: f" {match[0]}", text)  # Keep 10⁵ from becoming 105.
    return _THOUSANDS.sub("", unicodedata.normalize("NFKC", text))


def _has_number(number: Decimal, available: set[Decimal]) -> bool:
    """Return whether a number is available, exactly or after rounding to the same precision."""
    return any(number == other or number == round(other, -number.as_tuple().exponent) for other in available)


def _names(claim: str) -> list[str]:
    """Return words that look like names: capitalized inside the sentence, or with later capitals."""
    return [
        match[0]
        for match in _WORD.finditer(claim)
        if len(match[0]) >= _MIN_NAME_LENGTH
        and (match[0][1:] != match[0][1:].lower() or (match[0][0].isupper() and _is_inside(claim, match.start())))
    ]


def _is_inside(claim: str, position: int) -> bool:
    """Return whether a word comes after another word, rather than starting a sentence or clause."""
    before = claim[:position].rstrip(" \"'“‘*(")
    return bool(before) and before[-1] not in ".!?:"


def _stem(word: str) -> str:
    """Ignore case and a plural ``s`` when comparing words."""
    return word.casefold().removesuffix("s")

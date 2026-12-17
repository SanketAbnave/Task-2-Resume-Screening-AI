"""Rule-based extraction of skills, contact details and experience."""
import json
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

TAXONOMY_PATH = Path(__file__).resolve().parents[1] / "data" / "skills.json"


@lru_cache
def _patterns() -> dict:
    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    out = {}
    for group in taxonomy.values():
        for skill, aliases in group.items():
            terms = sorted([skill, *aliases], key=len, reverse=True)
            alt = "|".join(r"\s+".join(map(re.escape, t.split())) for t in terms)
            # Custom boundaries: \b breaks on C++, C#, and would find Java in JavaScript
            flags = 0 if len(skill) == 1 else re.I
            out[skill] = re.compile(rf"(?<![\w+#&])(?:{alt})(?![\w+#&])", flags)
    return out


def all_skills() -> list[str]:
    return sorted(_patterns())


def extract_skills(text: str) -> set[str]:
    return {skill for skill, pat in _patterns().items() if pat.search(text)}


def extract_email(text: str) -> str:
    m = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)
    return m.group() if m else ""


def extract_phone(text: str) -> str:
    m = re.search(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", text)
    return m.group() if m else ""


def extract_name(text: str, fallback: str) -> str:
    for line in text.splitlines()[:5]:
        line = line.strip()
        words = line.split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[^\W\d_]+\.?", w) for w in words):
            if line.lower() not in {"curriculum vitae", "professional summary"}:
                return line.title()
    return Path(fallback).stem.replace("_", " ").title()


def extract_experience(text: str) -> float:
    """Years of experience: the largest explicit claim, e.g. '3.5 years of experience'."""
    pat = r"(\d{1,2}(?:\.\d)?)\+?\s*(?:years?|yrs?)\.?\s+(?:of\s+)?(?:\w+\s+){0,3}?experience"
    values = [float(x) for x in re.findall(pat, text, re.I) if float(x) <= date.today().year - 1970]
    return max(values, default=0.0)

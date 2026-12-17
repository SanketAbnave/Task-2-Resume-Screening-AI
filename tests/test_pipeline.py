from pathlib import Path

import pytest

from src.extractor import extract_email, extract_experience, extract_skills
from src.parser import extract_text
from src.ranker import rank


@pytest.mark.parametrize("text,expected", [
    ("I know JavaScript", {"JavaScript"}),
    ("Java and C++", {"Java", "C++"}),
    ("sklearn, postgres", {"Scikit-learn", "PostgreSQL"}),
    ("Skills: R, SQL", {"R", "SQL"}),
    ("R&D department", set()),
    ("Power\nBI reports", {"Power BI"}),
])
def test_skills(text, expected):
    assert extract_skills(text) == expected


def test_fields():
    assert extract_email("mail: a.b@x.co.in") == "a.b@x.co.in"
    assert extract_experience("3.5 years of experience") == 3.5
    assert extract_experience("fresher") == 0


def test_bad_files():
    with pytest.raises(ValueError):
        extract_text("a.exe", b"x")
    with pytest.raises(ValueError):
        extract_text("a.txt", b"   ")


def test_ranking():
    folder = Path(__file__).parents[1] / "samples"
    resumes = {p.name: extract_text(p.name, p.read_bytes()) for p in (folder / "resumes").iterdir()}
    jd = (folder / "job_description.txt").read_text()
    df = rank(resumes, jd, extract_skills(jd), set(), min_years=1)
    assert df.iloc[0]["Candidate"] == "Aarav Sharma"
    assert df.iloc[1]["Candidate"] == "Priya Nair"
    assert df["Score"].between(0, 100).all()


def test_no_criteria():
    with pytest.raises(ValueError):
        rank({"a.txt": "Python"}, "", set(), set())

"""Score and rank resumes against a job description."""
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from . import extractor as ex

DEFAULT_WEIGHTS = {"required": 0.55, "preferred": 0.15, "similarity": 0.20, "experience": 0.10}


def text_similarity(jd: str, texts: list[str]) -> list[float]:
    if not jd.strip() or not texts:
        return [0.0] * len(texts)
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    try:
        m = vec.fit_transform([jd, *texts])
    except ValueError:  # nothing but stop words
        return [0.0] * len(texts)
    return cosine_similarity(m[0], m[1:])[0].clip(0, 1).tolist()


def rank(resumes: dict[str, str], jd: str, required: set[str], preferred: set[str],
         min_years: float = 0, weights: dict | None = None) -> pd.DataFrame:
    w = dict(weights or DEFAULT_WEIGHTS)
    preferred = preferred - required
    # A criterion that wasn't specified shouldn't give or cost anyone points
    active = {"required": bool(required), "preferred": bool(preferred),
              "similarity": bool(jd.strip()), "experience": min_years > 0}
    w = {k: v if active[k] else 0 for k, v in w.items()}
    total = sum(w.values())
    if not total:
        raise ValueError("Add a job description or skills, and give them a non-zero weight")

    sims = text_similarity(jd, list(resumes.values()))
    rows = []
    for (file, text), sim in zip(resumes.items(), sims):
        skills = ex.extract_skills(text)
        years = ex.extract_experience(text)
        parts = {
            "required": len(skills & required) / len(required) if required else 0,
            "preferred": len(skills & preferred) / len(preferred) if preferred else 0,
            "similarity": sim,
            "experience": min(years / min_years, 1) if min_years else 0,
        }
        rows.append({
            "Candidate": ex.extract_name(text, file),
            "Score": round(100 * sum(w[k] * parts[k] for k in w) / total, 1),
            "Required %": round(100 * parts["required"]),
            "Preferred %": round(100 * parts["preferred"]),
            "Similarity %": round(100 * sim, 1),
            "Years": years,
            "Matched": ", ".join(sorted(skills & (required | preferred))),
            "Missing": ", ".join(sorted(required - skills)),
            "All skills": ", ".join(sorted(skills)),
            "Email": ex.extract_email(text),
            "Phone": ex.extract_phone(text),
            "File": file,
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.sort_values(["Score", "File"], ascending=[False, True], ignore_index=True)
    df.insert(0, "Rank", df["Score"].rank(method="min", ascending=False).astype(int))
    return df

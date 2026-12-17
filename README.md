# Resume Screening AI

Extracts skills from resumes (PDF, DOCX, TXT) and ranks candidates against a job description.

## Run it
```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py              # opens http://localhost:8501
```
It opens with 4 sample resumes and a sample JD already loaded. Run tests with `pytest -v`.

## How it works
```
Resumes -> parser.py     text from PDF / DOCX / TXT
        -> extractor.py  skills, name, email, phone, years of experience
        -> ranker.py     TF-IDF similarity + weighted score
        -> app.py        ranking table, charts, candidate view, CSV export
```

## Scoring
| Component | Default weight | Calculation |
|---|---|---|
| Required skills | 55 | matched required / total required |
| Preferred skills | 15 | matched preferred / total preferred |
| JD similarity | 20 | cosine similarity of TF-IDF vectors |
| Experience | 10 | min(candidate years / minimum years, 1) |

Components you don't specify (e.g. no preferred skills) are dropped and the remaining
weights are rescaled to 100.

## Project structure
- `app.py` - Streamlit interface
- `src/` - parsing, extraction, ranking
- `data/skills.json` - skill taxonomy and aliases; edit to add skills, no code changes
- `samples/` - fictional resumes and a JD
- `tests/` - pytest suite

## Limitations
- Scanned (image-only) PDFs need OCR first.
- Skills are matched from a taxonomy, so "no Python experience" still counts as Python.
- Experience is read only from explicit phrases like "2 years of experience"; date ranges are not parsed.
- TF-IDF scores depend on the batch and measure word overlap, not meaning.
- Name and phone detection are heuristics (phone is tuned for Indian mobile numbers).
- This is a shortlisting aid. A person should review candidates before any hiring decision.

## Possible extensions
- Sentence-transformer embeddings for semantic matching
- spaCy NER for names, companies and education
- OCR with Tesseract
- FastAPI backend with PostgreSQL for saved screening sessions

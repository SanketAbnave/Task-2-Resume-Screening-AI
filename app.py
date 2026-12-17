"""Resume Screening AI. Run with: streamlit run app.py"""
from pathlib import Path

import plotly.express as px
import streamlit as st

from src.extractor import all_skills, extract_skills
from src.parser import extract_text
from src.ranker import rank

SAMPLES = Path(__file__).parent / "samples"

st.set_page_config(page_title="Resume Screening AI", page_icon="📄", layout="wide")
st.title("📄 Resume Screening AI")
st.caption("Extract skills from resumes and rank candidates against a job description.")

with st.sidebar:
    st.header("1. Resumes")
    uploads = st.file_uploader("PDF, DOCX or TXT", type=["pdf", "docx", "txt"],
                               accept_multiple_files=True)
    use_samples = st.checkbox("Use sample resumes", value=not uploads)
    st.header("2. Scoring weights")
    weights = {
        "required": st.slider("Required skills", 0, 100, 55),
        "preferred": st.slider("Preferred skills", 0, 100, 15),
        "similarity": st.slider("JD text similarity", 0, 100, 20),
        "experience": st.slider("Experience", 0, 100, 10),
    }

st.subheader("Job description")
jd = st.text_area("Paste the JD", (SAMPLES / "job_description.txt").read_text(), height=180)
detected = sorted(extract_skills(jd))
c1, c2, c3 = st.columns([2, 2, 1])
required = c1.multiselect("Required skills (auto-detected, editable)", all_skills(), detected)
preferred = c2.multiselect("Preferred skills", all_skills())
min_years = c3.number_input("Min. years", 0.0, 40.0, 1.0, 0.5)

files = [(f.name, f.getvalue()) for f in uploads or []]
if use_samples:
    files += [(p.name, p.read_bytes()) for p in sorted((SAMPLES / "resumes").iterdir())]

resumes = {}
for name, data in files:
    key, n = name, 2
    while key in resumes:
        key, n = f"{name} ({n})", n + 1
    try:
        resumes[key] = extract_text(name, data)
    except Exception as e:
        st.warning(f"Skipped {name}: {e}")

if not resumes:
    st.info("Upload resumes or tick 'Use sample resumes' to begin.")
    st.stop()
try:
    df = rank(resumes, jd, set(required), set(preferred), min_years, weights)
except ValueError as e:
    st.error(str(e))
    st.stop()

st.divider()
m1, m2, m3 = st.columns(3)
m1.metric("Resumes screened", len(df))
m2.metric("Top score", f"{df['Score'].max():.1f}")
m3.metric("Average score", f"{df['Score'].mean():.1f}")

tab1, tab2, tab3 = st.tabs(["🏆 Ranking", "📊 Charts", "👤 Candidate details"])
with tab1:
    st.dataframe(df, hide_index=True, column_config={
        "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f")})
    safe = df.map(lambda v: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v)
    st.download_button("Download CSV", safe.to_csv(index=False), "ranked_candidates.csv", "text/csv")
with tab2:
    fig = px.bar(df, x="Score", y="File", orientation="h", hover_data=["Candidate"],
                 range_x=[0, 100], title="Match score by candidate")
    fig.update_yaxes(autorange="reversed", title="")
    st.plotly_chart(fig)
    counts = df["All skills"].str.split(", ").explode()
    counts = counts[counts != ""].value_counts().head(15).rename_axis("Skill").reset_index(name="Resumes")
    if not counts.empty:
        fig2 = px.bar(counts, x="Resumes", y="Skill", orientation="h", title="Most common skills")
        fig2.update_yaxes(autorange="reversed", title="")
        st.plotly_chart(fig2)
with tab3:
    i = st.selectbox("Candidate", df.index,
                     format_func=lambda i: f"#{df.at[i, 'Rank']}  {df.at[i, 'Candidate']}")
    r = df.loc[i]
    st.text(f"{r['Candidate']}  |  Score {r['Score']}\n{r['Email'] or 'No email found'}  |  {r['Phone'] or 'No phone found'}")
    a, b = st.columns(2)
    a.success(f"**Matched:** {r['Matched'] or 'None'}")
    b.error(f"**Missing required:** {r['Missing'] or 'None'}")
    st.text_area("Extracted resume text", resumes[r["File"]], height=320, disabled=True)

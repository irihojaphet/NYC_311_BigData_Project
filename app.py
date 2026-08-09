"""Streamlit interface for the safe NYC 311 data assistant."""

from __future__ import annotations

import os

import streamlit as st

from src.assistant import DataAssistant
from src.database import get_engine


st.set_page_config(page_title="NYC 311 Data Assistant", page_icon="🏙️", layout="wide")


def secret(name: str, default: str | None = None) -> str | None:
    try:
        return st.secrets.get(name, os.getenv(name, default))
    except FileNotFoundError:
        return os.getenv(name, default)


@st.cache_resource
def build_assistant(database_url: str, api_key: str, model: str) -> DataAssistant:
    return DataAssistant(get_engine(database_url), api_key, model=model)


st.title("NYC 311 Service Request Data Assistant")
st.caption("Ask plain-English questions about 2025 request volume, categories, boroughs, resolution time, and model predictions.")

with st.sidebar:
    st.header("Project")
    st.markdown(
        "The assistant turns your question into validated, read-only PostgreSQL SQL, "
        "runs it against the cleaned analytics view, and summarizes the database result."
    )
    st.subheader("Example questions")
    st.markdown(
        "- Which borough had the most requests?\n"
        "- What was the median resolution time by agency?\n"
        "- Which complaint type had the longest average resolution time in Brooklyn?\n"
        "- What was the model's mean absolute error?"
    )
    tableau_url = secret("TABLEAU_PUBLIC_URL")
    github_url = secret("GITHUB_REPOSITORY_URL")
    if tableau_url:
        st.link_button("Open Tableau Dashboard", tableau_url)
    if github_url:
        st.link_button("Open GitHub Repository", github_url)

database_url = secret("DATABASE_URL")
api_key = secret("GEMINI_API_KEY")
model = secret("GEMINI_MODEL", "gemini-flash-latest") or "gemini-flash-latest"

if not database_url or not api_key:
    st.error(
        "This deployment needs DATABASE_URL and GEMINI_API_KEY in Streamlit Secrets. "
        "See DEPLOYMENT_GUIDE.md in the project."
    )
    st.stop()

assistant = build_assistant(database_url, api_key, model)
question = st.text_input("Your question", placeholder="Which borough had the highest median resolution time?")
submitted = st.button("Ask the data", type="primary")

if submitted:
    with st.spinner("Querying the cleaned PostgreSQL data..."):
        result = assistant.ask(question)
    if result.status == "ok":
        st.success(result.answer)
        if result.rows:
            st.dataframe(result.rows, use_container_width=True)
        with st.expander("Validated SQL used"):
            st.code(result.sql or "", language="sql")
    else:
        st.warning(result.answer)
        if result.error:
            with st.expander("Technical detail"):
                st.code(result.error)

with st.expander("How the assistant works"):
    st.markdown(
        "1. Gemini receives the question and a strict schema prompt.\n"
        "2. The application parses the SQL and permits only one `SELECT` query against `vw_311_analytics`.\n"
        "3. PostgreSQL runs the query in a read-only transaction with a timeout.\n"
        "4. Gemini converts the returned rows into a concise English answer."
    )

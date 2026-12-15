
import json
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

# -----------------------------
# FILE LOCATIONS
# -----------------------------

BASE_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BASE_DIR / "storage"
PDF_DIR = STORAGE_DIR / "pdfs"
METADATA_FILE = STORAGE_DIR / "metadata.json"

STORAGE_DIR.mkdir(exist_ok=True)
PDF_DIR.mkdir(exist_ok=True)


# -----------------------------
# METADATA FUNCTIONS
# -----------------------------

def load_papers():
    if not METADATA_FILE.exists():
        return []

    try:
        with open(METADATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return []


def save_papers(papers):
    temp_file = METADATA_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(papers, file, indent=2, ensure_ascii=False)

    temp_file.replace(METADATA_FILE)


# -----------------------------
# APPLICATION SETTINGS
# -----------------------------

st.set_page_config(
    page_title="AEGIS-Assisted Evidence Governance and Intelligence System",
    page_icon="📚",
    layout="wide"
)

st.title("📚 AEGIS-Assisted Evidence Governance and Intelligence System")
st.write("Your personal academic paper library.")

papers = load_papers()


# -----------------------------
# NAVIGATION
# -----------------------------

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Upload Paper", "Paper Library"]
)

st.sidebar.metric("Stored Papers", len(papers))


# -----------------------------
# DASHBOARD
# -----------------------------

if page == "Dashboard":

    st.header("Dashboard")

    col1, col2 = st.columns(2)

    col1.metric("Total Papers", len(papers))

    subjects = set(
        p["subject"]
        for p in papers
        if p.get("subject")
    )

    col2.metric("Research Subjects", len(subjects))

    st.subheader("Recently Added")

    recent_papers = sorted(
        papers,
        key=lambda p: p.get("uploaded_at", ""),
        reverse=True
    )[:5]

    if not recent_papers:
        st.info("No papers have been uploaded yet.")

    for paper in recent_papers:

        with st.container(border=True):

            st.write(f"**{paper['title']}**")

            st.caption(
                f"{paper.get('author', 'Unknown')} | "
                f"{paper.get('year') or 'Year unknown'}"
            )


# -----------------------------
# UPLOAD PAPER
# -----------------------------

elif page == "Upload Paper":

    st.header("Upload Research Paper")

    with st.form("upload_form"):

        uploaded_file = st.file_uploader(
            "Choose a PDF file",
            type=["pdf"]
        )

        title = st.text_input("Paper Title")

        author = st.text_input("Author")

        year = st.number_input(
            "Publication Year",
            min_value=0,
            max_value=2200,
            value=0
        )

        subject = st.text_input("Subject")

        keywords = st.text_input(
            "Keywords (separated by commas)"
        )

        notes = st.text_area("Notes")

        submitted = st.form_submit_button("Save Paper")

    if submitted:

        if uploaded_file is None:
            st.error("Please upload a PDF.")

        elif not title.strip():
            st.error("Please enter a paper title.")

        elif uploaded_file.getvalue()[:5] != b"%PDF-":
            st.error("The file does not appear to be a valid PDF.")

        else:

            paper_id = str(uuid.uuid4())

            filename = f"{paper_id}.pdf"

            pdf_path = PDF_DIR / filename

            pdf_path.write_bytes(uploaded_file.getvalue())

            paper = {
                "id": paper_id,
                "title": title.strip(),
                "author": author.strip(),
                "year": int(year) if year else None,
                "subject": subject.strip(),
                "keywords": [
                    word.strip()
                    for word in keywords.split(",")
                    if word.strip()
                ],
                "notes": notes.strip(),
                "filename": filename,
                "original_filename": Path(uploaded_file.name).name,
                "uploaded_at": datetime.now().isoformat(
                    timespec="seconds"
                )
            }

            papers.append(paper)

            save_papers(papers)

            st.success("Paper successfully saved!")


# -----------------------------
# PAPER LIBRARY AND SEARCH
# -----------------------------

elif page == "Paper Library":

    st.header("Research Paper Library")

    search = st.text_input(
        "Search papers",
        placeholder="Search title, author, subject, keywords..."
    )

    subjects = sorted({
        p.get("subject", "").strip()
        for p in papers
        if p.get("subject", "").strip()
    })

    selected_subject = st.selectbox(
        "Filter by subject",
        ["All subjects"] + subjects
    )

    results = []

    for paper in papers:

        searchable_text = " ".join([
            paper.get("title", ""),
            paper.get("author", ""),
            paper.get("subject", ""),
            " ".join(paper.get("keywords", [])),
            paper.get("notes", ""),
            paper.get("original_filename", "")
        ]).lower()

        matches_search = (
            not search.strip()
            or search.lower() in searchable_text
        )

        matches_subject = (
            selected_subject == "All subjects"
            or paper.get("subject", "").strip() == selected_subject
        )

        if matches_search and matches_subject:
            results.append(paper)

    st.caption(f"{len(results)} paper(s) found.")

    if not results:
        st.info("No matching papers found.")

    for paper in results:

        with st.container(border=True):

            st.subheader(paper.get("title", "Untitled"))

            st.write(
                f"Author: {paper.get('author') or 'Unknown'}"
            )

            st.write(
                f"Year: {paper.get('year') or 'Unknown'}"
            )

            st.write(
                f"Subject: {paper.get('subject') or 'Uncategorized'}"
            )

            if paper.get("keywords"):
                st.write(
                    "Keywords: " + ", ".join(paper["keywords"])
                )

            if st.button(
                "Delete Paper",
                key=f"delete_{paper['id']}"
            ):

                # Delete the PDF file
                pdf_path = PDF_DIR / paper.get("filename", "")

                if pdf_path.is_file():
                    pdf_path.unlink()

                # Remove the metadata
                papers = [
                    p for p in papers
                    if p["id"] != paper["id"]
                ]

                save_papers(papers)

                st.success("Paper deleted successfully.")

                st.rerun()

            if paper.get("notes"):
                with st.expander("View notes and metadata"):
                    st.write(paper["notes"])
                    st.write(
                        "Original filename: "
                        + paper.get("original_filename", "")
                    )
                    st.write(
                        "Date added: "
                        + paper.get("uploaded_at", "")
                    )

            pdf_path = PDF_DIR / paper.get("filename", "")

            if pdf_path.is_file():

                with open(pdf_path, "rb") as pdf_file:

                    st.download_button(
                        label="Download PDF",
                        data=pdf_file,
                        file_name=paper.get(
                            "original_filename",
                            "paper.pdf"
                        ),
                        mime="application/pdf",
                        key=f"download_{paper['id']}"
                    )

            else:
                st.error("PDF file is missing.")
            

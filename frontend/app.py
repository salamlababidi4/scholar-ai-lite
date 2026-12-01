import streamlit as st
import requests

API_URL = "http://127.0.0.1:8001"

st.set_page_config(
    page_title="Scholar AI Lite",
    page_icon="📚",
    layout="wide",
)

if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar
with st.sidebar:
    st.title("📚 Scholar AI Lite")
    st.caption("AI-Powered Research Assistant")

    page = st.radio(
        "Navigation",
        [
            "Research Chat",
            "Upload Papers",
            "Paper Library",
            "Bibliometric Analysis",
        ],
    )

    st.divider()

    try:
        response = requests.get(
            f"{API_URL}/papers/",
            timeout=5,
        )
        response.raise_for_status()
        papers = response.json()
        st.success("Backend connected")
    except requests.RequestException:
        papers = []
        st.error("Backend disconnected")

    st.caption("Local AI • Private • Free")
# Research Chat
if page == "Research Chat":
    from pathlib import Path
    from services.pdf_viewer_service import render_pdf_page

    st.title("Research Assistant")
    st.caption("Ask questions and verify answers in the original PDF.")

    if "pdf_viewer" not in st.session_state:
        st.session_state.pdf_viewer = None

    def open_source(source):
        st.session_state.pdf_viewer = {
            "paper_id": source["paper_id"],
            "title": source["title"],
            "page_number": source["page_number"],
            "source_page": source["page_number"],
            "source_text": source["text"]
        }

    def change_page(direction):
        st.session_state.pdf_viewer["page_number"] += direction

    def close_viewer():
        st.session_state.pdf_viewer = None

    def display_sources(sources, message_id):
        if sources:
            with st.expander("View research sources"):
                for i, source in enumerate(sources):
                    st.markdown(
                        f"**Source {i + 1}: "
                        f"{source['title']}**"
                    )

                    st.caption(
                        f"Page {source['page_number']} | "
                        f"Similarity: {source['similarity']:.4f}"
                    )

                    st.write(source["text"])

                    st.button(
                        "📄 View highlighted source",
                        key=f"source_{message_id}_{i}",
                        on_click=open_source,
                        args=(source,),
                        use_container_width=True
                    )

                    st.divider()

    # Split-screen layout
    if st.session_state.pdf_viewer:
        chat_col, pdf_col = st.columns([1, 1.2])
    else:
        chat_col = st.container()
        pdf_col = None

    with chat_col:

        paper_options = {"All papers": None}

        for paper in papers:
            paper_options[
                f"{paper['title']} (ID: {paper['id']})"
            ] = paper["id"]

        selected_paper = st.selectbox(
            "Select research paper",
            list(paper_options.keys())
        )

        paper_id = paper_options[selected_paper]

        if st.button("Clear conversation"):
            st.session_state.messages = []
            st.session_state.pdf_viewer = None
            st.rerun()

        for message_id, message in enumerate(
            st.session_state.messages
        ):
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

                display_sources(
                    message.get("sources", []),
                    message_id
                )

        question = st.chat_input(
            "Ask a research question..."
        )

        if question:
            st.session_state.messages.append({
                "role": "user",
                "content": question
            })

            with st.chat_message("user"):
                st.markdown(question)

            with st.chat_message("assistant"):
                with st.spinner(
                    "Analyzing research papers..."
                ):
                    try:
                        response = requests.post(
                            f"{API_URL}/chat/",
                            json={
                                "question": question,
                                "paper_id": paper_id,
                                "top_k": 3
                            },
                            timeout=200
                        )

                        response.raise_for_status()
                        result = response.json()

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": result["answer"],
                            "sources": result.get(
                                "sources", []
                            )
                        })

                        st.rerun()

                    except requests.RequestException as exc:
                        st.error(f"Request failed: {exc}")

    # Interactive PDF viewer
    if pdf_col is not None:

        with pdf_col:

            viewer = st.session_state.pdf_viewer

            header_col, close_col = st.columns([5, 1])

            with header_col:
                st.subheader("📄 Research Source")

            with close_col:
                st.button(
                    "✕",
                    key="close_pdf",
                    on_click=close_viewer
                )

            st.markdown(f"**{viewer['title']}**")

            try:
                response = requests.get(
                    f"{API_URL}/papers/{viewer['paper_id']}",
                    timeout=10
                )

                response.raise_for_status()
                paper = response.json()

                pdf_path = paper.get("pdf_path")

                if not pdf_path:
                    st.warning(
                        "No PDF is attached to this paper."
                    )

                elif not Path(pdf_path).is_file():
                    st.error("Original PDF file not found.")

                else:
                    source_text = (
                        viewer["source_text"]
                        if viewer["page_number"]
                        == viewer["source_page"]
                        else None
                    )

                    rendered = render_pdf_page(
                        pdf_path,
                        viewer["page_number"],
                        source_text
                    )

                    current_page = rendered["page_number"]
                    total_pages = rendered["total_pages"]

                    viewer["page_number"] = current_page

                    prev_col, page_col, next_col = st.columns(
                        [1, 2, 1]
                    )

                    with prev_col:
                        st.button(
                            "◀ Previous",
                            disabled=current_page <= 1,
                            on_click=change_page,
                            args=(-1,),
                            key="previous_pdf"
                        )

                    with page_col:
                        st.markdown(
                            f"**Page {current_page} "
                            f"/ {total_pages}**"
                        )

                    with next_col:
                        st.button(
                            "Next ▶",
                            disabled=current_page >= total_pages,
                            on_click=change_page,
                            args=(1,),
                            key="next_pdf"
                        )

                    if source_text:
                        if rendered["highlighted"]:
                            st.success(
                                "Retrieved passage highlighted."
                            )
                        else:
                            st.warning(
                                "Source page located, but exact "
                                "highlighting was unavailable."
                            )

                    st.image(
                        rendered["image"],
                        use_container_width=True
                    )

                    with open(pdf_path, "rb") as pdf_file:
                        st.download_button(
                            "Download Original PDF",
                            data=pdf_file.read(),
                            file_name=Path(pdf_path).name,
                            mime="application/pdf"
                        )

            except Exception as exc:
                st.error(f"PDF viewer error: {exc}")
                
# Upload Papers
elif page == "Upload Papers":
    import hashlib

    st.title("Upload Research Papers")
    st.caption("Automatically extract research paper metadata.")

    uploaded_file = st.file_uploader(
        "Upload research PDF",
        type=["pdf"],
        help="Maximum file size: 20 MB",
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        if uploaded_file.size > 20 * 1024 * 1024:
            st.error("PDF exceeds the 20 MB limit.")
            st.stop()

        # Automatically extract metadata for a new PDF
        if st.session_state.get("uploaded_hash") != file_hash:

            with st.spinner(
                "AI is reading your paper and extracting metadata..."
            ):
                try:
                    response = requests.post(
                        f"{API_URL}/papers/upload",
                        files={
                            "file": (
                                uploaded_file.name,
                                file_bytes,
                                "application/pdf",
                            )
                        },
                        timeout=240,
                    )

                    response.raise_for_status()
                    upload_data = response.json()
                    metadata = upload_data.get("metadata", {})

                    st.session_state.upload_data = upload_data
                    st.session_state.uploaded_hash = file_hash

                    for field in [
                        "title",
                        "authors",
                        "abstract",
                        "doi",
                        "source",
                    ]:
                        st.session_state[f"meta_{field}"] = (
                            metadata.get(field) or ""
                        )

                    st.session_state.meta_year = metadata.get(
                        "publication_year"
                    )

                    st.session_state.processed_paper = None

                except requests.RequestException as exc:
                    st.error(f"Metadata extraction failed: {exc}")
                    st.stop()

        upload_data = st.session_state.upload_data

        st.success("Automatic metadata extraction completed.")
        st.caption(f"PDF pages: {upload_data['page_count']}")

        st.subheader("Detected Paper Information")

        with st.form("metadata_review_form"):

            title = st.text_input(
                "Paper title",
                key="meta_title",
            )

            authors = st.text_input(
                "Authors",
                key="meta_authors",
            )

            col1, col2 = st.columns(2)

            with col1:
                year = st.number_input(
                    "Publication year",
                    min_value=1500,
                    max_value=2100,
                    step=1,
                    value=None,
                    key="meta_year",
                )

            with col2:
                doi = st.text_input(
                    "DOI",
                    key="meta_doi",
                )

            source = st.text_input(
                "Journal or conference",
                key="meta_source",
            )

            abstract = st.text_area(
                "Abstract",
                key="meta_abstract",
                height=200,
            )

            submitted = st.form_submit_button(
                "Confirm & Process Paper",
                type="primary",
                use_container_width=True,
                disabled=(
                    st.session_state.processed_paper is not None
                ),
            )

        if submitted:
            progress = st.progress(0)
            status = st.empty()
            paper_id = None

            try:
                status.info("Registering research paper...")

                metadata = {
                    "title": title.strip() or uploaded_file.name[:-4],
                    "authors": authors.strip() or None,
                    "abstract": abstract.strip() or None,
                    "doi": doi.strip() or None,
                    "publication_year": year,
                    "source": source.strip() or None,
                }

                response = requests.post(
                    f"{API_URL}/papers/",
                    json=metadata,
                    timeout=30,
                )

                response.raise_for_status()
                paper_id = response.json()["id"]

                progress.progress(30)
                status.info("Attaching PDF...")

                response = requests.post(
                    f"{API_URL}/papers/{paper_id}/attach-pdf",
                    params={
                        "stored_filename":
                            upload_data["stored_filename"]
                    },
                    timeout=30,
                )

                response.raise_for_status()

                progress.progress(60)
                status.info("Generating AI embeddings...")

                response = requests.post(
                    f"{API_URL}/papers/{paper_id}/process",
                    timeout=300,
                )

                response.raise_for_status()
                result = response.json()

                st.session_state.processed_paper = result

                progress.progress(100)
                status.success("Paper processed successfully!")

            except requests.RequestException as exc:
                status.error("Paper processing failed.")

                if exc.response is not None:
                    st.error(exc.response.text)
                else:
                    st.error(str(exc))

                if paper_id is not None:
                    st.warning(
                        f"Paper #{paper_id} may be partially registered."
                    )

        result = st.session_state.get("processed_paper")

        if result is not None:
            col1, col2, col3 = st.columns(3)

            col1.metric("Pages", result["page_count"])
            col2.metric("Chunks", result["chunk_count"])
            col3.metric(
                "Indexed chunks",
                result["indexed_chunks"],
            )

            st.success("Your paper is ready for Research Chat!")
                            
# Paper Library
elif page == "Paper Library":
    st.title("Research Paper Library")
    st.caption("Explore and manage your research collection.")

    st.metric("Total Papers", len(papers))

    if papers:
        col1, col2 = st.columns([2, 1])

        with col1:
            search = st.text_input(
                "Search papers",
                placeholder="Search by title or author..."
            )

        with col2:
            years = sorted(
                {p["publication_year"] for p in papers
                 if p.get("publication_year")},
                reverse=True
            )

            selected_year = st.selectbox(
                "Publication Year",
                ["All Years"] + years
            )

        filtered = [
            p for p in papers
            if (
                search.lower() in (p.get("title") or "").lower()
                or search.lower() in (p.get("authors") or "").lower()
            )
            and (
                selected_year == "All Years"
                or p.get("publication_year") == selected_year
            )
        ]

        st.caption(f"Showing {len(filtered)} papers")

        for paper in filtered:
            with st.expander(paper["title"]):
                st.write("**Authors:**", paper.get("authors") or "Unknown")
                st.write("**Year:**", paper.get("publication_year") or "Unknown")
                st.write("**Source:**", paper.get("source") or "Unknown")
                st.write("**Paper ID:**", paper["id"])

                if paper.get("doi"):
                    st.markdown(
                        f'**DOI:** [{paper["doi"]}]'
                        f'(https://doi.org/{paper["doi"]})'
                    )

                st.markdown("**Abstract**")
                st.write(
                    paper.get("abstract") or "Abstract unavailable."
                )

        if not filtered:
            st.warning("No matching papers found.")

    else:
        st.info("Upload your first research paper to get started.")

# Bibliometric Analysis
elif page == "Bibliometric Analysis":
    import pandas as pd
    from services.bibliometric_service import (
        analyze_bibliometrics,
        generate_excel_report
    )

    st.title("Bibliometric Analysis")

    st.caption(
        "Analyze research publications using "
        "Scopus data and export Excel reports."
    )

    uploaded_csv = st.file_uploader(
        "Upload Scopus CSV Export",
        type=["csv"],
        key="bibliometric_csv"
    )

    if uploaded_csv is not None:
        try:
            df = pd.read_csv(
                uploaded_csv,
                encoding="utf-8-sig"
            )

            if "Title" not in df.columns:
                st.error(
                    "Please upload a valid Scopus CSV "
                    "containing a Title column."
                )
                st.stop()

            results = analyze_bibliometrics(df)

            summary = dict(zip(
                results["Summary"]["Metric"],
                results["Summary"]["Value"]
            ))

            st.success("Analysis completed successfully!")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Publications",
                int(summary["Total Publications"])
            )

            col2.metric(
                "Total Citations",
                int(summary["Total Citations"])
            )

            col3.metric(
                "Average Citations",
                summary["Average Citations"]
            )

            col4.metric(
                "Author Names",
                int(summary["Unique Author Names"])
            )

            st.divider()

            st.subheader("Publication Trends")

            if not results["Publication Trends"].empty:
                st.line_chart(
                    results["Publication Trends"]
                    .set_index("Year")
                )

            st.subheader("Most Productive Authors")

            if not results["Authors"].empty:
                st.bar_chart(
                    results["Authors"]
                    .head(10)
                    .set_index("Author")
                )

            st.subheader("Most Frequent Keywords")

            if not results["Keywords"].empty:
                st.bar_chart(
                    results["Keywords"]
                    .head(10)
                    .set_index("Keyword")
                )

            st.subheader("Most Cited Publications")

            st.dataframe(
                results["Top Cited Papers"],
                use_container_width=True,
                hide_index=True
            )
            st.subheader("Geographic Distribution")

            if not results["Countries"].empty:
                st.metric(
                    "Countries Represented",
                    len(results["Countries"])
                )

                st.bar_chart(
                    results["Countries"]
                    .head(15)
                    .set_index("Country"),
                    horizontal=True
                )
            else:
                st.info("No countries could be extracted.")

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Leading Publication Sources")

                if not results["Sources"].empty:
                    st.bar_chart(
                        results["Sources"]
                        .head(10)
                        .set_index("Source"),
                        horizontal=True
                    )

            with col2:
                st.subheader("Document Types")

                if not results["Document Types"].empty:
                    st.bar_chart(
                        results["Document Types"]
                        .set_index("Document Type")
                    )
                    
            st.subheader("Additional Analysis")

            for name in [
                "Authors",
                "Keywords",
                "Sources",
                "Countries",
                "Document Types"
            ]:
                with st.expander(name):
                    if results[name].empty:
                        st.info("No data available.")
                    else:
                        st.dataframe(
                            results[name],
                            use_container_width=True,
                            hide_index=True
                        )

            st.divider()

            st.subheader("Export Bibliometric Report")

            excel_file = generate_excel_report(results)

            st.download_button(
                label="Download Excel Report",
                data=excel_file,
                file_name="bibliometric_analysis.xlsx",
                mime=(
                    "application/vnd.openxmlformats-"
                    "officedocument.spreadsheetml.sheet"
                ),
                type="primary"
            )

        except Exception as e:
            st.error(f"Analysis failed: {e}")

    else:
        st.info(
            "Upload a Scopus CSV file to begin."
        )

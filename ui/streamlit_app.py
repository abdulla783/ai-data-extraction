import os

import pandas as pd
import requests
import streamlit as st

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(page_title="AI Data Extraction", layout="wide")
st.title("AI Data Extraction")
st.caption("Upload a supplier price list or job quote (CSV / Excel / PDF) and extract structured records")


def api_get(path):
    return requests.get(f"{API_BASE}{path}", timeout=15)


def api_post_file(path, data, files):
    return requests.post(f"{API_BASE}{path}", data=data, files=files, timeout=60)


try:
    api_get("/health").raise_for_status()
except requests.exceptions.RequestException:
    st.error(
        f"Can't reach the API at {API_BASE}. Start it with:\n\n"
        "`uvicorn app.main:app --reload`"
    )
    st.stop()

tab_upload, tab_history = st.tabs(["Upload", "Document History"])

with tab_upload:
    st.subheader("Upload a document")
    document_type = st.radio(
        "Document type",
        options=["price_list", "quote"],
        format_func=lambda v: "Supplier price list" if v == "price_list" else "Job quote / invoice",
        horizontal=True,
    )
    uploaded_file = st.file_uploader("File (.csv, .xlsx, .pdf)", type=["csv", "xlsx", "pdf"])

    if uploaded_file and st.button("Extract"):
        with st.spinner("Parsing and extracting..."):
            response = api_post_file(
                "/documents/upload",
                data={"document_type": document_type},
                files={"file": (uploaded_file.name, uploaded_file.getvalue())},
            )
        if response.status_code != 200:
            st.error(response.text)
        else:
            result = response.json()
            doc = result["document"]
            if doc["status"] == "processed":
                st.success(f"Extracted {doc['items_extracted']} record(s) from {doc['filename']}.")
            else:
                st.warning(f"Processed with issues: {doc.get('error_message')}")

            items = result["price_items"] or result["quote_items"]
            if items:
                st.dataframe(pd.DataFrame(items), use_container_width=True, hide_index=True)

with tab_history:
    st.subheader("Previously uploaded documents")
    documents = api_get("/documents").json()
    if not documents:
        st.info("No documents uploaded yet.")
    for doc in documents:
        with st.container(border=True):
            st.markdown(
                f"**#{doc['id']} {doc['filename']}** — `{doc['document_type']}` / "
                f"`{doc['source_format']}` — status: `{doc['status']}`"
            )
            st.text(f"Items extracted: {doc['items_extracted']}")
            if doc["error_message"]:
                st.error(doc["error_message"])

            if st.button("View extracted items", key=f"view_{doc['id']}"):
                path = (
                    f"/documents/{doc['id']}/price-items"
                    if doc["document_type"] == "price_list"
                    else f"/documents/{doc['id']}/quote-items"
                )
                items = api_get(path).json()
                if items:
                    st.dataframe(pd.DataFrame(items), use_container_width=True, hide_index=True)
                else:
                    st.info("No items found for this document.")

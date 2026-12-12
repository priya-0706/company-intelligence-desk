"""Streamlit application for the Company Research Agent."""

import streamlit as st

from app.agents.batch_agent import BatchResearchAgent
from app.agents.research_agent import ResearchOrchestrator
from app.db.database import ResearchRepository
from app.exports.report_exports import to_csv, to_json, to_pdf
from app.services.whatsapp import WhatsAppSender


st.set_page_config(page_title="Company Research Agent", layout="wide")
st.title("Autonomous Company Research & Qualification Agent")

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Company Research", "Batch Research", "History", "WhatsApp"],
)

repository = ResearchRepository()
researcher = ResearchOrchestrator()


def claim_table(report: dict) -> None:
    rows = [
        {
            "Field": claim["field"],
            "Value": claim["value"],
            "Confidence": claim["confidence"],
            "Source": claim.get("source_url") or "",
            "Evidence": claim.get("evidence") or "",
        }
        for claim in report["claims"]
    ]
    st.dataframe(rows, use_container_width=True)


if page == "Dashboard":
    stats = repository.stats()
    col1, col2 = st.columns(2)
    col1.metric("Saved reports", stats["total"])
    col2.metric("Unique companies", stats["unique_companies"])
    st.subheader("Recent reports")
    st.dataframe(repository.list(limit=10), use_container_width=True)

elif page == "Company Research":
    company_name = st.text_input("Company name")
    if st.button("Research", type="primary") and company_name.strip():
        with st.spinner("Searching and validating sources..."):
            try:
                report = researcher.research(company_name)
                repository.save(report)
                st.session_state["latest_report"] = report.as_dict()
            except Exception as exc:
                st.error(f"Research failed: {exc}")

    report = st.session_state.get("latest_report")
    if report:
        st.subheader(report["company_name"])
        st.write(f"Customer type: **{report['customer_type']}**")
        claim_table(report)
        st.subheader("Meeting preparation")
        st.write("Questions")
        for question in report["meeting_questions"]:
            st.write(f"- {question}")
        st.write("Objections")
        for objection in report["objections"]:
            st.write(f"- {objection}")

        safe_name = "".join(
            char if char.isalnum() else "_" for char in report["company_name"]
        )
        st.download_button(
            "Download JSON",
            data=to_json(report),
            file_name=f"{safe_name}.json",
            mime="application/json",
        )
        st.download_button(
            "Download CSV",
            data=to_csv(report),
            file_name=f"{safe_name}.csv",
            mime="text/csv",
        )
        st.download_button(
            "Download PDF",
            data=to_pdf(report),
            file_name=f"{safe_name}.pdf",
            mime="application/pdf",
        )

elif page == "Batch Research":
    st.write("Upload a CSV with a `company_name` column. Maximum: 5 unique companies.")
    uploaded = st.file_uploader("CSV file", type=["csv"])
    if uploaded and st.button("Run batch", type="primary"):
        try:
            text = uploaded.getvalue().decode("utf-8-sig")
            successful, failed = BatchResearchAgent().run(text, researcher)
            for report in successful:
                repository.save(report)
                st.success(report["company_name"])
            for failure in failed:
                st.error(f"{failure['company_name']}: {failure['error']}")
        except Exception as exc:
            st.error(str(exc))

elif page == "History":
    query = st.text_input("Search company")
    records = repository.search(query)
    st.dataframe(records, use_container_width=True)
    record_id = st.text_input("Record ID to delete")
    if st.button("Delete") and record_id:
        st.success("Deleted") if repository.delete(record_id) else st.warning("Record not found")

else:
    st.subheader("WhatsApp")
    recipient = st.text_input("Phone number")
    message = st.text_area("Message")
    if st.button("Send") and recipient and message:
        result = WhatsAppSender().send(recipient, message)
        if result["sent"]:
            st.success(result["label"])
        else:
            st.warning(result["label"])

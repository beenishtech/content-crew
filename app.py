"""Streamlit web UI: streamlit run app.py"""

import streamlit as st

from content_crew.config import MAX_TOPIC_LENGTH, Settings, validate_topic
from content_crew.crew import run_content_crew

st.set_page_config(page_title="AI Content Research Platform", page_icon="📝", layout="wide")
st.title("📝 AI Content Research & Generation Platform")
st.caption("Research → Strategy → Writing → Editing & Fact-Check → SEO, powered by CrewAI agents.")

topic = st.text_input(
    "Topic",
    placeholder="Impact of Artificial Intelligence in Healthcare",
    max_chars=MAX_TOPIC_LENGTH,
)

if st.button("Generate report", type="primary"):
    try:
        clean_topic = validate_topic(topic)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    with st.spinner("The agents are working. This can take a few minutes..."):
        try:
            result = run_content_crew(clean_topic, Settings.from_env())
        except Exception as exc:  # surface API/key problems to the user
            st.error(f"Generation failed: {exc}")
            st.stop()

    st.success("Report ready.")
    st.download_button(
        "Download report (.md)",
        data=result.report_markdown,
        file_name=result.report_path.name if result.report_path else "report.md",
        mime="text/markdown",
    )

    tab_article, tab_seo, tab_notes, tab_outline, tab_research = st.tabs(
        ["Final article", "SEO", "Fact-check notes", "Strategy & outline", "Research"]
    )
    with tab_article:
        st.markdown(result.article)
    with tab_seo:
        st.subheader(result.seo.get("seo_title") or "No SEO title")
        st.write(result.seo.get("meta_description", ""))
        st.write("**Keywords:**", ", ".join(result.seo.get("keywords") or []))
        st.write("**Suggested headings**")
        for heading in result.seo.get("suggested_headings") or []:
            st.write(f"- {heading}")
    with tab_notes:
        st.markdown(result.fact_check_notes)
    with tab_outline:
        st.markdown(result.outline)
    with tab_research:
        st.markdown(result.research)

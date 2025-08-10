import os
import streamlit as st
from engine.rules_engine import RulesConfig
from engine.redactor import redact_personal_info
from engine.triage_response_generator import build_structured_summary, build_plan

st.set_page_config(page_title="P.R.A.B.", page_icon="🧠", layout="centered")

# Load rules
RULES_PATH = "config/rules.yaml"
rules = RulesConfig.load_from_file(RULES_PATH)

st.markdown(f"""
# {rules.app['title']}
**{rules.app['tagline']}**

*{rules.app['footer']}*
""")

referral = st.text_area("Paste referral text here:", height=300, placeholder="Paste the full Orion-style referral...")

col1, col2 = st.columns([1,1])
with col1:
    redact = st.checkbox("Redact identifiers before processing", value=True)
with col2:
    generate = st.button("Generate response", type="primary")


def render_output(text: str):
    summary = build_structured_summary(text, rules)
    plan = build_plan(text, rules)

    st.markdown("### Structured summary")
    st.code(summary, language="markdown")

    st.markdown("### Plan")
    st.code(plan, language="markdown")

    # Copy buttons
    st.download_button("Copy summary", data=summary, file_name="prab_summary.txt")
    st.download_button("Copy plan", data=plan, file_name="prab_plan.txt")

if generate:
    if not referral.strip():
        st.warning("Please paste a referral first.")
    else:
        text = referral
        if redact:
            patterns = rules.redaction.get("patterns", [])
            text = redact_personal_info(text, patterns)
        render_output(text)

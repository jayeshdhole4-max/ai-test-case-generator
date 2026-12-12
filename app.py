import io
import json
import os
from google import genai
from google.genai import types
import pandas as pd
from pydantic import BaseModel
import streamlit as st

st.set_page_config(
    page_title="AI-Assisted QA Agent | Test Case Generator",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .agent-badge {
            display: inline-block;
            background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 100%);
            color: white;
            padding: 5px 14px;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
            letter-spacing: 0.4px;
            margin-bottom: 8px;
        }
        .agent-subtitle {
            color: #4b5563;
            font-size: 1rem;
            margin-bottom: 18px;
        }
    </style>
    <div class="agent-badge">🤖 AI-Assisted QA Agent</div>
    """,
    unsafe_allow_html=True,
)

st.title("Test Case Generator Agent")
st.markdown(
    '<p class="agent-subtitle">An intelligent QA assistant that analyzes your software requirements, identifies edge cases, and builds an export-ready Excel test suite in seconds.</p>',
    unsafe_allow_html=True,
)


class TestCase(BaseModel):
    test_scenario: str
    test_case_id: str
    test_case_description: str
    test_steps: str
    expected_result: str


class TestCaseList(BaseModel):
    test_cases: list[TestCase]


if "requirement_input" not in st.session_state:
    st.session_state.requirement_input = ""
if "generated_df" not in st.session_state:
    st.session_state.generated_df = None


def reset_app():
    st.session_state.requirement_input = ""
    st.session_state.generated_df = None


api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")

requirement = st.text_area(
    "Paste Requirement / User Story:",
    key="requirement_input",
    height=140,
    placeholder=(
        "Example: Users should be able to log in using a registered email and password. "
        "Display an error message for invalid credentials and lock the account after 3 failed attempts."
    ),
)

col1, col2 = st.columns([3, 1])
with col1:
    generate_clicked = st.button(
        "✨ Generate Test Cases", type="primary", use_container_width=True
    )
with col2:
    st.button("🔄 Reset", on_click=reset_app, use_container_width=True)

if generate_clicked:
    if not api_key:
        st.error("Missing GEMINI_API_KEY. Please add it in Streamlit App Settings -> Secrets.")
    elif not requirement.strip():
        st.warning("Please paste a requirement before running the QA Agent.")
    else:
        with st.spinner("🤖 QA Agent is analyzing requirements & designing test cases..."):
            try:
                client = genai.Client(api_key=api_key)
                prompt = f"""
                You are a senior QA Automation & Test Design Agent. Analyze the following software requirement and generate comprehensive test cases covering:
                - Positive / Happy Path flows
                - Negative / Invalid input validations
                - Boundary value conditions
                - Security & Edge cases

                Format 'test_steps' as numbered steps on separate lines (e.g., "1. Step one\\n2. Step two").
                Use IDs like TC_01, TC_02, etc.

                Requirement:
                {requirement}
                """

                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=TestCaseList,
                        temperature=0.2,
                    ),
                )

                data = json.loads(response.text)
                rows = []
                for tc in data["test_cases"]:
                    rows.append({
                        "Test Scenario": tc["test_scenario"],
                        "Test Case ID": tc["test_case_id"],
                        "Test Case Description": tc["test_case_description"],
                        "Test Steps": tc["test_steps"],
                        "Expected Result": tc["expected_result"],
                    })

                st.session_state.generated_df = pd.DataFrame(rows)

            except Exception as e:
                st.error(f"Agent encountered an error: {e}")

if st.session_state.generated_df is not None:
    df = st.session_state.generated_df
    st.divider()
    st.success(f"✅ QA Agent generated {len(df)} test cases!")

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="TestCases")
    excel_data = output.getvalue()

    st.download_button(
        label="📥 Download Excel Test Suite (.xlsx)",
        data=excel_data,
        file_name="QA_Agent_Test_Cases.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    st.dataframe(df, use_container_width=True, hide_index=True)

st.markdown("---")
st.caption("Built by Jayesh Dhole • AI-Assisted QA Prototype")

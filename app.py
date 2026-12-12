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
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        /* Hide default Streamlit top toolbar for a cleaner app look */
        header[data-testid="stHeader"] {
            background: transparent;
        }
        #MainMenu {
            visibility: hidden;
        }

        /* Open, breathable container with generous spacing */
        .block-container {
            max-width: 880px !important;
            padding-top: 3rem !important;
            padding-bottom: 4rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
        }

        /* Subtle Violet/Indigo Agent Pill Badge */
        .agent-badge {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(139, 92, 246, 0.14);
            border: 1px solid rgba(139, 92, 246, 0.45);
            color: #c4b5fd;
            padding: 6px 16px;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 600;
            letter-spacing: 0.4px;
            margin-bottom: 12px;
        }

        .agent-subtitle {
            color: #9ca3af;
            font-size: 1.05rem;
            line-height: 1.6;
            margin-top: -6px;
            margin-bottom: 28px;
        }

        /* Distinct Emerald-Teal Primary Button */
        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #10b981 0%, #0d9488 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            padding: 0.6rem 1.5rem !important;
            font-weight: 600 !important;
            letter-spacing: 0.3px !important;
            box-shadow: 0 4px 14px rgba(16, 185, 129, 0.28) !important;
            transition: all 0.2s ease-in-out !important;
        }

        div.stButton > button[kind="primary"]:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 18px rgba(16, 185, 129, 0.4) !important;
        }

        /* Clean Secondary Reset Button */
        div.stButton > button[kind="secondary"] {
            background: rgba(148, 163, 184, 0.08) !important;
            border: 1px solid rgba(148, 163, 184, 0.35) !important;
            border-radius: 10px !important;
            padding: 0.6rem 1.3rem !important;
            font-weight: 500 !important;
            transition: all 0.2s ease-in-out !important;
        }

        div.stButton > button[kind="secondary"]:hover {
            border-color: #cbd5e1 !important;
            color: #f8fafc !important;
        }

        /* Indigo Download Button for Clear Visual Distinction */
        div.stDownloadButton > button {
            background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            padding: 0.6rem 1.4rem !important;
            font-weight: 600 !important;
            margin-bottom: 12px !important;
            box-shadow: 0 4px 14px rgba(99, 102, 241, 0.3) !important;
        }

        /* Spacious Footer Copyright */
        .footer-copy {
            text-align: center;
            color: #6b7280;
            font-size: 0.85rem;
            margin-top: 4rem;
            padding-top: 1.25rem;
            border-top: 1px solid rgba(148, 163, 184, 0.18);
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
    "Enter your requirements:",
    key="requirement_input",
    height=160,
    placeholder=(
        "Example: Users should be able to log in using a registered email and password. "
        "Display an error message for invalid credentials and lock the account after 3 failed attempts."
    ),
)

st.write("")  # Adds clean vertical breathing room before buttons

btn_col1, btn_col2, _ = st.columns([1.6, 1.0, 4.4])
with btn_col1:
    generate_clicked = st.button("✨ Generate Test Cases", type="primary")
with btn_col2:
    st.button("🔄 Reset", type="secondary", on_click=reset_app)

if generate_clicked:
    if not api_key:
        st.error("Missing GEMINI_API_KEY. Please add it in Streamlit App Settings -> Secrets.")
    elif not requirement.strip():
        st.warning("Please enter your requirements before running the QA Agent.")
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
    st.write("")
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
    )

    st.dataframe(df, use_container_width=True, hide_index=True)

st.markdown(
    """
    <div class="footer-copy">
        © 2026 Jayesh Dhole • AI-Assisted QA Agent Prototype • All Rights Reserved
    </div>
    """,
    unsafe_allow_html=True,
)

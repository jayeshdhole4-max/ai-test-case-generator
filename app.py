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
        /* Futuristic AI Agent Badge */
        .agent-badge {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: linear-gradient(135deg, rgba(99, 102, 241, 0.15), rgba(6, 182, 212, 0.15));
            border: 1px solid rgba(99, 102, 241, 0.45);
            color: #38bdf8;
            padding: 6px 16px;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 600;
            letter-spacing: 0.5px;
            margin-bottom: 10px;
            box-shadow: 0 0 15px rgba(56, 189, 248, 0.15);
        }

        /* Futuristic Gradient Title */
        .futuristic-title {
            font-size: 2.1rem;
            font-weight: 800;
            background: linear-gradient(90deg, #818cf8 0%, #38bdf8 50%, #2dd4bf 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 6px;
            line-height: 1.2;
        }

        .agent-subtitle {
            color: #94a3b8;
            font-size: 0.98rem;
            margin-bottom: 20px;
            line-height: 1.5;
        }

        /* Futuristic Primary Button (Replaces Default Red) */
        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #6366f1 0%, #0ea5e9 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            padding: 0.55rem 1.4rem !important;
            font-weight: 600 !important;
            letter-spacing: 0.3px !important;
            box-shadow: 0 4px 14px rgba(14, 165, 233, 0.35) !important;
            transition: all 0.2s ease-in-out !important;
        }

        div.stButton > button[kind="primary"]:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 20px rgba(99, 102, 241, 0.5) !important;
        }

        /* Sleek Secondary Reset Button */
        div.stButton > button[kind="secondary"] {
            background: rgba(148, 163, 184, 0.1) !important;
            border: 1px solid rgba(148, 163, 184, 0.35) !important;
            border-radius: 10px !important;
            padding: 0.55rem 1.2rem !important;
            font-weight: 500 !important;
            transition: all 0.2s ease-in-out !important;
        }

        div.stButton > button[kind="secondary"]:hover {
            border-color: #38bdf8 !important;
            color: #38bdf8 !important;
        }

        /* Futuristic Download Button */
        div.stDownloadButton > button {
            background: linear-gradient(135deg, #0d9488 0%, #0284c7 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            padding: 0.55rem 1.4rem !important;
            font-weight: 600 !important;
            box-shadow: 0 4px 14px rgba(13, 148, 136, 0.3) !important;
        }

        /* Footer Copyright Styling */
        .footer-copy {
            text-align: center;
            color: #64748b;
            font-size: 0.85rem;
            margin-top: 2.5rem;
            padding-top: 1rem;
            border-top: 1px solid rgba(148, 163, 184, 0.2);
        }
    </style>

    <div class="agent-badge">🤖 AI-Assisted QA Agent • v1.0</div>
    <div class="futuristic-title">Test Case Generator Agent</div>
    <p class="agent-subtitle">
        An intelligent QA assistant that analyzes your software requirements, identifies edge cases, and builds an export-ready Excel test suite in seconds.
    </p>
    """,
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

# Compact horizontal button row sized naturally to text length
btn_col1, btn_col2, _ = st.columns([1.8, 1.1, 3.1])
with btn_col1:
    generate_clicked = st.button("✨ Generate Test Cases", type="primary")
with btn_col2:
    st.button("🔄 Reset", type="secondary", on_click=reset_app)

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

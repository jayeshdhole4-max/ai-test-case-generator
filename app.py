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
        html {
            scroll-behavior: smooth;
        }

        .block-container {
            padding-top: 3.8rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 820px !important;
        }

        .agent-badge {
            display: inline-block;
            background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 100%);
            color: white;
            padding: 5px 14px;
            border-radius: 20px;
            font-size: 0.82rem;
            font-weight: 600;
            letter-spacing: 0.4px;
            margin-bottom: 10px;
        }

        .agent-title {
            font-size: clamp(1.65rem, 3.5vw, 2.15rem);
            font-weight: 700;
            line-height: 1.2;
            margin: 0 0 8px 0;
            color: inherit;
        }

        .agent-subtitle {
            color: #94a3b8;
            font-size: clamp(0.92rem, 2vw, 1.02rem);
            line-height: 1.5;
            margin-bottom: 10px;
        }

        div[data-testid="stTextArea"] textarea::placeholder {
            font-style: italic !important;
            color: rgba(148, 163, 184, 0.55) !important;
        }

        /* Primary Button (Generate Test Cases) */
        div[data-testid="stButton"] button[kind="primary"] {
            background: linear-gradient(90deg, #6366f1 0%, #0ea5e9 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            min-width: 245px !important;
            padding: 0.58rem 1.4rem !important;
            box-shadow: 0 4px 14px rgba(14, 165, 233, 0.3) !important;
            transition: all 0.2s ease-in-out !important;
        }
        div[data-testid="stButton"] button[kind="primary"]:hover {
            opacity: 0.92 !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 18px rgba(14, 165, 233, 0.45) !important;
        }

        /* Secondary Button (Reset) */
        div[data-testid="stButton"] button[kind="secondary"] {
            background-color: #1e2025 !important;
            color: #e2e8f0 !important;
            border: 1px solid #333842 !important;
            border-radius: 10px !important;
            font-weight: 500 !important;
            min-width: 110px !important;
            padding: 0.58rem 1.1rem !important;
            transition: all 0.2s ease-in-out !important;
        }
        div[data-testid="stButton"] button[kind="secondary"]:hover {
            background-color: #282c34 !important;
            border-color: #4b5563 !important;
        }

        /* Download Button - Greenish Gradient & Same Width as Generate Button */
        div[data-testid="stDownloadButton"] {
            display: flex;
            justify-content: flex-end;
        }
        div[data-testid="stDownloadButton"] button {
            background: linear-gradient(90deg, #059669 0%, #10b981 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            min-width: 245px !important;
            padding: 0.58rem 1.4rem !important;
            box-shadow: 0 4px 14px rgba(16, 185, 129, 0.3) !important;
            transition: all 0.2s ease-in-out !important;
        }
        div[data-testid="stDownloadButton"] button:hover {
            opacity: 0.92 !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 18px rgba(16, 185, 129, 0.45) !important;
        }

        /* Section Title next to Download Button */
        .results-heading {
            font-size: clamp(1.25rem, 2.5vw, 1.5rem);
            font-weight: 700;
            margin: 0;
            padding: 4px 0;
        }

        /* Test Case Cards */
        .tc-header {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 8px;
            margin-bottom: 8px;
        }
        .tc-id-badge {
            background-color: rgba(59, 130, 246, 0.18);
            color: #60a5fa;
            border: 1px solid rgba(59, 130, 246, 0.35);
            padding: 2px 10px;
            border-radius: 6px;
            font-size: 0.8rem;
            font-weight: 700;
        }
        .tc-scenario-tag {
            background-color: rgba(148, 163, 184, 0.14);
            color: #cbd5e1;
            padding: 2px 10px;
            border-radius: 6px;
            font-size: 0.8rem;
            font-weight: 600;
        }
        .tc-desc {
            font-weight: 600;
            font-size: 0.98rem;
            margin-bottom: 10px;
            line-height: 1.45;
        }
        .tc-label {
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: #94a3b8;
            font-weight: 600;
            margin-bottom: 3px;
        }
        .tc-body {
            font-size: 0.92rem;
            line-height: 1.55;
            white-space: pre-wrap;
            word-break: break-word;
            margin-bottom: 10px;
        }

        /* Floating Upward Arrow Button */
        .scroll-top-btn {
            position: fixed;
            bottom: 24px;
            right: 24px;
            z-index: 9999;
            width: 44px;
            height: 44px;
            border-radius: 50%;
            background: linear-gradient(135deg, #6366f1 0%, #0ea5e9 100%);
            color: #ffffff !important;
            text-decoration: none !important;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
            font-weight: 700;
            box-shadow: 0 4px 14px rgba(14, 165, 233, 0.45);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .scroll-top-btn:hover {
            transform: translateY(-3px);
            box-shadow: 0 6px 20px rgba(14, 165, 233, 0.65);
        }

        @media (max-width: 640px) {
            .block-container {
                padding-left: 1rem !important;
                padding-right: 1rem !important;
            }
            div[data-testid="stDownloadButton"] {
                justify-content: stretch;
            }
            div[data-testid="stButton"] button[kind="primary"],
            div[data-testid="stButton"] button[kind="secondary"],
            div[data-testid="stDownloadButton"] button {
                width: 100% !important;
                min-width: 100% !important;
            }
            .scroll-top-btn {
                bottom: 16px;
                right: 16px;
                width: 40px;
                height: 40px;
            }
        }

        .custom-footer {
            text-align: center;
            color: #64748b;
            font-size: 0.85rem;
            padding-top: 12px;
            padding-bottom: 16px;
        }
    </style>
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


# Top Anchor for Quick Scroll-to-Top Navigation
st.markdown('<div id="top-section"></div>', unsafe_allow_html=True)

st.markdown('<div class="agent-badge">🤖 AI-Assisted QA Agent</div>', unsafe_allow_html=True)
st.markdown('<h1 class="agent-title">Test Case Generator Agent</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="agent-subtitle">Analyze software requirements, uncover hidden edge cases, and export structured Excel test suites in seconds.</p>',
    unsafe_allow_html=True,
)
st.divider()

api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")

with st.container(border=True):
    st.subheader("📋 Enter Requirement")

    requirement = st.text_area(
        "Requirement Description",
        key="requirement_input",
        height=140,
        placeholder=(
            "Example: Users should be able to log in using a registered email and password. "
            "Display an error message for invalid credentials and lock the account after 3 failed attempts."
        ),
    )

    btn_col1, btn_col2, _ = st.columns([1.4, 0.8, 1.8])
    with btn_col1:
        generate_clicked = st.button("✨ Generate Test Cases", type="primary")
    with btn_col2:
        st.button("🔄 Reset", on_click=reset_app)

if generate_clicked:
    if not api_key:
        st.error("Missing GEMINI_API_KEY. Please add it in Streamlit App Settings -> Secrets.")
    elif not requirement.strip():
        st.warning("Please enter a requirement before clicking Generate Test Cases.")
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

                models_to_try = [
                    "gemini-3.5-flash-lite",
                    "gemini-3.8-flash",
                    "gemini-3.6-flash",
                    "gemini-4-hydrogen",
                ]

                response = None
                for model_name in models_to_try:
                    try:
                        response = client.models.generate_content(
                            model=model_name,
                            contents=prompt,
                            config=types.GenerateContentConfig(
                                response_mime_type="application/json",
                                response_schema=TestCaseList,
                                temperature=0.2,
                            ),
                        )
                        if response and response.text:
                            break
                    except Exception:
                        continue

                if response and response.text:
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
                else:
                    st.session_state.generated_df = None
                    st.warning(
                        "⏳ AI servers are currently experiencing high demand. "
                        "Please wait a few seconds and click Generate Test Cases again!"
                    )

            except Exception:
                st.session_state.generated_df = None
                st.warning(
                    "⏳ AI servers are currently experiencing high demand. "
                    "Please wait a few seconds and click Generate Test Cases again!"
                )


if st.session_state.generated_df is not None:
    df = st.session_state.generated_df
    st.write("")

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="TestCases")
    excel_data = output.getvalue()

    head_col, dl_col = st.columns([1.2, 1], vertical_alignment="center")
    with head_col:
        st.markdown(
            f'<div class="results-heading">📊 Generated Test Cases ({len(df)})</div>',
            unsafe_allow_html=True,
        )
    with dl_col:
        st.download_button(
            label="📥 Download Test Cases (Excel)",
            data=excel_data,
            file_name="QA_Agent_Test_Cases.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="top_download_btn",
        )

    st.write("")

    for _, row in df.iterrows():
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="tc-header">
                    <span class="tc-id-badge">{row['Test Case ID']}</span>
                    <span class="tc-scenario-tag">{row['Test Scenario']}</span>
                </div>
                <div class="tc-desc">{row['Test Case Description']}</div>
                <div class="tc-label">Test Steps</div>
                <div class="tc-body">{row['Test Steps']}</div>
                <div class="tc-label">Expected Result</div>
                <div class="tc-body" style="margin-bottom: 0;">{row['Expected Result']}</div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        '<a href="#top-section" class="scroll-top-btn" title="Back to Top">↑</a>',
        unsafe_allow_html=True,
    )

st.markdown("---")
st.markdown(
    '<div class="custom-footer">© 2026 Jayesh Dhole • AI-Assisted QA Agent. All rights reserved.</div>',
    unsafe_allow_html=True,
)

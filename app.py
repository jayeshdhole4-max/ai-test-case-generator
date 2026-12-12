import io
import json
import os
from google import genai
from google.genai import types
import pandas as pd
from pydantic import BaseModel
import streamlit as st

# 1. Centered single-column layout with collapsed sidebar
st.set_page_config(
    page_title="AI-Assisted QA Agent | Test Case Generator",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# 2. Custom CSS for Badges, Gradient Buttons, Italic Watermark & Footer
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
            color: #94a3b8;
            font-size: 1.05rem;
            margin-bottom: 10px;
        }

        /* Italic Watermark Placeholder inside Text Area */
        div[data-testid="stTextArea"] textarea::placeholder {
            font-style: italic !important;
            color: rgba(148, 163, 184, 0.55) !important;
        }

        /* Primary Button (Generate Test Cases) - Purple to Blue Gradient */
        div[data-testid="stButton"] button[kind="primary"] {
            background: linear-gradient(90deg, #6366f1 0%, #0ea5e9 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            padding: 0.55rem 1.2rem !important;
            box-shadow: 0 4px 14px rgba(14, 165, 233, 0.3) !important;
            transition: all 0.2s ease-in-out !important;
        }
        div[data-testid="stButton"] button[kind="primary"]:hover {
            opacity: 0.92 !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 18px rgba(14, 165, 233, 0.45) !important;
        }

        /* Secondary Button (Reset) - Dark Sleek Button */
        div[data-testid="stButton"] button[kind="secondary"] {
            background-color: #1e2025 !important;
            color: #e2e8f0 !important;
            border: 1px solid #333842 !important;
            border-radius: 10px !important;
            font-weight: 500 !important;
            padding: 0.55rem 1rem !important;
            transition: all 0.2s ease-in-out !important;
        }
        div[data-testid="stButton"] button[kind="secondary"]:hover {
            background-color: #282c34 !important;
            border-color: #4b5563 !important;
        }

        /* Download Button - Greenish Gradient matching Generate Button */
        div[data-testid="stDownloadButton"] button {
            background: linear-gradient(90deg, #059669 0%, #10b981 100%) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            padding: 0.55rem 1.4rem !important;
            box-shadow: 0 4px 14px rgba(16, 185, 129, 0.3) !important;
            transition: all 0.2s ease-in-out !important;
        }
        div[data-testid="stDownloadButton"] button:hover {
            opacity: 0.92 !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 18px rgba(16, 185, 129, 0.45) !important;
        }

        /* Copyright Footer */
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


# 3. Pydantic Schema for Structured Output
class TestCase(BaseModel):
    test_scenario: str
    test_case_id: str
    test_case_description: str
    test_steps: str
    expected_result: str


class TestCaseList(BaseModel):
    test_cases: list[TestCase]


# 4. Session State Initialization
if "requirement_input" not in st.session_state:
    st.session_state.requirement_input = ""
if "generated_df" not in st.session_state:
    st.session_state.generated_df = None


def reset_app():
    st.session_state.requirement_input = ""
    st.session_state.generated_df = None


# 5. Top Header Section
st.markdown('<div class="agent-badge">🤖 AI-Assisted QA Agent</div>', unsafe_allow_html=True)
st.title("Test Case Generator Agent")
st.markdown(
    '<p class="agent-subtitle">Analyze software requirements, uncover hidden edge cases, and export structured Excel test suites in seconds.</p>',
    unsafe_allow_html=True,
)
st.divider()

api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")

# 6. Enter Requirement Box (Bordered Container)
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

    col1, col2 = st.columns([3, 1])
    with col1:
        generate_clicked = st.button(
            "✨ Generate Test Cases", type="primary", use_container_width=True
        )
    with col2:
        st.button("🔄 Reset", on_click=reset_app, use_container_width=True)

# 7. AI Generation Logic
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

# 8. Generated Test Cases Section (Appears below only after generation)
if st.session_state.generated_df is not None:
    df = st.session_state.generated_df
    st.write("")
    st.subheader("📊 Generated Test Cases")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Test Scenario": st.column_config.TextColumn("Test Scenario", width="medium"),
            "Test Case ID": st.column_config.TextColumn("Test Case ID", width="small"),
            "Test Case Description": st.column_config.TextColumn("Test Case Description", width="medium"),
            "Test Steps": st.column_config.TextColumn("Test Steps", width="large"),
            "Expected Result": st.column_config.TextColumn("Expected Result", width="medium"),
        },
    )

    st.write("")
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="TestCases")
    excel_data = output.getvalue()

    st.download_button(
        label="📥 Download Test Cases (Excel)",
        data=excel_data,
        file_name="QA_Agent_Test_Cases.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

# 9. Copyright Footer
st.markdown("---")
st.markdown(
    '<div class="custom-footer">© 2026 Jayesh Dhole • AI-Assisted QA Agent. All rights reserved.</div>',
    unsafe_allow_html=True,
)

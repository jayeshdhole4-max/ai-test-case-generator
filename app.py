import io
import json
import os
from google import genai
from google.genai import types
import pandas as pd
from pydantic import BaseModel
import streamlit as st

# 1. Wide layout for a modern SaaS dashboard feel
st.set_page_config(
    page_title="AI-Assisted QA Agent | Test Case Generator",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Custom CSS (Theme-adaptive colors & clean card styling)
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
        div[data-testid="stMetric"] {
            background-color: rgba(59, 130, 246, 0.08);
            border: 1px solid rgba(59, 130, 246, 0.25);
            padding: 12px 16px;
            border-radius: 10px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# 3. Pydantic Schema (Added Test Type & Priority for richer QA output)
class TestCase(BaseModel):
    test_case_id: str
    test_type: str
    priority: str
    test_scenario: str
    test_case_description: str
    test_steps: str
    expected_result: str


class TestCaseList(BaseModel):
    test_cases: list[TestCase]


# 4. Session State Initialization
SAMPLE_REQUIREMENT = """Promo Code Discount on Checkout:
1. Logged-in users can apply one promo code per order on the checkout screen before payment.
2. Valid promo codes apply a 10% discount only if the cart subtotal is at least ₹500.
3. The maximum discount is capped at ₹200 regardless of the cart total.
4. Expired, invalid, or already-used promo codes must show an inline error message without altering the cart total.
5. Removing an item that drops the cart subtotal below ₹500 automatically revokes the applied promo code."""

if "requirement_input" not in st.session_state:
    st.session_state.requirement_input = ""
if "generated_df" not in st.session_state:
    st.session_state.generated_df = None


def reset_app():
    st.session_state.requirement_input = ""
    st.session_state.generated_df = None


def load_sample():
    st.session_state.requirement_input = SAMPLE_REQUIREMENT


# 5. Sidebar Configuration
with st.sidebar:
    st.header("⚙️ QA Agent Settings")
    coverage_options = st.multiselect(
        "Test Coverage Scope",
        ["Positive / Happy Path", "Negative / Validation", "Boundary Value", "Security & Edge Cases"],
        default=["Positive / Happy Path", "Negative / Validation", "Boundary Value", "Security & Edge Cases"],
    )
    max_cases = st.slider("Target Test Cases", min_value=4, max_value=15, value=8)
    st.divider()
    st.info("💡 **Tip:** Include business rules, field limits, and error states for higher accuracy.")

# 6. Header Section
st.markdown('<div class="agent-badge">🤖 AI-Assisted QA Agent</div>', unsafe_allow_html=True)
st.title("Test Case Generator Agent")
st.markdown(
    '<p class="agent-subtitle">Analyze software requirements, uncover hidden edge cases, and export structured Excel test suites in seconds.</p>',
    unsafe_allow_html=True,
)
st.divider()

api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")

# 7. Split-Screen Layout (Left: Input | Right: Output)
left_col, right_col = st.columns([1, 1.45], gap="large")

with left_col:
    with st.container(border=True):
        st.subheader("📝 Requirement Input")
        
        # Quick Sample Loader right above the text area
        st.button("📋 Load Sample Requirement", on_click=load_sample, use_container_width=True)

        requirement = st.text_area(
            "Paste Requirement / User Story:",
            key="requirement_input",
            height=240,
            placeholder=(
                "Example: Users should be able to log in using a registered email and password. "
                "Display an error message for invalid credentials and lock the account after 3 failed attempts."
            ),
        )

        btn_col1, btn_col2 = st.columns([2.5, 1])
        with btn_col1:
            generate_clicked = st.button(
                "✨ Generate Test Cases", type="primary", use_container_width=True
            )
        with btn_col2:
            st.button("🔄 Reset", on_click=reset_app, use_container_width=True)

    if generate_clicked:
        if not api_key:
            st.error("Missing GEMINI_API_KEY. Please add it in Streamlit App Settings -> Secrets.")
        elif not requirement.strip():
            st.warning("Please paste a requirement or click 'Load Sample Requirement'.")
        else:
            with st.spinner("🤖 QA Agent is analyzing requirements & designing test cases..."):
                try:
                    client = genai.Client(api_key=api_key)
                    coverage_str = ", ".join(coverage_options) if coverage_options else "All standard QA scenarios"
                    
                    prompt = f"""
                    You are a senior QA Automation & Test Design Agent. Analyze the following software requirement and generate around {max_cases} comprehensive test cases covering:
                    {coverage_str}

                    Rules:
                    - Classify 'test_type' strictly as one of: Positive, Negative, Boundary, or Security.
                    - Classify 'priority' strictly as: High, Medium, or Low.
                    - Format 'test_steps' as numbered steps on separate lines (e.g., "1. Step one\\n2. Step two").
                    - Use IDs like TC_01, TC_02, etc.

                    Requirement:
                    {requirement}
                    """

                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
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
                            "ID": tc["test_case_id"],
                            "Type": tc["test_type"],
                            "Priority": tc["priority"],
                            "Test Scenario": tc["test_scenario"],
                            "Description": tc["test_case_description"],
                            "Test Steps": tc["test_steps"],
                            "Expected Result": tc["expected_result"],
                        })

                    st.session_state.generated_df = pd.DataFrame(rows)

                except Exception as e:
                    st.error(f"Agent encountered an error: {e}")

with right_col:
    st.subheader("📊 Generated Test Suite")

    if st.session_state.generated_df is not None:
        df = st.session_state.generated_df

        # KPI Metrics Row
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Cases", len(df))
        m2.metric("Positive", len(df[df["Type"].str.contains("Positive", case=False, na=False)]))
        m3.metric("Negative", len(df[df["Type"].str.contains("Negative", case=False, na=False)]))
        m4.metric("Boundary / Edge", len(df[df["Type"].str.contains("Boundary|Security", case=False, na=False)]))

        st.write("")

        # Formatted Dataframe with proper column widths
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            height=380,
            column_config={
                "ID": st.column_config.TextColumn("ID", width="small"),
                "Type": st.column_config.TextColumn("Type", width="small"),
                "Priority": st.column_config.TextColumn("Priority", width="small"),
                "Test Steps": st.column_config.TextColumn("Test Steps", width="large"),
                "Expected Result": st.column_config.TextColumn("Expected Result", width="medium"),
            },
        )

        # Excel Export
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="TestCases")
        excel_data = output.getvalue()

        st.download_button(
            label="📥 Download Export-Ready Excel Suite (.xlsx)",
            data=excel_data,
            file_name="QA_Agent_Test_Cases.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True,
        )
    else:
        # Empty State Placeholder so the right side looks intentional before generation
        with st.container(border=True):
            st.info(
                "👈 **Ready to generate!**\n\n"
                "Paste a requirement on the left (or click **Load Sample Requirement**) and hit **Generate Test Cases** to view your test suite here."
            )

st.markdown("---")
st.caption("Built by Jayesh Dhole • AI-Assisted QA Prototype")

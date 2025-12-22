import streamlit as st
import pandas as pd
from io import BytesIO

# Page config
st.set_page_config(page_title="AI Test Case Generator", layout="centered")

st.title("🤖 AI Test Case Generator")
st.caption("GenAI-powered QA Assistant")

st.divider()

# Requirement input
st.subheader("📋 Enter Requirement")

with st.form("requirement_form"):
    req_title = st.text_input("Requirement Title")
    req_desc = st.text_area(
        "Requirement Description",
        placeholder="Example: User should be able to login using valid username and password"
    )
    generate = st.form_submit_button("🧠 Generate Test Cases")

# AI logic (simulation)
def generate_test_cases(requirement_text):
    data = [
        {
            "Test Scenario": "Valid Flow",
            "Test Case ID": "TC_01",
            "Test Case Description": "Verify functionality with valid input",
            "Test Steps": "1. Enter valid data\n2. Click submit",
            "Expected Result": "System processes successfully"
        },
        {
            "Test Scenario": "Invalid Input",
            "Test Case ID": "TC_02",
            "Test Case Description": "Verify validation for invalid input",
            "Test Steps": "1. Enter invalid data\n2. Click submit",
            "Expected Result": "Validation error is shown"
        },
        {
            "Test Scenario": "Boundary Case",
            "Test Case ID": "TC_03",
            "Test Case Description": "Verify boundary value handling",
            "Test Steps": "1. Enter boundary value\n2. Click submit",
            "Expected Result": "System handles boundary correctly"
        }
    ]
    return pd.DataFrame(data)

# Output
if generate and req_desc:
    st.divider()
    st.subheader("📊 Generated Test Cases")

    df = generate_test_cases(req_desc)
    st.dataframe(df, use_container_width=True)

    # Excel export
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="TestCases")

    st.download_button(
        "⬇️ Download Test Cases (Excel)",
        data=output.getvalue(),
        file_name="AI_Test_Cases.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

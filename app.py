import io
import json
import os
from google import genai
from google.genai import types
import pandas as pd
from pydantic import BaseModel
import streamlit as st

st.set_page_config(page_title="AI Test Case Generator", page_icon="🧪", layout="wide")
st.title("🧪 AI Test Case Generator")
st.write("Paste a software requirement below to generate structured test cases and export them to Excel.")


class TestCase(BaseModel):
    test_scenario: str
    test_case_id: str
    test_case_description: str
    test_steps: str
    expected_result: str


class TestCaseList(BaseModel):
    test_cases: list[TestCase]


api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")

requirement = st.text_area(
    "Enter Feature / User Story Requirement:",
    height=150,
    placeholder="Example: When a user enters a promo code at checkout, validate if it is active and meets the ₹1,000 minimum cart value...",
)

if st.button("Generate Test Cases", type="primary"):
    if not api_key:
        st.error("Missing GEMINI_API_KEY. Please add it in Streamlit App Settings -> Secrets.")
    elif not requirement.strip():
        st.warning("Please enter a requirement first.")
    else:
        with st.spinner("Analyzing requirement and generating test cases..."):
            try:
                client = genai.Client(api_key=api_key)
                prompt = f"""
                You are a senior QA Engineer. Analyze the following software requirement and generate comprehensive test cases covering:
                - Positive / Happy Path flows
                - Negative / Invalid input validations
                - Boundary value conditions
                - Edge cases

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

                df = pd.DataFrame(rows)
                st.success(f"Generated {len(df)} test cases!")
                st.dataframe(df, use_container_width=True, hide_index=True)

                output = io.BytesIO()
                with pd.ExcelWriter(output, engine="openpyxl") as writer:
                    df.to_excel(writer, index=False, sheet_name="TestCases")
                excel_data = output.getvalue()

                st.download_button(
                    label="📥 Download Test Cases (Excel)",
                    data=excel_data,
                    file_name="AI_Test_Cases.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

            except Exception as e:
                st.error(f"Error generating test cases: {e}")

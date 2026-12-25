
import os
from datetime import date
from decimal import Decimal

import pandas as pd
import requests
import streamlit as st


# =====================================
# 1. APPLICATION CONFIGURATION
# =====================================

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8001"
).rstrip("/")

st.set_page_config(
    page_title="AI Expense Tracker",
    page_icon="💰",
    layout="wide"
)

# =====================================
# 2. SESSION STATE
# =====================================

if "token" not in st.session_state:
    st.session_state.token = None

if "email" not in st.session_state:
    st.session_state.email = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# =====================================
# 3. API HELPER
# =====================================

def api_request(method, endpoint, data=None):
    """Send authenticated requests to FastAPI."""

    headers = {}

    if st.session_state.token:
        headers["Authorization"] = (
            f"Bearer {st.session_state.token}"
        )

    try:
        response = requests.request(
            method,
            f"{API_URL}{endpoint}",
            json=data,
            headers=headers,
            timeout=180 if endpoint == "/ask" else 30
        )

        if response.status_code == 204:
            return None, None

        try:
            result = response.json()
        except ValueError:
            result = {}

        if response.status_code == 401:
            return None, (
                "Your session has expired. "
                "Please log out and log in again."
            )

        if response.status_code >= 400:
            detail = result.get(
                "detail",
                f"HTTP {response.status_code}"
            )

            return None, str(detail)

        return result, None

    except requests.exceptions.Timeout:
        return None, "Request timed out."

    except requests.exceptions.ConnectionError:
        return None, (
            "Cannot connect to FastAPI. "
            "Make sure the backend is running."
        )

    except requests.exceptions.RequestException as error:
        return None, str(error)


# =====================================
# 4. APPLICATION HEADER
# =====================================

st.title("💰 AI Expense Tracker")

st.caption(
    "Track expenses, manage budgets, "
    "and get AI-powered financial education."
)


# =====================================
# 5. LOGIN AND REGISTER
# =====================================

if not st.session_state.token:

    login_tab, register_tab = st.tabs(
        ["🔐 Login", "📝 Register"]
    )

    with login_tab:

        with st.form("login_form"):

            email = st.text_input(
                "Email",
                key="login_email"
            )

            password = st.text_input(
                "Password",
                type="password",
                key="login_password"
            )

            login_submitted = st.form_submit_button(
                "Login"
            )

        if login_submitted:

            result, error = api_request(
                "POST",
                "/login",
                {
                    "email": email.strip(),
                    "password": password
                }
            )

            if error:
                st.error(error)

            else:
                st.session_state.token = result[
                    "access_token"
                ]

                st.session_state.email = email.strip()

                st.session_state.chat_history = []

                st.success("Login successful!")
                st.rerun()

    with register_tab:

        with st.form("register_form"):

            new_email = st.text_input(
                "Email",
                key="register_email"
            )

            new_password = st.text_input(
                "Password (minimum 8 characters)",
                type="password",
                key="register_password"
            )

            register_submitted = st.form_submit_button(
                "Create Account"
            )

        if register_submitted:

            result, error = api_request(
                "POST",
                "/register",
                {
                    "email": new_email.strip(),
                    "password": new_password
                }
            )

            if error:
                st.error(error)

            else:
                st.success(
                    "Account created successfully. "
                    "Please log in."
                )

    st.stop()


# =====================================
# 6. SIDEBAR
# =====================================

with st.sidebar:

    st.header("⚙️ Account")

    st.write(
        f"Logged in as: **{st.session_state.email}**"
    )

    if st.button("🚪 Logout"):

        st.session_state.token = None
        st.session_state.email = None
        st.session_state.chat_history = []

        st.rerun()

    st.divider()

    selected_page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Add Expense",
            "Expenses",
            "Budgets",
            "AI Assistant"
        ]
    )


# =====================================
# 7. DASHBOARD
# =====================================

if selected_page == "Dashboard":

    st.header("📊 Monthly Dashboard")

    today = date.today()

    col1, col2 = st.columns(2)

    with col1:

        year = st.number_input(
            "Year",
            min_value=2000,
            max_value=2100,
            value=today.year,
            step=1
        )

    with col2:

        month = st.selectbox(
            "Month",
            list(range(1, 13)),
            index=today.month - 1
        )

    summary, error = api_request(
        "GET",
        f"/budgets/summary?year={year}&month={month}"
    )

    if error:
        st.error(error)

    elif summary:

        budgets = summary.get("budgets", [])

        if not budgets:
            st.info(
                "No budgets created yet. "
                "Go to Budgets to add one."
            )

        for budget in budgets:

            st.subheader(budget["category"])

            monthly_limit = Decimal(
                str(budget["monthly_limit"])
            )

            spent = Decimal(
                str(budget["spent"])
            )

            remaining = Decimal(
                str(budget["remaining"])
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Monthly Budget",
                f"${monthly_limit:,.2f}"
            )

            c2.metric(
                "Spent",
                f"${spent:,.2f}"
            )

            c3.metric(
                "Remaining",
                f"${remaining:,.2f}"
            )

            if monthly_limit > 0:

                progress = min(
                    float(spent / monthly_limit),
                    1.0
                )

                st.progress(
                    max(0.0, progress)
                )

            if budget["over_budget"]:
                st.error(
                    "⚠️ You have exceeded your budget!"
                )
            else:
                st.success("✅ Within budget")

            st.divider()


# =====================================
# 8. ADD EXPENSE
# =====================================

elif selected_page == "Add Expense":

    st.header("➕ Add Expense")

    with st.form("expense_form"):

        amount = st.number_input(
            "Amount ($)",
            min_value=0.01,
            step=1.00,
            format="%.2f"
        )

        category = st.selectbox(
            "Category",
            [
                "Food",
                "Transportation",
                "Housing",
                "Utilities",
                "Shopping",
                "Healthcare",
                "Entertainment",
                "Other"
            ]
        )

        description = st.text_input(
            "Description",
            max_chars=500
        )

        expense_date = st.date_input(
            "Expense Date",
            value=date.today()
        )

        submitted = st.form_submit_button(
            "Save Expense"
        )

    if submitted:

        result, error = api_request(
            "POST",
            "/expenses",
            {
                "amount": f"{amount:.2f}",
                "category": category,
                "description": description,
                "expense_date": expense_date.isoformat()
            }
        )

        if error:
            st.error(error)

        else:
            st.success(
                "Expense saved successfully!"
            )

            st.json(result)


# =====================================
# 9. VIEW EXPENSES
# =====================================

elif selected_page == "Expenses":

    st.header("📋 My Expenses")

    expenses, error = api_request(
        "GET",
        "/expenses"
    )

    if error:
        st.error(error)

    elif expenses:

        df = pd.DataFrame(expenses)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        total = sum(
            Decimal(str(item["amount"]))
            for item in expenses
        )

        st.metric(
            "Total Expenses",
            f"${total:,.2f}"
        )

        st.subheader("Expenses by Category")

        chart_data = df.copy()

        chart_data["amount"] = pd.to_numeric(
            chart_data["amount"]
        )

        chart_data = (
            chart_data
            .groupby("category")["amount"]
            .sum()
            .reset_index()
        )

        st.bar_chart(
            chart_data.set_index("category")
        )

    else:
        st.info("No expenses found.")


# =====================================
# 10. BUDGET MANAGEMENT
# =====================================

elif selected_page == "Budgets":

    st.header("💳 My Budgets")

    with st.form("budget_form"):

        category = st.selectbox(
            "Budget Category",
            [
                "Food",
                "Transportation",
                "Housing",
                "Utilities",
                "Shopping",
                "Healthcare",
                "Entertainment",
                "Other"
            ]
        )

        monthly_limit = st.number_input(
            "Monthly Limit ($)",
            min_value=0.01,
            step=10.00,
            format="%.2f"
        )

        submitted = st.form_submit_button(
            "Create Budget"
        )

    if submitted:

        result, error = api_request(
            "POST",
            "/budgets",
            {
                "category": category,
                "monthly_limit": f"{monthly_limit:.2f}"
            }
        )

        if error:
            st.error(error)

        else:
            st.success(
                "Budget created successfully!"
            )

            st.rerun()

    budgets, error = api_request(
        "GET",
        "/budgets"
    )

    if error:
        st.error(error)

    elif budgets:

        st.dataframe(
            pd.DataFrame(budgets),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No budgets created yet.")


# =====================================
# 11. AI FINANCIAL ASSISTANT
# =====================================

elif selected_page == "AI Assistant":

    st.header("🤖 AI Financial Assistant")

    st.caption(
        "Ask questions about budgeting, "
        "grocery spending, savings, "
        "and financial education."
    )

    st.info(
        "AI responses are for financial education. "
        "They may contain errors and should not "
        "be treated as personalized financial advice."
    )

    if st.button("🗑️ Clear Chat"):

        st.session_state.chat_history = []
        st.rerun()

    # Display conversation history
    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            sources = message.get(
                "sources", []
            )

            if sources:

                with st.expander("📚 Sources"):

                    for source in sorted(
                        set(sources)
                    ):
                        st.write(source)

            confidence = message.get(
                "confidence"
            )

            if confidence:
                st.caption(
                    f"Retrieval confidence: {confidence}"
                )

    # Ask a new question
    question = st.chat_input(
        "Ask a financial question..."
    )

    if question:

        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Searching documents and generating answer..."
            ):

                result, error = api_request(
                    "POST",
                    "/ask",
                    {
                        "question": question
                    }
                )

            if error:

                answer = (
                    "Unable to generate an answer."
                )

                sources = []
                confidence = "none"

                st.error(error)

            else:

                answer = result.get(
                    "answer",
                    "No answer available."
                )

                sources = result.get(
                    "sources", []
                )

                confidence = result.get(
                    "confidence",
                    "none"
                )

                st.markdown(answer)

                if sources:

                    with st.expander("📚 Sources"):

                        for source in sorted(set(sources)):
                            st.write(source)

                st.caption(
                    f"Retrieval confidence: {confidence}"
                )

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": answer,
            "sources": sources,
            "confidence": confidence
        })

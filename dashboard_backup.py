import streamlit as st
from pathlib import Path

from pages_ui.overview import show_overview
from pages_ui.new_ticket import show_new_ticket


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="SupportAI | Intelligent Customer Support",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# 2. LOAD CUSTOM CSS
# =====================================================

def load_css():
    css_path = Path(__file__).resolve().parent / "styles" / "dashboard.css"

    if css_path.exists():
        with open(css_path, "r", encoding="utf-8") as file:
            st.markdown(
                f"<style>{file.read()}</style>",
                unsafe_allow_html=True
            )
    else:
        st.warning(
            "Custom CSS file not found. "
            "Expected location: styles/dashboard.css"
        )


load_css()


# =====================================================
# 3. SESSION STATE
# =====================================================

if "selected_page" not in st.session_state:
    st.session_state.selected_page = "📊 Overview"


# =====================================================
# 4. SIDEBAR NAVIGATION
# =====================================================

with st.sidebar:

    st.markdown(
        """
        <div class="sidebar-brand">
            <h2>🤖 SupportAI</h2>
            <p>Intelligent Customer Support Platform</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### Navigation")

    navigation_options = [
        "📊 Overview",
        "📩 New Ticket",
        "🧠 AI Analysis",
        "👨‍💼 Human Review",
        "📜 Review History"
    ]

    selected_page = st.radio(
        "Navigation",
        navigation_options,
        index=navigation_options.index(
            st.session_state.selected_page
        ),
        label_visibility="collapsed"
    )

    st.session_state.selected_page = selected_page

    st.divider()

    st.markdown(
        """
        <div class="system-status">
            🟢 System Online
        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption("Five-Agent Intelligent System")

    with st.expander("View AI Agents"):

        st.markdown("**Agent 1:** Ticket Understanding")
        st.markdown("**Agent 2:** Decision Making")
        st.markdown("**Agent 3:** Knowledge Retrieval")
        st.markdown("**Agent 4:** Response Generation")
        st.markdown("**Agent 5:** Feedback Adaptability")

    st.divider()

    st.caption("Database: SQLite")
    st.caption("AI Models: Machine Learning + Gemini")
    st.caption("Architecture: Multi-Agent System")


# =====================================================
# 5. MAIN DASHBOARD
# =====================================================

if selected_page == "📊 Overview":

    show_overview()


# =====================================================
# 6. NEW TICKET PAGE
# =====================================================

elif selected_page == "📩 New Ticket":

    show_new_ticket()


# =====================================================
# 7. AI ANALYSIS PAGE
# =====================================================

elif selected_page == "🧠 AI Analysis":

    st.title("🧠 AI Agent Analysis")

    st.caption(
        "Understand how the five AI agents process "
        "customer support tickets."
    )

    st.divider()

    st.info(
        "Detailed AI agent processing results "
        "will be integrated into this section."
    )

    st.markdown("### Five-Agent Processing Workflow")

    agents = [
        (
            "Agent 1 — Ticket Understanding",
            "Classifies ticket type, priority, and department."
        ),
        (
            "Agent 2 — Decision Making",
            "Recommends ticket routing and actions."
        ),
        (
            "Agent 3 — Knowledge Retrieval",
            "Retrieves relevant company policies using RAG."
        ),
        (
            "Agent 4 — Response Generation",
            "Generates a customer response draft using Gemini."
        ),
        (
            "Agent 5 — Feedback Adaptability",
            "Retrieves similar previously approved tickets."
        )
    ]

    for name, description in agents:

        with st.expander(name):
            st.write(description)

    st.warning(
        "All AI-generated decisions and responses "
        "require human review."
    )


# =====================================================
# 8. HUMAN REVIEW PAGE
# =====================================================

elif selected_page == "👨‍💼 Human Review":

    st.title("👨‍💼 Human Review & Approval")

    st.caption(
        "Review AI-generated classifications, "
        "recommended actions, and customer responses."
    )

    st.divider()

    st.info(
        "The existing human review interface "
        "will be connected here."
    )

    st.markdown("### Human Review Process")

    st.markdown(
        """
        **Step 1:** Select a pending customer ticket.

        **Step 2:** Review the AI predictions.

        **Step 3:** Examine feedback from previously approved tickets.

        **Step 4:** Correct classifications if necessary.

        **Step 5:** Edit the customer response.

        **Step 6:** Approve or reject the ticket.
        """
    )

    st.warning(
        "Approval records the human decision. "
        "It does not automatically send an email."
    )


# =====================================================
# 9. REVIEW HISTORY PAGE
# =====================================================

elif selected_page == "📜 Review History":

    st.title("📜 Human Review History")

    st.caption(
        "View previous human decisions and "
        "track reviewed customer tickets."
    )

    st.divider()

    st.info(
        "The review history interface "
        "will be connected here."
    )

    st.markdown("### Review History Features")

    st.markdown(
        """
        - View previously reviewed tickets.
        - Identify approved and rejected tickets.
        - See reviewer names.
        - Examine review notes.
        - Track review dates.
        """
    )


# =====================================================
# 10. FOOTER
# =====================================================

st.divider()

st.caption(
    "SupportAI | Intelligent Customer Support System | "
    "Five-Agent Architecture | Human-in-the-Loop AI"
)
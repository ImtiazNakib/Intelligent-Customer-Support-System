# ============================================================
# SUPPORTAI — ADMIN DASHBOARD
# Intelligent Customer Support System
#
# Admin interface only
#
# Run:
# python -m streamlit run dashboard.py --server.port 8502
# ============================================================

import json
import sqlite3

from pathlib import Path

import pandas as pd
import streamlit as st

from pages_ui.overview import show_overview


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SupportAI | Admin Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# 2. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "tickets.db"

CSS_PATH = BASE_DIR / "styles" / "dashboard.css"


# ============================================================
# 3. LOAD ADMIN CSS
# ============================================================

def load_css():

    if CSS_PATH.exists():

        with open(CSS_PATH, "r", encoding="utf-8") as file:

            st.markdown(
                f"<style>{file.read()}</style>",
                unsafe_allow_html=True
            )

    else:

        st.warning(
            "Admin stylesheet not found: "
            "styles/dashboard.css"
        )


load_css()


# ============================================================
# 4. DATABASE FUNCTIONS
# ============================================================

def get_database_connection():

    connection = sqlite3.connect(
        DB_PATH,
        timeout=15
    )

    connection.row_factory = sqlite3.Row

    return connection


def load_tickets():

    if not DB_PATH.exists():
        return pd.DataFrame()

    try:

        with get_database_connection() as connection:

            tickets = pd.read_sql_query(
                """
                SELECT
                    id,
                    subject,
                    body,
                    ticket_type,
                    priority,
                    department,
                    action,
                    status,
                    created_at,
                    updated_at
                FROM tickets
                ORDER BY id DESC
                """,
                connection
            )

        return tickets

    except sqlite3.Error as error:

        st.error(
            f"Unable to load tickets: {error}"
        )

        return pd.DataFrame()


def load_reviews():

    if not DB_PATH.exists():
        return pd.DataFrame()

    try:

        with get_database_connection() as connection:

            reviews = pd.read_sql_query(
                """
                SELECT
                    r.ticket_id,
                    t.subject,
                    t.body,
                    r.review_status,
                    r.original_predictions,
                    r.original_response,
                    r.reviewed_response,
                    r.reviewer,
                    r.review_note,
                    r.reviewed_at,
                    t.created_at

                FROM ticket_reviews AS r

                LEFT JOIN tickets AS t
                    ON t.id = r.ticket_id

                ORDER BY r.ticket_id DESC
                """,
                connection
            )

        return reviews

    except sqlite3.Error as error:

        st.error(
            f"Unable to load review records: {error}"
        )

        return pd.DataFrame()


def load_processing_data(ticket_id):

    if not DB_PATH.exists():
        return None

    try:

        with get_database_connection() as connection:

            row = connection.execute(
                """
                SELECT processing_json
                FROM customer_portal_tickets
                WHERE ticket_id = ?
                """,
                (int(ticket_id),)
            ).fetchone()

        if row is None:
            return None

        return json.loads(row["processing_json"])

    except (sqlite3.Error, ValueError, TypeError):

        return None


# ============================================================
# 5. SESSION STATE
# ============================================================

NAVIGATION_OPTIONS = [
    "📊 Overview",
    "🎫 Ticket Management",
    "👨‍💼 Human Review",
    "💼 Business Output",
    "🤖 Technical / Agent Output",
    "📜 Review History"
]

if (
    "selected_page" not in st.session_state
    or st.session_state.selected_page not in NAVIGATION_OPTIONS
):

    st.session_state.selected_page = "📊 Overview"


# ============================================================
# 6. SIDEBAR NAVIGATION
# ============================================================

with st.sidebar:

    st.markdown(
        """
        <div class="sidebar-brand">
            <h2>🛡️ SupportAI</h2>
            <p>Admin Management Dashboard</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### Navigation")

    selected_page = st.radio(
        "Navigation",
        NAVIGATION_OPTIONS,
        index=NAVIGATION_OPTIONS.index(
            st.session_state.selected_page
        ),
        label_visibility="collapsed"
    )

    st.session_state.selected_page = selected_page

    st.divider()

    st.markdown("### System Information")

    st.markdown("🟢 Five-Agent Support System")

    with st.expander("🤖 View AI Agents"):

        st.markdown(
            "**Agent 1:** Ticket Understanding"
        )

        st.markdown(
            "**Agent 2:** Decision Making"
        )

        st.markdown(
            "**Agent 3:** Knowledge Retrieval"
        )

        st.markdown(
            "**Agent 4:** Response Generation"
        )

        st.markdown(
            "**Agent 5:** Feedback Adaptability"
        )

    st.divider()

    st.caption("Database: SQLite")

    st.caption("AI Models: SVM + Gemini")

    st.caption("Architecture: Multi-Agent System")

    st.caption("Access: Admin Interface")


# ============================================================
# 7. HELPER FUNCTIONS
# ============================================================

def display_ticket_details(ticket):

    st.markdown(
        f"### Ticket #{ticket['id']}"
    )

    st.markdown(
        f"**Subject:** {ticket['subject']}"
    )

    st.markdown("**Customer Message:**")

    st.write(ticket["body"])

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Ticket Type",
            str(ticket["ticket_type"])
        )

    with col2:

        st.metric(
            "Priority",
            str(ticket["priority"])
        )

    with col3:

        st.metric(
            "Department",
            str(ticket["department"])
        )

    st.markdown(
        f"**Recommended Action:** "
        f"{ticket['action']}"
    )

    st.markdown(
        f"**Current Status:** "
        f"{ticket['status']}"
    )


def select_ticket(tickets, key):

    if tickets.empty:

        st.info("No tickets are available.")

        return None

    ticket_ids = tickets["id"].tolist()

    selected_id = st.selectbox(
        "Select Ticket",
        ticket_ids,
        format_func=lambda ticket_id: (
            f"Ticket #{ticket_id} — "
            f"{tickets.loc[tickets['id'] == ticket_id, 'subject'].iloc[0]}"
        ),
        key=key
    )

    matching = tickets[
        tickets["id"] == selected_id
    ]

    if matching.empty:
        return None

    return matching.iloc[0]


# ============================================================
# 8. OVERVIEW
# ============================================================

def show_admin_overview():

    show_overview()


# ============================================================
# 9. TICKET MANAGEMENT
# ============================================================

def show_ticket_management():

    st.title("🎫 Ticket Management")

    st.caption(
        "View, search, and monitor customer support tickets."
    )

    st.divider()

    tickets = load_tickets()

    if tickets.empty:

        st.info("No customer tickets found.")

        return

    total_tickets = len(tickets)

    pending_tickets = (
        tickets["status"]
        .fillna("")
        .str.contains("Pending", case=False)
        .sum()
    )

    approved_tickets = (
        tickets["status"]
        .fillna("")
        .eq("Approved")
        .sum()
    )

    rejected_tickets = (
        tickets["status"]
        .fillna("")
        .eq("Rejected")
        .sum()
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Tickets",
        total_tickets
    )

    col2.metric(
        "Pending",
        pending_tickets
    )

    col3.metric(
        "Approved",
        approved_tickets
    )

    col4.metric(
        "Rejected",
        rejected_tickets
    )

    st.divider()

    search_text = st.text_input(
        "🔎 Search Tickets",
        placeholder="Search by ticket ID or subject..."
    )

    status_options = [
        "All Statuses"
    ] + sorted(
        tickets["status"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    selected_status = st.selectbox(
        "Filter by Status",
        status_options
    )

    filtered = tickets.copy()

    if search_text.strip():

        search_text = search_text.strip()

        filtered = filtered[
            filtered["subject"]
            .fillna("")
            .str.contains(
                search_text,
                case=False,
                regex=False
            )
            |
            filtered["id"]
            .astype(str)
            .str.contains(
                search_text,
                regex=False
            )
        ]

    if selected_status != "All Statuses":

        filtered = filtered[
            filtered["status"] == selected_status
        ]

    st.markdown(
        f"### Support Tickets ({len(filtered)})"
    )

    st.dataframe(
        filtered[
            [
                "id",
                "subject",
                "ticket_type",
                "priority",
                "department",
                "status",
                "created_at"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.markdown("### Ticket Details")

    selected_ticket = select_ticket(
        filtered,
        "ticket_management_selection"
    )

    if selected_ticket is not None:

        display_ticket_details(
            selected_ticket
        )


# ============================================================
# 10. HUMAN REVIEW
# ============================================================

def show_human_review():

    st.title("👨‍💼 Human Review & Approval")

    st.caption(
        "Review AI recommendations and customer response drafts."
    )

    st.divider()

    reviews = load_reviews()

    if reviews.empty:

        st.info("No review records found.")

        return

    pending = reviews[
        reviews["review_status"] == "Pending Human Review"
    ]

    approved = reviews[
        reviews["review_status"] == "Approved"
    ]

    rejected = reviews[
        reviews["review_status"] == "Rejected"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Awaiting Review",
        len(pending)
    )

    col2.metric(
        "Approved",
        len(approved)
    )

    col3.metric(
        "Rejected",
        len(rejected)
    )

    st.divider()

    if pending.empty:

        st.success(
            "There are no pending tickets to review."
        )

        return

    st.markdown("### Pending Review Queue")

    st.dataframe(
        pending[
            [
                "ticket_id",
                "subject",
                "review_status",
                "created_at"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    selected_id = st.selectbox(
        "Select Ticket for Review",
        pending["ticket_id"].tolist(),
        format_func=lambda ticket_id: (
            f"Ticket #{ticket_id}"
        ),
        key="human_review_selection"
    )

    selected_review = pending[
        pending["ticket_id"] == selected_id
    ].iloc[0]

    st.markdown(
        f"### Ticket #{selected_id}"
    )

    st.markdown(
        f"**Subject:** {selected_review['subject']}"
    )

    st.markdown("**Customer Message:**")

    st.write(
        selected_review["body"]
    )

    business_tab, technical_tab = st.tabs([
        "💼 Business Output",
        "🤖 Technical / Agent Output"
    ])

    with business_tab:

        st.markdown("### AI Recommendations")

        try:

            predictions = json.loads(
                selected_review["original_predictions"]
            )

            understanding = predictions.get(
                "understanding",
                {}
            )

            decision = predictions.get(
                "decision",
                {}
            )

            st.markdown(
                "**Ticket Classification**"
            )

            st.json(understanding)

            st.markdown(
                "**Recommended Decision**"
            )

            st.json(decision)

        except (ValueError, TypeError):

            st.info(
                "Prediction details are unavailable."
            )

        st.markdown("### Suggested Customer Response")

        st.text_area(
            "AI-generated draft",
            value=selected_review["original_response"] or "",
            height=180,
            disabled=True
        )

    with technical_tab:

        processing = load_processing_data(
            selected_id
        )

        if processing:

            st.markdown("### Agent Processing Results")

            for agent_name, data_key in [
                ("Agent 1 — Ticket Understanding", "understanding"),
                ("Agent 2 — Decision Making", "decision"),
                ("Agent 3 — Knowledge Retrieval", "policies"),
                ("Agent 4 — Response Generation", "response_metadata"),
                ("Agent 5 — Feedback Adaptability", "feedback"),
            ]:

                with st.expander(agent_name):

                    st.json(
                        processing.get(
                            data_key,
                            {}
                        )
                    )

        else:

            st.info(
                "Detailed processing records are unavailable "
                "for this ticket."
            )

    st.warning(
        "Approval and rejection controls will be connected "
        "to your existing human-review backend in the next step."
    )


# ============================================================
# 11. BUSINESS OUTPUT
# ============================================================

def show_business_output():

    st.title("💼 Business Output")

    st.caption(
        "Customer support decisions presented in a "
        "business-friendly format."
    )

    st.divider()

    tickets = load_tickets()

    if tickets.empty:

        st.info("No tickets available.")

        return

    selected_ticket = select_ticket(
        tickets,
        "business_output_selection"
    )

    if selected_ticket is None:
        return

    display_ticket_details(
        selected_ticket
    )

    st.divider()

    reviews = load_reviews()

    matching_reviews = reviews[
        reviews["ticket_id"] == selected_ticket["id"]
    ] if not reviews.empty else pd.DataFrame()

    if not matching_reviews.empty:

        review = matching_reviews.iloc[0]

        st.markdown("### Human Review Status")

        st.info(
            str(review["review_status"])
        )

        st.markdown("### Customer Response")

        if review["review_status"] == "Approved":

            st.write(
                review["reviewed_response"]
                or "No approved response recorded."
            )

        else:

            st.write(
                "The response has not yet received "
                "human approval."
            )


# ============================================================
# 12. TECHNICAL / AGENT OUTPUT
# ============================================================

def show_technical_output():

    st.title("🤖 Technical / Agent Output")

    st.caption(
        "Inspect the five-agent processing workflow "
        "and saved AI recommendations."
    )

    st.divider()

    tickets = load_tickets()

    if tickets.empty:

        st.info("No tickets available.")

        return

    selected_ticket = select_ticket(
        tickets,
        "technical_output_selection"
    )

    if selected_ticket is None:
        return

    ticket_id = int(
        selected_ticket["id"]
    )

    st.markdown(
        f"### Processing Results — Ticket #{ticket_id}"
    )

    processing = load_processing_data(
        ticket_id
    )

    if processing is None:

        st.info(
            "Detailed agent processing data is unavailable "
            "for this ticket. Older tickets may not have "
            "customer portal processing records."
        )

        reviews = load_reviews()

        if not reviews.empty:

            matching = reviews[
                reviews["ticket_id"] == ticket_id
            ]

            if not matching.empty:

                review = matching.iloc[0]

                st.markdown(
                    "### Saved AI Predictions"
                )

                try:

                    st.json(
                        json.loads(
                            review["original_predictions"]
                        )
                    )

                except (ValueError, TypeError):

                    st.write(
                        review["original_predictions"]
                    )

        return

    agents = [
        (
            "Agent 1 — Ticket Understanding",
            "understanding"
        ),
        (
            "Agent 2 — Decision Making",
            "decision"
        ),
        (
            "Agent 3 — Knowledge Retrieval",
            "policies"
        ),
        (
            "Agent 4 — Response Generation",
            "response_metadata"
        ),
        (
            "Agent 5 — Feedback Adaptability",
            "feedback"
        )
    ]

    for agent_name, key in agents:

        with st.expander(
            agent_name,
            expanded=False
        ):

            st.json(
                processing.get(
                    key,
                    {}
                )
            )

    st.divider()

    st.markdown("### Processing Architecture")

    st.code(
        """
Customer Ticket
      |
      v
Ticket Understanding Agent
      |
      v
Decision Agent
      |
      v
Knowledge Retrieval Agent
      |
      v
Response Generation Agent
      |
      v
Feedback Adaptability Agent
      |
      v
Human Review
      |
      v
Final Customer Response
        """,
        language="text"
    )


# ============================================================
# 13. REVIEW HISTORY
# ============================================================

def show_review_history():

    st.title("📜 Human Review History")

    st.caption(
        "View previous approval and rejection decisions."
    )

    st.divider()

    reviews = load_reviews()

    if reviews.empty:

        st.info(
            "No human review records found."
        )

        return

    completed = reviews[
        reviews["review_status"].isin([
            "Approved",
            "Rejected"
        ])
    ]

    if completed.empty:

        st.info(
            "No completed reviews found."
        )

        return

    st.markdown(
        f"### Completed Reviews ({len(completed)})"
    )

    st.dataframe(
        completed[
            [
                "ticket_id",
                "subject",
                "review_status",
                "reviewer",
                "review_note",
                "reviewed_at"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    selected_id = st.selectbox(
        "View Review Details",
        completed["ticket_id"].tolist(),
        key="review_history_selection"
    )

    selected_review = completed[
        completed["ticket_id"] == selected_id
    ].iloc[0]

    st.markdown(
        f"### Ticket #{selected_id}"
    )

    st.markdown(
        f"**Subject:** {selected_review['subject']}"
    )

    st.markdown(
        f"**Decision:** {selected_review['review_status']}"
    )

    st.markdown(
        f"**Reviewer:** {selected_review['reviewer'] or 'Not recorded'}"
    )

    st.markdown(
        f"**Review Notes:** {selected_review['review_note'] or 'None'}"
    )

    st.markdown(
        f"**Reviewed At:** {selected_review['reviewed_at'] or 'Not recorded'}"
    )

    st.markdown("### Final Customer Response")

    if selected_review["review_status"] == "Approved":

        st.write(
            selected_review["reviewed_response"]
            or "No final response recorded."
        )

    else:

        st.info(
            "This ticket was not approved."
        )


# ============================================================
# 14. MAIN DASHBOARD ROUTING
# ============================================================

if selected_page == "📊 Overview":

    show_admin_overview()

elif selected_page == "🎫 Ticket Management":

    show_ticket_management()

elif selected_page == "👨‍💼 Human Review":

    show_human_review()

elif selected_page == "💼 Business Output":

    show_business_output()

elif selected_page == "🤖 Technical / Agent Output":

    show_technical_output()

elif selected_page == "📜 Review History":

    show_review_history()


# ============================================================
# 15. FOOTER
# ============================================================

st.divider()

st.caption(
    "SupportAI | Admin Dashboard | "
    "Five-Agent Intelligent System | "
    "Human-in-the-Loop AI"
)
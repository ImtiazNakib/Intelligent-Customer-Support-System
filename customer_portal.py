"""
SupportAI — Customer Support Portal

Customer-facing Streamlit application.

Features:
1. Customer-friendly welcome banner
2. Animated horizontal support workflow
3. Submit support requests
4. Five-agent ticket processing
5. SQLite ticket storage
6. Human review workflow
7. Private ticket tracking
8. Help Centre

Run:
python -m streamlit run customer_portal.py --server.port 8501

The admin dashboard runs separately using dashboard.py.
"""

# ============================================================
# 1. IMPORTS
# ============================================================

import hashlib
import json
import re
import secrets
import sqlite3

from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from ticket_understanding_agent import TicketUnderstandingAgent
from decision_agent import DecisionAgent
from knowledge_agent import KnowledgeAgent
from response_agent import ResponseAgent
from ticket_memory import TicketMemory
from feedback_agent import FeedbackAgent


# ============================================================
# 2. PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "tickets.db"

CSS_PATH = BASE_DIR / "styles" / "customer.css"


# ============================================================
# 3. STREAMLIT CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SupportAI | Customer Support",
    page_icon="🎧",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ============================================================
# 4. LOAD CUSTOMER CSS
# ============================================================

def load_customer_css():

    if CSS_PATH.exists():

        with open(CSS_PATH, "r", encoding="utf-8") as file:

            css = file.read()

        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True
        )

    else:

        st.warning(
            "Customer stylesheet not found: "
            "styles/customer.css"
        )


load_customer_css()


# ============================================================
# 5. FIXED HTML RENDERING FUNCTION
# ============================================================

def render_html(html):
    """
    Render custom HTML correctly in Streamlit.

    Removes indentation from every HTML line.

    This prevents Streamlit from interpreting
    indented HTML as Markdown code blocks.
    """

    cleaned_html = "\n".join(
        line.strip()
        for line in html.splitlines()
        if line.strip()
    )

    st.markdown(
        cleaned_html,
        unsafe_allow_html=True
    )


# ============================================================
# 6. DATABASE INITIALIZATION
# ============================================================

def initialize_portal():
    """
    Create customer portal tracking records.

    Existing tickets and ticket_reviews tables
    are preserved.
    """

    with sqlite3.connect(DB_PATH, timeout=15) as conn:

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS customer_portal_tickets (

                ticket_id INTEGER PRIMARY KEY,

                tracking_hash TEXT NOT NULL UNIQUE,

                customer_name TEXT NOT NULL,

                customer_email TEXT,

                processing_json TEXT NOT NULL,

                created_at TEXT NOT NULL,

                FOREIGN KEY (ticket_id)
                REFERENCES tickets(id)

            )
            """
        )


initialize_portal()


# ============================================================
# 7. PRIVATE TRACKING TOKEN
# ============================================================

def hash_token(token):

    return hashlib.sha256(
        token.strip().encode("utf-8")
    ).hexdigest()


# ============================================================
# 8. LOAD FIVE AI AGENTS
# ============================================================

@st.cache_resource
def load_agents():

    understanding_agent = TicketUnderstandingAgent()

    decision_agent = DecisionAgent()

    knowledge_agent = KnowledgeAgent()

    response_agent = ResponseAgent()

    feedback_agent = FeedbackAgent()

    return (
        understanding_agent,
        decision_agent,
        knowledge_agent,
        response_agent,
        feedback_agent
    )


# ============================================================
# 9. SUBMIT CUSTOMER TICKET
# ============================================================

def submit_customer_ticket(name, email, subject, body):
    """
    Process a customer request through five agents.

    The final customer-facing response requires
    human review.
    """

    (
        understanding_agent,
        decision_agent,
        knowledge_agent,
        response_agent,
        feedback_agent
    ) = load_agents()

    memory = TicketMemory()

    # --------------------------------------------------------
    # AGENT 1 — UNDERSTAND CUSTOMER ISSUE
    # --------------------------------------------------------

    understanding = understanding_agent.analyze_ticket(
        subject,
        body
    )

    # --------------------------------------------------------
    # AGENT 2 — RECOMMEND ACTION
    # --------------------------------------------------------

    decision = decision_agent.make_decision(
        understanding,
        subject,
        body
    )

    # --------------------------------------------------------
    # AGENT 3 — FIND RELEVANT COMPANY POLICIES
    # --------------------------------------------------------

    policies = knowledge_agent.search_policy(
        f"{subject}\n{body}",
        top_k=3
    )

    # --------------------------------------------------------
    # AGENT 4 — PREPARE RESPONSE
    # --------------------------------------------------------

    response_data = response_agent.generate_response(
        subject,
        body,
        decision,
        policies
    )

    draft = response_data["response"]

    # --------------------------------------------------------
    # SAVE TICKET
    # --------------------------------------------------------

    ticket_id = memory.save_ticket(
        subject,
        body,
        decision
    )

    # All tickets require human review.

    memory.create_review(
        ticket_id,
        {
            "understanding": understanding,
            "decision": decision
        },
        draft
    )

    # --------------------------------------------------------
    # AGENT 5 — FIND SIMILAR PAST CASES
    # --------------------------------------------------------

    try:

        feedback = feedback_agent.suggest(
            subject,
            body,
            exclude_ticket_id=ticket_id
        )

    except Exception as exc:

        feedback = {
            "status": "Unavailable",
            "error": str(exc)
        }

    # --------------------------------------------------------
    # STORE AGENT PROCESSING INFORMATION
    # --------------------------------------------------------

    processing = {

        "understanding": understanding,

        "decision": decision,

        "policies": policies,

        "response_metadata": {
            key: value
            for key, value in response_data.items()
            if key != "response"
        },

        "feedback": feedback

    }

    # --------------------------------------------------------
    # GENERATE PRIVATE TRACKING REFERENCE
    # --------------------------------------------------------

    token = secrets.token_urlsafe(24)

    with sqlite3.connect(DB_PATH, timeout=15) as conn:

        conn.execute(
            """
            INSERT INTO customer_portal_tickets (

                ticket_id,
                tracking_hash,
                customer_name,
                customer_email,
                processing_json,
                created_at

            )

            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_id,
                hash_token(token),
                name,
                email or None,
                json.dumps(processing, default=str),
                datetime.now(timezone.utc).isoformat(
                    timespec="seconds"
                )
            )
        )

    return {

        "ticket_id": ticket_id,

        "token": token,

        "response": draft,

        "generator": response_data.get(
            "generator",
            "Automated response"
        )

    }


# ============================================================
# 10. LOOK UP CUSTOMER TICKET
# ============================================================

def lookup_customer_ticket(token):

    if not token or len(token) > 200:
        return None

    with sqlite3.connect(DB_PATH, timeout=15) as conn:

        conn.row_factory = sqlite3.Row

        row = conn.execute(
            """
            SELECT

                t.id,
                t.subject,
                t.status,
                t.created_at,

                r.review_status,
                r.original_response,
                r.reviewed_response,
                r.reviewed_at

            FROM customer_portal_tickets AS p

            JOIN tickets AS t
                ON t.id = p.ticket_id

            JOIN ticket_reviews AS r
                ON r.ticket_id = t.id

            WHERE p.tracking_hash = ?
            """,
            (hash_token(token),)
        ).fetchone()

        return dict(row) if row else None


# ============================================================
# 11. WELCOME BANNER
# ============================================================

render_html(
    """
    <div class="customer-hero">

        <div class="hero-content">

            <div class="hero-badge">
                CUSTOMER SUPPORT CENTRE
            </div>

            <h1>
                🎧 Welcome to SupportAI
            </h1>

            <p>
                We're here to help. Tell us what's happening,
                and our support team will take care of the rest.
            </p>

        </div>

        <div class="hero-decoration">
            ✨
        </div>

    </div>
    """
)


# ============================================================
# 12. INTRODUCTION
# ============================================================

st.markdown("## Simple, Reliable Customer Support")

st.write(
    "Submit your issue, receive a private tracking reference, "
    "and stay informed about your request."
)


# ============================================================
# 13. ANIMATED HORIZONTAL FLOWCHART
# ============================================================

st.markdown("## How Our Support Service Works")

render_html(
    """
    <div class="support-flow">

        <div class="flow-step">

            <div class="flow-icon">📝</div>

            <div class="flow-title">
                1. Describe
            </div>

            <div class="flow-description">
                Tell us about your issue.
            </div>

        </div>

        <div class="flow-arrow">➜</div>

        <div class="flow-step">

            <div class="flow-icon">📨</div>

            <div class="flow-title">
                2. Submit
            </div>

            <div class="flow-description">
                Send your support request.
            </div>

        </div>

        <div class="flow-arrow">➜</div>

        <div class="flow-step">

            <div class="flow-icon">🔎</div>

            <div class="flow-title">
                3. Track
            </div>

            <div class="flow-description">
                Save your private tracking reference.
            </div>

        </div>

        <div class="flow-arrow">➜</div>

        <div class="flow-step">

            <div class="flow-icon">👨‍💼</div>

            <div class="flow-title">
                4. Team Review
            </div>

            <div class="flow-description">
                Our support team reviews your request.
            </div>

        </div>

        <div class="flow-arrow">➜</div>

        <div class="flow-step">

            <div class="flow-icon">✅</div>

            <div class="flow-title">
                5. Response Ready
            </div>

            <div class="flow-description">
                Read the approved response.
            </div>

        </div>

    </div>
    """
)


# ============================================================
# 14. CUSTOMER NAVIGATION
# ============================================================

submit_tab, track_tab, help_tab = st.tabs(
    [
        "📩 Submit a Request",
        "🔎 Track My Request",
        "📚 Help Centre"
    ]
)


# ============================================================
# 15. SUBMIT SUPPORT REQUEST
# ============================================================

with submit_tab:

    st.markdown("## 📩 How Can We Help You?")

    st.write(
        "Please complete the form below. "
        "Our support team will review your request."
    )

    form_column, information_column = st.columns(
        [2, 1],
        gap="large"
    )

    # --------------------------------------------------------
    # CUSTOMER FORM
    # --------------------------------------------------------

    with form_column:

        with st.form(
            "customer_ticket_form",
            clear_on_submit=False
        ):

            st.markdown(
                "### Tell Us About Your Issue"
            )

            name = st.text_input(
                "Your name *",
                max_chars=80,
                placeholder="Enter your name"
            )

            email = st.text_input(
                "Email address (optional)",
                max_chars=200,
                placeholder="name@example.com",
                help="Email notifications are not available in this demo."
            )

            subject = st.text_input(
                "What do you need help with? *",
                max_chars=160,
                placeholder="e.g. My laptop is not working"
            )

            body = st.text_area(
                "Describe your issue *",
                max_chars=4000,
                height=170,
                placeholder=(
                    "Please explain what happened, "
                    "when it started, and what help you need."
                )
            )

            submitted = st.form_submit_button(
                "📨 Submit Support Request",
                type="primary",
                use_container_width=True
            )

        # ----------------------------------------------------
        # FORM VALIDATION
        # ----------------------------------------------------

        if submitted:

            if (
                not name.strip()
                or not subject.strip()
                or not body.strip()
            ):

                st.warning(
                    "Please complete all required fields."
                )

            elif email.strip() and not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                email.strip()
            ):

                st.warning(
                    "Please enter a valid email address "
                    "or leave the field blank."
                )

            else:

                try:

                    with st.spinner(
                        "Submitting your support request..."
                    ):

                        result = submit_customer_ticket(
                            name.strip(),
                            email.strip(),
                            subject.strip(),
                            body.strip()
                        )

                    st.session_state.customer_submission = result

                except Exception:

                    st.error(
                        "We couldn't process your request. "
                        "Please try again later."
                    )

        # ----------------------------------------------------
        # SUBMISSION CONFIRMATION
        # ----------------------------------------------------

        result = st.session_state.get(
            "customer_submission"
        )

        if result:

            st.success(
                f"Your request #{result['ticket_id']} "
                "has been submitted successfully!"
            )

            st.info(
                "Your request is waiting for our "
                "support team to review it."
            )

            st.markdown("### Your Initial Support Response")

            st.write(result["response"])

            st.caption(
                "This is an automated preliminary response. "
                "Our support team will review it before "
                "it becomes final."
            )

            st.markdown("### 🔐 Your Private Tracking Reference")

            st.code(result["token"])

            st.warning(
                "Please save this reference. "
                "You will need it to check your request's progress."
            )

            st.download_button(
                "⬇️ Save Tracking Reference",
                data=(
                    f"SupportAI Request #{result['ticket_id']}\n"
                    f"Tracking Reference: {result['token']}\n"
                ),
                file_name=(
                    f"support_request_"
                    f"{result['ticket_id']}_tracking.txt"
                ),
                mime="text/plain"
            )

    # --------------------------------------------------------
    # CUSTOMER INFORMATION CARDS
    # --------------------------------------------------------

    with information_column:

        render_html(
            """
            <div class="info-card">

                <h4>💡 Helpful Tips</h4>

                <p>
                    Describe your problem clearly.
                    Include relevant details so our team
                    can understand your request.
                </p>

            </div>
            """
        )

        render_html(
            """
            <div class="info-card">

                <h4>🔒 Your Privacy</h4>

                <p>
                    Never include passwords,
                    bank details, or other sensitive
                    information in your support request.
                </p>

            </div>
            """
        )

        render_html(
            """
            <div class="info-card">

                <h4>📌 Track Your Request</h4>

                <p>
                    After submitting, you'll receive
                    a private tracking reference.
                    Keep it safe to check your progress.
                </p>

            </div>
            """
        )


# ============================================================
# 16. TRACK CUSTOMER REQUEST
# ============================================================

with track_tab:

    st.markdown("## 🔎 Track Your Request")

    st.write(
        "Enter the private tracking reference "
        "you received after submitting your request."
    )

    with st.form("track_ticket_form"):

        tracking_input = st.text_input(
            "Your private tracking reference",
            type="password",
            placeholder="Enter your tracking reference"
        )

        track_clicked = st.form_submit_button(
            "Check Request Status",
            type="primary",
            use_container_width=True
        )

    if track_clicked:

        tracking_result = lookup_customer_ticket(
            tracking_input
        )

        st.session_state.tracking_result = tracking_result

        if tracking_result is None:

            st.warning(
                "We couldn't find a request "
                "with that tracking reference."
            )

    tracking_result = st.session_state.get(
        "tracking_result"
    )

    if tracking_result:

        st.markdown("### Request Details")

        st.write(
            f"**Request Number:** "
            f"#{tracking_result['id']}"
        )

        st.write(
            f"**Subject:** "
            f"{tracking_result['subject']}"
        )

        status = tracking_result["review_status"]

        # ----------------------------------------------------
        # APPROVED REQUEST
        # ----------------------------------------------------

        if status == "Approved":

            st.success(
                "Your request has been reviewed."
            )

            st.markdown("### Response From Our Support Team")

            st.write(
                tracking_result["reviewed_response"]
                or "No response has been recorded."
            )

        # ----------------------------------------------------
        # DECLINED CUSTOMER REQUEST (FINAL DECISION)
        # ----------------------------------------------------

        elif status == "Declined":

            st.warning(
                "Our support team has reviewed your request "
                "and cannot approve it."
            )

            st.markdown("### Response From Our Support Team")

            st.write(
                tracking_result["reviewed_response"]
                or "Please contact support for more information."
            )

        # ----------------------------------------------------
        # REJECTED AI OUTPUT (NOT A FINAL CUSTOMER DECISION)
        # ----------------------------------------------------

        elif status == "Rejected":

            st.warning(
                "Your request needs further attention."
            )

            st.write(
                "Our team is reviewing the next steps. "
                "Please check again later."
            )

        # ----------------------------------------------------
        # PENDING REQUEST
        # ----------------------------------------------------

        else:

            st.info(
                "Your request is currently being reviewed."
            )

            st.markdown("### Preliminary Response")

            st.write(
                tracking_result["original_response"]
                or "Your request has been received."
            )

            st.caption(
                "This response is not final and "
                "may be updated after review."
            )

        st.caption(
            f"Submitted: {tracking_result['created_at']}"
        )

        if st.button("🔄 Refresh Status"):

            st.session_state.tracking_result = (
                lookup_customer_ticket(tracking_input)
            )

            st.rerun()


# ============================================================
# 17. HELP CENTRE
# ============================================================

with help_tab:

    st.markdown("## 📚 Help Centre")

    st.write(
        "Find answers to common questions about "
        "our support service."
    )

    with st.expander(
        "How do I submit a support request?"
    ):

        st.write(
            "Open the Submit a Request tab, "
            "complete the form, and select "
            "Submit Support Request."
        )

    with st.expander(
        "How can I track my request?"
    ):

        st.write(
            "Use the private tracking reference "
            "provided after submission. "
            "Enter it in the Track My Request tab."
        )

    with st.expander(
        "Will I receive an immediate response?"
    ):

        st.write(
            "You may receive an initial automated response. "
            "Our support team reviews it before "
            "a final response becomes available."
        )

    with st.expander(
        "Can I check my request later?"
    ):

        st.write(
            "Yes. Save your private tracking reference "
            "and use it whenever you want to "
            "check your request's progress."
        )

    with st.expander(
        "Will I receive email notifications?"
    ):

        st.write(
            "Email notifications are not currently "
            "available in this demonstration."
        )

    with st.expander(
        "What happens if my request needs further review?"
    ):

        st.write(
            "Our support team may need more time "
            "to review your request. "
            "You can continue checking its status "
            "using your tracking reference."
        )


# ============================================================
# 18. FOOTER
# ============================================================

st.markdown("---")

st.caption(
    "SupportAI Customer Support Centre | "
    "Demo application — no email notifications."
)
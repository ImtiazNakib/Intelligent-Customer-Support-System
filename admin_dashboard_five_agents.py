# ==========================================================
# SUPPORTAI | ADMIN MANAGEMENT DASHBOARD
# Dark Navy Dashboard + KPI Trend Graphs + Live Agent 5
# Run this exact file to avoid using an older dashboard version
# ==========================================================

import json
import html
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, date

import streamlit as st

from ticket_memory import TicketMemory
from feedback_agent import FeedbackAgent


# ==========================================================
# 1. PROJECT PATHS AND PAGE CONFIGURATION
# ==========================================================

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "tickets.db"
CSS_PATH = ROOT / "styles" / "admin.css"
KB_PATH = ROOT / "knowledge_base"

st.set_page_config(
    page_title="SupportAI | Admin Portal",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

if CSS_PATH.exists():
    st.markdown(
        f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )
else:
    st.warning("styles/admin.css was not found.")


# ==========================================================
# 2. GENERAL HELPER FUNCTIONS
# ==========================================================

def safe(value):
    return html.escape(
        str(value if value is not None else ""),
        quote=True,
    )


def as_dict(row):
    if row is None:
        return {}

    if isinstance(row, dict):
        return row

    try:
        return dict(row)
    except (TypeError, ValueError):
        return {}


def parse_json(value, default=None):
    if default is None:
        default = {}

    if isinstance(value, (dict, list)):
        return value

    if not value:
        return default

    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return default


def parse_date(value):
    if not value:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        ).date()
    except (ValueError, TypeError):
        return None


def pill(value):
    value = str(value or "Unknown")
    lowered = value.lower()

    if "pending" in lowered:
        style = "sa-pending"
    elif "approv" in lowered:
        style = "sa-approved"
    elif "reject" in lowered or "declin" in lowered:
        style = "sa-rejected"
    elif lowered == "high":
        style = "sa-priority-high"
    elif lowered == "medium":
        style = "sa-priority-medium"
    elif lowered == "low":
        style = "sa-priority-low"
    else:
        style = ""

    return (
        f'<span class="sa-badge {style}">'
        f'{safe(value)}'
        f'</span>'
    )


# ==========================================================
# 3. CUSTOMER PORTAL DATA
# ==========================================================

@st.cache_data(ttl=10, show_spinner=False)
def portal_data():

    if not DB_PATH.exists():
        return {}

    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.row_factory = sqlite3.Row

        exists = conn.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'customer_portal_tickets'
            """
        ).fetchone()

        if not exists:
            return {}

        rows = conn.execute(
            """
            SELECT
                ticket_id,
                customer_name,
                customer_email,
                processing_json,
                created_at
            FROM customer_portal_tickets
            ORDER BY ticket_id DESC
            """
        ).fetchall()

    return {
        int(row["ticket_id"]): dict(row)
        for row in rows
    }


# ==========================================================
# 4. LOAD TICKETS FROM EXISTING BACKEND
# ==========================================================

def load_data():

    memory = TicketMemory()

    reviews = [
        as_dict(row)
        for row in memory.get_all_reviews()
    ]

    portal = portal_data()

    tickets = []

    for row in reviews:

        ticket_id = int(row["ticket_id"])

        ticket = as_dict(
            memory.get_ticket(ticket_id)
        )

        review = as_dict(
            memory.get_review(ticket_id)
        )

        if not ticket:
            continue

        original = parse_json(
            review.get("original_predictions")
        )

        understanding = original.get("understanding") or {}
        decision = original.get("decision") or {}

        tickets.append({
            "id": ticket_id,
            "subject": ticket.get("subject") or "Untitled",
            "body": ticket.get("body") or "",
            "type": (
                ticket.get("ticket_type")
                or understanding.get("ticket_type")
                or "Unknown"
            ),
            "priority": (
                ticket.get("priority")
                or understanding.get("priority")
                or "Unknown"
            ),
            "department": (
                ticket.get("department")
                or understanding.get("department")
                or "Unknown"
            ),
            "action": (
                ticket.get("action")
                or decision.get("action")
                or ""
            ),
            "status": (
                review.get("review_status")
                or row.get("review_status")
                or "Unknown"
            ),
            "ticket": ticket,
            "review": review,
            "portal": portal.get(ticket_id, {}),
        })

    tickets.sort(
        key=lambda item: item["id"],
        reverse=True,
    )

    return memory, tickets


# ==========================================================
# 5. REAL HISTORICAL KPI TRENDS
# ==========================================================

def get_ticket_trends(tickets, days=14):
    """
    Build daily historical counts.

    Uses:
    - ticket creation dates
    - human review completion dates

    Missing timestamps are not fabricated.
    """

    today = datetime.now().date()

    dates = [
        today - timedelta(days=i)
        for i in range(days - 1, -1, -1)
    ]

    trends = {
        "total": [],
        "pending": [],
        "approved": [],
        "rejected": [],
    }

    # Optional creation dates directly from tickets table.
    created_dates = {}

    if DB_PATH.exists():

        with sqlite3.connect(DB_PATH, timeout=10) as conn:
            conn.row_factory = sqlite3.Row

            columns = {
                row["name"]
                for row in conn.execute(
                    "PRAGMA table_info(tickets)"
                ).fetchall()
            }

            if "created_at" in columns:

                rows = conn.execute(
                    """
                    SELECT id, created_at
                    FROM tickets
                    """
                ).fetchall()

                created_dates = {
                    int(row["id"]): parse_date(
                        row["created_at"]
                    )
                    for row in rows
                }

    known_creation_dates = 0

    for ticket in tickets:

        created = (
            created_dates.get(ticket["id"])
            or parse_date(
                ticket["portal"].get("created_at")
            )
            or parse_date(
                ticket["ticket"].get("created_at")
            )
        )

        ticket["_trend_created"] = created

        ticket["_trend_reviewed"] = parse_date(
            ticket["review"].get("reviewed_at")
        )

        if created is not None:
            known_creation_dates += 1

    if not tickets:
        return trends, True

    if known_creation_dates == 0:
        return trends, False

    for day in dates:

        total = 0
        pending = 0
        approved = 0
        rejected = 0

        for ticket in tickets:

            created = ticket["_trend_created"]
            reviewed = ticket["_trend_reviewed"]
            status = ticket["status"]

            if created is None or created > day:
                continue

            total += 1

            if (
                status == "Approved"
                and reviewed is not None
                and reviewed <= day
            ):
                approved += 1

            elif (
                status == "Rejected"
                and reviewed is not None
                and reviewed <= day
            ):
                rejected += 1

            else:
                pending += 1

        trends["total"].append(total)
        trends["pending"].append(pending)
        trends["approved"].append(approved)
        trends["rejected"].append(rejected)

    complete = known_creation_dates == len(tickets)

    return trends, complete


# ==========================================================
# 6. MINI SVG LINE GRAPHS
# ==========================================================

def sparkline_svg(values, color):

    if not values:
        return (
            '<span style="color:#9db0c9;'
            'font-size:11px">No history</span>'
        )

    width = 145
    height = 55
    padding = 6

    minimum = min(values)
    maximum = max(values)

    spread = max(maximum - minimum, 1)

    points = []

    for index, value in enumerate(values):

        x = padding + (
            index * (width - 2 * padding)
            / max(len(values) - 1, 1)
        )

        y = (
            height
            - padding
            - (
                (value - minimum) / spread
            ) * (height - 2 * padding)
        )

        points.append((x, y))

    line_points = " ".join(
        f"{x:.1f},{y:.1f}"
        for x, y in points
    )

    area_points = (
        f"{padding},{height} "
        + line_points
        + f" {width-padding},{height}"
    )

    return (
        f'<svg width="145" height="55" '
        f'viewBox="0 0 145 55" '
        f'xmlns="http://www.w3.org/2000/svg">'
        f'<polygon points="{area_points}" '
        f'fill="{color}" opacity="0.10"/>'
        f'<polyline points="{line_points}" '
        f'fill="none" stroke="{color}" '
        f'stroke-width="2.8" '
        f'stroke-linecap="round" '
        f'stroke-linejoin="round"/>'
        f'</svg>'
    )


# ==========================================================
# 7. KPI CARDS WITH GRAPHS
# ==========================================================

def kpi_card(title, value, icon, color, trend):

    graph = sparkline_svg(trend, color)

    st.markdown(
        f"""
        <div style="
            background:#142238;
            border:1px solid #263b55;
            border-radius:16px;
            padding:20px;
            min-height:160px;
            box-shadow:0 8px 24px #00000020;
        ">
            <div style="
                display:flex;
                align-items:center;
                gap:13px;
            ">
                <div style="
                    width:53px;
                    height:53px;
                    flex-shrink:0;
                    display:flex;
                    align-items:center;
                    justify-content:center;
                    background:{color};
                    color:#ffffff;
                    border-radius:12px;
                    font-size:26px;
                    font-weight:bold;
                ">
                    {icon}
                </div>
                <div>
                    <div style="
                        color:#9db0c9;
                        font-size:13px;
                    ">
                        {safe(title)}
                    </div>
                    <div style="
                        color:#ffffff;
                        font-size:32px;
                        font-weight:750;
                        line-height:1.3;
                    ">
                        {value}
                    </div>
                </div>
            </div>
            <div style="
                display:flex;
                justify-content:flex-end;
                align-items:center;
                margin-top:8px;
            ">
                {graph}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================================
# 8. TICKET DETAILS
# ==========================================================

def show_ticket_details(item):

    portal = item["portal"]

    st.markdown(
        f"### #{item['id']} · {item['subject']}"
    )

    st.markdown(
        pill(item["status"]),
        unsafe_allow_html=True,
    )

    st.write("")

    st.markdown("**Customer message**")

    st.write(
        item["body"] or "No message available."
    )

    if portal:

        st.caption(
            "Customer: "
            + str(
                portal.get("customer_name")
                or "Not provided"
            )
        )

        if portal.get("customer_email"):
            st.caption(
                f"Email: {portal['customer_email']}"
            )

        if portal.get("created_at"):
            st.caption(
                f"Submitted: {portal['created_at']}"
            )

    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.caption("Ticket type")
        st.write(item["type"])

    with col2:
        st.caption("Priority")
        st.markdown(
            pill(item["priority"]),
            unsafe_allow_html=True,
        )

    with col3:
        st.caption("Department")
        st.write(item["department"])

    st.caption("Recommended action")

    st.write(
        item["action"] or "Not recorded"
    )


# ==========================================================
# 9. AI PROCESSING DATA
# ==========================================================

def processing_data(item):

    return parse_json(
        item["portal"].get("processing_json"),
        {},
    )


def live_feedback(item):
    """Query approved case memory now, rather than replay saved processing JSON.

    Read-only: never changes a ticket, its review, or trained models.
    """
    return FeedbackAgent(
        db_path=DB_PATH,
        similarity_threshold=0.15,
        max_examples=3,
    ).suggest(
        subject=item["subject"],
        body=item["body"],
        exclude_ticket_id=item["id"],
    )


def show_analysis(item):
    """Show the five agents using recorded ticket processing outputs.

    This view is read-only. Missing results are explicitly identified rather
    than recomputed or presented as if an agent ran successfully.
    """
    review = item["review"]
    original = parse_json(review.get("original_predictions"), {})
    processing = processing_data(item)

    understanding = (
        processing.get("understanding")
        or original.get("understanding")
        or {}
    )
    decision = (
        processing.get("decision")
        or original.get("decision")
        or {}
    )

    st.markdown("### Five-Agent Processing Overview")
    st.caption(
        "Recorded outputs for this ticket. Missing data means the result "
        "was not saved; it does not necessarily mean the agent did not run."
    )

    st.markdown("**Agent 1 · Ticket Understanding**")
    st.caption("Classifies the ticket type, priority, and support department.")
    if understanding:
        st.json(understanding)
    else:
        st.info("No saved ticket-understanding output is available.")

    st.markdown("**Agent 2 · Decision Making**")
    st.caption("Recommends routing, action, and handling status.")
    if decision:
        st.json(decision)
    else:
        st.info("No saved decision output is available.")

    st.markdown("**Agent 3 · Knowledge Retrieval**")
    st.caption("Retrieves relevant company policies for the ticket.")
    policies = processing.get("policies")
    if policies:
        st.json(policies)
        st.caption("The Company Policies tab keeps the original readable policy view.")
    else:
        st.info("No saved knowledge-retrieval output is available for this ticket.")

    st.markdown("**Agent 4 · Response Generation**")
    st.caption("Prepares a customer-facing reply using the ticket and available policies.")
    response_metadata = processing.get("response_metadata")
    if response_metadata:
        st.markdown("**Generation metadata**")
        st.json(response_metadata)
    else:
        st.info("No saved response-generation metadata is available.")

    response = review.get("original_response")
    if response:
        with st.expander("View original AI-generated response", expanded=False):
            st.text(response)
    else:
        st.caption("No original AI response was saved in the review record.")
    st.caption("The Response Draft tab remains available for the existing reply view.")

    st.markdown("**Agent 5 · Feedback-Based Adaptability**")
    st.caption("Live advisory search of human-approved cases (not the saved snapshot).")
    try:
        feedback = live_feedback(item)
    except Exception as exc:
        st.error(f"Live feedback lookup failed: {exc}")
    else:
        st.json(feedback)
        if not feedback.get("similar_cases"):
            st.info("No sufficiently similar approved cases found for this ticket.")
    st.caption(
        "Case-memory suggestions are advisory; they do not automatically "
        "change ticket predictions or retrain the SVM models."
    )


# ==========================================================
# 10. SIMILAR CASES
# ==========================================================

def show_similar_cases(item):

    # Always run the current Feedback Agent. A saved empty result may be stale.
    try:
        with st.spinner("Finding previously approved cases..."):
            feedback = live_feedback(item)
    except Exception as exc:
        st.error(f"Could not load similar cases: {exc}")
        return

    if not isinstance(feedback, dict):
        st.info("No feedback results available.")
        return

    st.caption(
        "Suggestions are advisory and do not "
        "automatically change classifications."
    )

    if feedback.get("suggestion"):

        st.markdown(
            "**Suggested classification**"
        )
        st.json(feedback["suggestion"])

    cases = feedback.get("similar_cases") or []

    if not cases:
        st.info(
            "No sufficiently similar approved "
            "tickets were found."
        )
        return

    for case in cases:

        if not isinstance(case, dict):
            continue

        similarity = case.get("similarity")

        try:
            similarity_label = (
                f" · {float(similarity):.1%} similarity"
            )
        except (TypeError, ValueError):
            similarity_label = ""

        with st.expander(
            f"#{case.get('ticket_id', '?')} · "
            f"{case.get('subject', 'Untitled')}"
            f"{similarity_label}"
        ):

            st.write(
                "Type:",
                case.get("ticket_type", "Unknown"),
            )

            st.write(
                "Priority:",
                case.get("priority", "Unknown"),
            )

            st.write(
                "Department:",
                case.get("department", "Unknown"),
            )

            st.write(
                "Review note:",
                case.get("review_note") or "None",
            )

    st.caption(
        "Similarity scores are not "
        "model confidence scores."
    )


# ==========================================================
# 11. COMPANY POLICIES
# ==========================================================

def show_policies(item):

    policies = (
        processing_data(item).get("policies") or []
    )

    if not policies:
        st.info(
            "No saved policy retrieval results "
            "for this ticket."
        )
        return

    if isinstance(policies, dict):

        policies = (
            policies.get("policies")
            or policies.get("results")
            or [policies]
        )

    if not isinstance(policies, list):
        policies = [policies]

    for index, policy in enumerate(
        policies,
        start=1,
    ):

        if isinstance(policy, dict):

            source = (
                policy.get("source")
                or policy.get("filename")
                or "Company policy"
            )

            content = (
                policy.get("content")
                or policy.get("text")
                or policy.get("policy")
                or ""
            )

        else:
            source = "Company policy"
            content = str(policy)

        with st.expander(
            f"Policy {index} · {source}"
        ):

            st.write(content)

            if (
                isinstance(policy, dict)
                and "similarity" in policy
            ):
                st.caption(
                    "Retrieval similarity: "
                    + str(policy["similarity"])
                )


# ==========================================================
# 12. CUSTOMER RESPONSE DRAFT
# ==========================================================

def show_response(item):

    review = item["review"]

    response = (
        review.get("reviewed_response")
        if item["status"] in ("Approved", "Declined")
        else None
    )

    response = (
        response
        or review.get("original_response")
        or ""
    )

    st.text_area(
        "Customer response",
        value=response,
        height=240,
        disabled=True,
        key=f"read_response_{item['id']}",
    )

    st.caption(
        "This dashboard does not automatically "
        "send customer emails."
    )


# ==========================================================
# 13. HUMAN REVIEW FORM
# ==========================================================

def option_list(options, current):

    current = str(current or "Unknown")

    if current not in options:
        return [current] + options

    return options


def show_review_form(item, memory):

    review = item["review"]

    if item["status"] != "Pending Human Review":

        if item["status"] == "Rejected":
            st.warning(
                "AI output rejected. No final customer decision "
                "has been published."
            )
        else:
            st.success(
                "This ticket has already been "
                f"{item['status'].lower()}."
            )

        st.write(
            "Reviewer:",
            review.get("reviewer") or "Not recorded",
        )

        st.write(
            "Reviewed at:",
            review.get("reviewed_at") or "Not recorded",
        )

        st.write(
            "Review notes:",
            review.get("review_note") or "None",
        )

        return

    st.caption(
        "Review and edit the AI output "
        "before making a final decision."
    )

    with st.form(
        f"review_form_{item['id']}"
    ):

        reviewer = st.text_input(
            "Reviewer name *"
        )

        col1, col2 = st.columns(2)

        with col1:

            types = option_list(
                [
                    "Change",
                    "Incident",
                    "Problem",
                    "Request",
                ],
                item["type"],
            )

            ticket_type = st.selectbox(
                "Ticket type",
                types,
                index=types.index(
                    str(item["type"] or "Unknown")
                ),
            )

            current_priority = str(
                item["priority"] or "medium"
            ).lower()

            priorities = option_list(
                ["low", "medium", "high"],
                current_priority,
            )

            priority = st.selectbox(
                "Priority",
                priorities,
                index=priorities.index(
                    current_priority
                ),
            )

        with col2:

            departments = option_list(
                [
                    "Billing and Payments",
                    "Customer Service",
                    "General Inquiry",
                    "Human Resources",
                    "IT Support",
                    "Product Support",
                    "Returns and Exchanges",
                    "Sales and Pre-Sales",
                    "Service Outages and Maintenance",
                    "Technical Support",
                ],
                item["department"],
            )

            department = st.selectbox(
                "Department",
                departments,
                index=departments.index(
                    str(
                        item["department"]
                        or "Unknown"
                    )
                ),
            )

            action = st.text_input(
                "Recommended action",
                value=str(item["action"] or ""),
            )

        response = st.text_area(
            "Editable customer response",
            value=str(
                review.get("original_response") or ""
            ),
            height=220,
        )

        note = st.text_area(
            "Reviewer notes / correction reason"
        )

        st.caption(
            "Approve publishes the reviewed reply. Reject AI Output "
            "flags the AI draft for correction without issuing a final "
            "customer decision. Decline Customer Request publishes "
            "your written decline explanation."
        )

        left, middle, right = st.columns(3)

        with left:
            approve = st.form_submit_button(
                "✓ Approve Response",
                type="primary",
                use_container_width=True,
            )

        with middle:
            reject = st.form_submit_button(
                "✕ Reject AI Output",
                use_container_width=True,
            )

        with right:
            decline = st.form_submit_button(
                "⊘ Decline Customer Request",
                use_container_width=True,
            )

        if approve or reject or decline:

            if not reviewer.strip():

                st.error(
                    "Reviewer name is required."
                )

            elif (approve or decline) and not response.strip():

                st.error(
                    "A final decision requires a written "
                    "customer response."
                )

            elif decline and not note.strip():

                st.error(
                    "Please record the reason for declining "
                    "the customer request in reviewer notes."
                )

            else:

                corrections = {
                    "ticket_type": ticket_type,
                    "priority": priority,
                    "department": department,
                    "action": action,
                    "response": response,
                }

                outcome = (
                    "Approved" if approve
                    else "Declined" if decline
                    else "Rejected"
                )

                try:

                    memory.submit_review(
                        item["id"],
                        outcome,
                        reviewer.strip(),
                        corrections,
                        note,
                    )

                except Exception as exc:

                    st.error(
                        f"Review could not be saved: {exc}"
                    )

                else:

                    portal_data.clear()

                    st.success(
                        f"Ticket #{item['id']} "
                        f"marked {outcome}. "
                        "No email was sent."
                    )

                    st.rerun()


# ==========================================================
# 14. TICKET DETAIL TABS
# ==========================================================

def ticket_tabs(item, memory):

    tabs = st.tabs([
        "AI Analysis",
        "Similar Cases",
        "Company Policies",
        "Response Draft",
        "Final Decision",
    ])

    with tabs[0]:
        show_analysis(item)

    with tabs[1]:
        show_similar_cases(item)

    with tabs[2]:
        show_policies(item)

    with tabs[3]:
        show_response(item)

    with tabs[4]:
        show_review_form(item, memory)


# ==========================================================
# 15. TICKET WORKSPACE
# ==========================================================

def ticket_workspace(
    memory,
    tickets,
    pending_only=False,
):

    if not tickets:

        st.info(
            "No tickets are available yet. "
            "Submit one through the customer portal."
        )
        return

    left, right = st.columns(
        [1, 1.65],
        gap="large",
    )

    # ------------------------------------------------------
    # LEFT: TICKET QUEUE
    # ------------------------------------------------------

    with left:

        st.markdown("### Ticket Queue")

        search = st.text_input(
            "Search tickets",
            placeholder=(
                "Search ID, subject, customer..."
            ),
            key=f"search_{pending_only}",
        )

        statuses = (
            ["Pending Human Review"]
            if pending_only
            else [
                "All",
                "Pending Human Review",
                "Approved",
                "Rejected",
                "Declined",
            ]
        )

        status_filter = st.selectbox(
            "Status",
            statuses,
            key=f"status_{pending_only}",
        )

        filtered = []

        for item in tickets:

            search_text = (
                f"{item['id']} "
                f"{item['subject']} "
                f"{item['body']} "
                f"{item['portal'].get('customer_name', '')}"
            ).lower()

            if search.lower().strip() not in search_text:
                continue

            if (
                status_filter != "All"
                and item["status"] != status_filter
            ):
                continue

            filtered.append(item)

        st.caption(
            f"{len(filtered)} ticket(s) found"
        )

        if not filtered:
            st.info(
                "No tickets match the selected filters."
            )
            return

        ids = [
            item["id"]
            for item in filtered
        ]

        selected = st.session_state.get(
            "selected_ticket_id"
        )

        if selected not in ids:
            selected = ids[0]

        labels = {
            item["id"]: (
                f"#{item['id']} · "
                f"{item['subject']} · "
                f"{item['status']}"
            )
            for item in filtered
        }

        selected = st.radio(
            "Choose a ticket",
            ids,
            index=ids.index(selected),
            format_func=lambda x: labels[x],
            key=f"queue_{pending_only}",
            label_visibility="collapsed",
        )

        st.session_state.selected_ticket_id = selected

        for item in filtered[:8]:

            selected_class = (
                " sa-ticket-selected"
                if item["id"] == selected
                else ""
            )

            st.markdown(
                f'<div class="sa-ticket-item{selected_class}">'
                f'<div class="sa-ticket-title">'
                f'#{item["id"]} · {safe(item["subject"])}'
                f'</div>'
                f'<div class="sa-ticket-meta">'
                f'{safe(item["department"])} · '
                f'{safe(item["priority"])}'
                f'</div>'
                f'<div style="margin-top:9px">'
                f'{pill(item["status"])}'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ------------------------------------------------------
    # RIGHT: TICKET DETAILS
    # ------------------------------------------------------

    with right:

        item = next(
            ticket
            for ticket in filtered
            if ticket["id"] == selected
        )

        with st.container(border=True):
            show_ticket_details(item)

        ticket_tabs(item, memory)


# ==========================================================
# 16. DASHBOARD OVERVIEW WITH KPI GRAPHS
# ==========================================================

def overview(memory, tickets):

    st.markdown("## Dashboard Overview")

    st.caption(
        "Overview of customer support tickets "
        "and system performance"
    )

    total = len(tickets)

    pending = sum(
        ticket["status"] == "Pending Human Review"
        for ticket in tickets
    )

    approved = sum(
        ticket["status"] == "Approved"
        for ticket in tickets
    )

    rejected = sum(
        ticket["status"] == "Rejected"
        for ticket in tickets
    )

    # ------------------------------------------------------
    # FOUR KPI CARDS WITH MINI GRAPHS
    # ------------------------------------------------------

    trends, complete = get_ticket_trends(
        tickets,
        days=14,
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        kpi_card(
            "Total Tickets",
            total,
            "▤",
            "#3688ff",
            trends["total"],
        )

    with col2:
        kpi_card(
            "Pending Review",
            pending,
            "◷",
            "#ffbd59",
            trends["pending"],
        )

    with col3:
        kpi_card(
            "Approved",
            approved,
            "✓",
            "#2dd4a0",
            trends["approved"],
        )

    with col4:
        kpi_card(
            "Rejected",
            rejected,
            "✕",
            "#ff738a",
            trends["rejected"],
        )

    st.caption(
        "Mini graphs: daily ticket counts "
        "over the last 14 days."
    )

    if not complete:
        st.caption(
            "Some historical timestamps are missing. "
            "Trend graphs may be incomplete; "
            "KPI totals still show current review records."
        )

    st.write("")

    # ------------------------------------------------------
    # RECENT TICKETS
    # ------------------------------------------------------

    st.markdown("### Recent Tickets")

    if not tickets:
        st.info("No tickets yet.")
        return

    rows = []

    for ticket in tickets[:15]:

        rows.append({
            "ID": f"#{ticket['id']}",
            "Subject": ticket["subject"],
            "Customer": (
                ticket["portal"].get("customer_name")
                or "—"
            ),
            "Type": ticket["type"],
            "Priority": ticket["priority"],
            "Department": ticket["department"],
            "Status": ticket["status"],
        })

    st.dataframe(
        rows,
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Ticket Workspace")

    ticket_workspace(
        memory,
        tickets,
    )


# ==========================================================
# 17. REVIEW HISTORY
# ==========================================================

def history(tickets):

    st.markdown("## Review History")

    st.caption(
        "Completed human decisions "
        "recorded in SQLite"
    )

    completed = [
        ticket
        for ticket in tickets
        if ticket["status"] in (
            "Approved",
            "Rejected",
            "Declined",
        )
    ]

    if not completed:
        st.info("No completed reviews yet.")
        return

    rows = []

    for ticket in completed:

        review = ticket["review"]

        rows.append({
            "Ticket ID": ticket["id"],
            "Subject": ticket["subject"],
            "Decision": ticket["status"],
            "Reviewer": review.get("reviewer"),
            "Reviewed at": review.get("reviewed_at"),
            "Final type": review.get(
                "reviewed_ticket_type"
            ),
            "Final priority": review.get(
                "reviewed_priority"
            ),
            "Final department": review.get(
                "reviewed_department"
            ),
        })

    st.dataframe(
        rows,
        use_container_width=True,
        hide_index=True,
    )

    ids = [
        ticket["id"]
        for ticket in completed
    ]

    selected = st.selectbox(
        "Inspect a completed review",
        ids,
        format_func=lambda i: f"Ticket #{i}",
    )

    item = next(
        ticket
        for ticket in completed
        if ticket["id"] == selected
    )

    st.write(
        "**Reviewer notes:**",
        item["review"].get("review_note") or "None",
    )

    st.write(
        "**Final action:**",
        item["review"].get("reviewed_action")
        or "Not recorded",
    )

    show_response(item)


# ==========================================================
# 18. AI SYSTEM
# ==========================================================

def ai_system(tickets):

    st.markdown("## AI System")

    st.caption(
        "Saved processing outputs from "
        "the five-agent ticket pipeline"
    )

    st.info(
        "Agent 1: Understanding · "
        "Agent 2: Decision · "
        "Agent 3: Knowledge · "
        "Agent 4: Response · "
        "Agent 5: Feedback"
    )

    with_data = [
        ticket
        for ticket in tickets
        if processing_data(ticket)
    ]

    if not with_data:

        st.info(
            "No customer-portal processing "
            "records are available yet."
        )
        return

    ids = [
        ticket["id"]
        for ticket in with_data
    ]

    labels = {
        ticket["id"]: (
            f"#{ticket['id']} · {ticket['subject']}"
        )
        for ticket in with_data
    }

    selected = st.selectbox(
        "Select a ticket",
        ids,
        format_func=lambda i: labels[i],
    )

    item = next(
        ticket
        for ticket in with_data
        if ticket["id"] == selected
    )

    processing = processing_data(item)

    agents = [
        (
            "Agent 1 · Ticket Understanding",
            "understanding",
        ),
        (
            "Agent 2 · Decision Making",
            "decision",
        ),
        (
            "Agent 3 · Knowledge Retrieval",
            "policies",
        ),
        (
            "Agent 4 · Response Generation",
            "response_metadata",
        ),
        (
            "Agent 5 · Feedback-Based Adaptability",
            "feedback",
        ),
    ]

    for title, key in agents:

        with st.expander(
            title,
            expanded=(key == "understanding"),
        ):

            if key == "feedback":
                st.caption("Live result from current approved case memory; saved snapshot is not used.")
                try:
                    current_feedback = live_feedback(item)
                except Exception as exc:
                    st.error(f"Live feedback lookup failed: {exc}")
                else:
                    st.json(current_feedback)
            else:
                st.json(processing.get(key, {}))


# ==========================================================
# 19. KNOWLEDGE BASE
# ==========================================================

def knowledge_base():

    st.markdown("## Knowledge Base")

    st.caption(
        "Read-only view of company policy "
        "files used for retrieval"
    )

    if not KB_PATH.exists():

        st.info(
            "The knowledge_base folder "
            "was not found."
        )
        return

    files = sorted(
        KB_PATH.rglob("*.txt")
    )

    if not files:

        st.info(
            "No .txt policy files found."
        )
        return

    st.metric(
        "Policy files",
        len(files),
    )

    for path in files:

        relative_path = str(
            path.relative_to(KB_PATH)
        )

        with st.expander(relative_path):

            try:
                st.text(
                    path.read_text(
                        encoding="utf-8"
                    )
                )

            except Exception as exc:
                st.error(
                    f"Could not read this file: {exc}"
                )



# ==========================================================
# ADAPTIVE LEARNING | READ-ONLY EXPERIMENT RESULTS
# ==========================================================

def adaptive_learning_page():
    st.markdown("## Adaptive Learning")
    st.caption("Feedback-driven SVM retraining · baseline versus candidate")
    st.info("Research comparison only. Active models remain unchanged; no model is deployed from this page.")

    results_dir = ROOT / "adaptive_learning" / "fair_comparison"
    if not results_dir.is_dir():
        st.warning(f"Comparison folder not found: {results_dir}")
        st.code("python -m adaptive_learning.retrain_models_corrected --feedback-verified")
        return

    # Read experiment artifacts without assuming one particular JSON filename.
    paths = sorted(results_dir.rglob("*.json"))
    if not paths:
        st.warning("No JSON comparison files found in fair_comparison.")
        return

    def metric_dict(value):
        return isinstance(value, dict) and (
            "accuracy" in value or "macro_f1" in value
        )

    def extract_records(value, source):
        found = []
        if isinstance(value, dict):
            if metric_dict(value.get("baseline")):
                found.append((value.get("model") or value.get("task") or
                              value.get("target") or source.stem,
                              value, source))
            else:
                for key, child in value.items():
                    if isinstance(child, dict) and metric_dict(child.get("baseline")):
                        found.append((key, child, source))
                    elif isinstance(child, (dict, list)):
                        found.extend(extract_records(child, source))
        elif isinstance(value, list):
            for child in value:
                found.extend(extract_records(child, source))
        return found

    records = []
    errors = []
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            records.extend(extract_records(data, path))
        except (OSError, ValueError) as exc:
            errors.append(f"{path.name}: {exc}")

    for error in errors:
        st.warning(f"Unreadable experiment file: {error}")

    # If multiple files contain the same task, prefer one with a candidate.
    by_task = {}
    for name, data, source in records:
        name = str(name).lower().replace("ticket_", "")
        if "type" in name:
            name = "Type"
        elif "prior" in name:
            name = "Priority"
        elif "queue" in name or "depart" in name:
            name = "Department"
        else:
            name = name.title()
        old = by_task.get(name)
        if old is None or (not metric_dict(old[0].get("candidate")) and
                           metric_dict(data.get("candidate"))):
            by_task[name] = (data, source)

    if not by_task:
        st.warning("JSON files were found, but their format did not contain baseline metrics.")
        st.caption("Expected fields: baseline: {accuracy, macro_f1}, and optional candidate with the same metrics.")
        with st.expander("Available JSON files"):
            st.write([str(p.relative_to(results_dir)) for p in paths])
        return

    import pandas as pd
    rows = []
    for name in ("Type", "Priority", "Department"):
        if name not in by_task:
            continue
        data, source = by_task[name]
        base = data["baseline"]
        candidate = data.get("candidate") or {}
        row = {"Model": name,
               "Baseline accuracy (%)": round(100 * float(base.get("accuracy", 0)), 3),
               "Candidate accuracy (%)": round(100 * float(candidate["accuracy"]), 3) if "accuracy" in candidate else None,
               "Baseline macro-F1 (%)": round(100 * float(base.get("macro_f1", 0)), 3),
               "Candidate macro-F1 (%)": round(100 * float(candidate["macro_f1"]), 3) if "macro_f1" in candidate else None,
               "Feedback rows": data.get("feedback_rows_used", 0)}
        if "high_recall" in base:
            row["Baseline high-priority recall (%)"] = round(100 * float(base["high_recall"]), 3)
        if "high_recall" in candidate:
            row["Candidate high-priority recall (%)"] = round(100 * float(candidate["high_recall"]), 3)
        rows.append(row)

    if not rows:
        st.warning("No recognized model names in the saved comparison files.")
        return

    frame = pd.DataFrame(rows)

    # Grouped (not stacked) bars: each model version has its own bar.
    # Use the saved experiment values without changing the underlying metrics.
    import altair as alt

    def comparison_chart(baseline_col, candidate_col, axis_title):
        long_data = frame[["Model", baseline_col, candidate_col]].melt(
            id_vars="Model",
            value_vars=[baseline_col, candidate_col],
            var_name="Version",
            value_name="Score (%)",
        )
        long_data["Version"] = long_data["Version"].map({
            baseline_col: "Baseline SVM",
            candidate_col: "Feedback-trained SVM",
        })
        long_data = long_data.dropna(subset=["Score (%)"])
        model_order = ["Type", "Priority", "Department"]
        version_order = ["Baseline SVM", "Feedback-trained SVM"]
        return (
            alt.Chart(long_data)
            .mark_bar(size=40)
            .encode(
                x=alt.X("Model:N", sort=model_order, title=None,
                        axis=alt.Axis(labelAngle=0)),
                xOffset=alt.XOffset("Version:N", sort=version_order),
                y=alt.Y("Score (%):Q", scale=alt.Scale(domain=[0, 100]),
                        axis=alt.Axis(title=axis_title)),
                color=alt.Color("Version:N", sort=version_order,
                                legend=alt.Legend(title=None)),
                tooltip=[
                    alt.Tooltip("Model:N"),
                    alt.Tooltip("Version:N"),
                    alt.Tooltip("Score (%):Q", format=".3f"),
                ],
            )
            .properties(height=340)
        )

    st.markdown("### Accuracy comparison")
    st.altair_chart(
        comparison_chart("Baseline accuracy (%)", "Candidate accuracy (%)", "Accuracy (%)"),
        use_container_width=True,
    )
    st.markdown("### Macro-F1 comparison")
    st.altair_chart(
        comparison_chart("Baseline macro-F1 (%)", "Candidate macro-F1 (%)", "Macro-F1 (%)"),
        use_container_width=True,
    )
    st.markdown("### Detailed evaluation")
    st.dataframe(frame, use_container_width=True, hide_index=True)
    st.caption("Metrics are read directly from the saved experiment JSON files, not recalculated by the dashboard.")
    st.warning("Ten verified feedback examples are too few to establish reliable general improvement. Audit labels, split isolation, and possible near-duplicates before making research claims.")
    with st.expander("Experiment provenance and saved details"):
        for name, (data, source) in by_task.items():
            st.markdown(f"**{name}** · {source.relative_to(ROOT)}")
            st.json(data)


# ==========================================================
# 20. SIDEBAR NAVIGATION
# ==========================================================

with st.sidebar:

    st.markdown("# 🛡️ SupportAI")

    st.caption(
        "ADMIN MANAGEMENT DASHBOARD"
    )

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Ticket Workspace",
            "Human Review",
            "Review History",
            "AI System",
            "Adaptive Learning",
            "Knowledge Base",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    st.caption(
        "SQLite-backed · Human-in-the-loop"
    )

    st.caption(
        "Local demo only · No automatic emails"
    )


# ==========================================================
# 21. TOP HEADER
# ==========================================================

header_left, header_right = st.columns(
    [4, 1]
)

with header_left:

    st.markdown("# SupportAI Admin")

    st.caption(
        "Intelligent Customer Support Management"
    )

with header_right:

    if st.button(
        "↻ Refresh data",
        use_container_width=True,
    ):

        portal_data.clear()
        st.rerun()


# ==========================================================
# 22. LOAD DATABASE
# ==========================================================

try:

    memory, tickets = load_data()

except Exception as exc:

    st.error(
        "Unable to load tickets from "
        f"the existing backend: {exc}"
    )

    st.stop()


# ==========================================================
# 23. PAGE NAVIGATION
# ==========================================================

if page == "Dashboard":

    overview(
        memory,
        tickets,
    )

elif page == "Ticket Workspace":

    st.markdown("## Ticket Workspace")

    st.caption(
        "Search, inspect, and manage "
        "incoming customer tickets"
    )

    ticket_workspace(
        memory,
        tickets,
    )

elif page == "Human Review":

    st.markdown("## Human Review")

    st.caption(
        "Every ticket requires a human decision; "
        "no automatic customer email is sent"
    )

    ticket_workspace(
        memory,
        tickets,
        pending_only=True,
    )

elif page == "Review History":

    history(tickets)

elif page == "AI System":

    ai_system(tickets)

elif page == "Adaptive Learning":

    adaptive_learning_page()

elif page == "Knowledge Base":

    knowledge_base()
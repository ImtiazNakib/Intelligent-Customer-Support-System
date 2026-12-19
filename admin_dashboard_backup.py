import json
import inspect

import streamlit as st

from ticket_understanding_agent import TicketUnderstandingAgent
from decision_agent import DecisionAgent
from knowledge_agent import KnowledgeAgent
from response_agent import ResponseAgent
from ticket_memory import TicketMemory
from feedback_agent import FeedbackAgent


# ==========================================================
# 1. STREAMLIT PAGE SETTINGS
# ==========================================================

st.set_page_config(
    page_title="Intelligent Customer Support System",
    page_icon="🤖",
    layout="wide"
)


# ==========================================================
# 2. HELPER FUNCTIONS
# ==========================================================

def as_dict(value):
    if isinstance(value, dict):
        return value

    if isinstance(value, (list, tuple)):
        return {"result": value}

    return {"result": str(value)}


def get_value(data, *keys, default="Unknown"):
    if isinstance(data, dict):
        for key in keys:
            if key in data and data[key] is not None:
                return data[key]

    return default


def call_with_options(agent, names, options):
    """Call an available method with compatible arguments."""

    for name in names:
        method = getattr(agent, name, None)

        if not callable(method):
            continue

        signature = inspect.signature(method)

        for args in options:
            try:
                signature.bind(*args)
            except TypeError:
                continue

            return method(*args)

    raise TypeError(
        f"No compatible method found for "
        f"{type(agent).__name__}."
    )


def normalize_policies(value):
    if value is None:
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, tuple):
        return list(value)

    if isinstance(value, dict):
        for key in ("policies", "results", "documents"):
            if isinstance(value.get(key), list):
                return value[key]

        return [value]

    return [{"content": str(value)}]


def extract_response(value):
    if isinstance(value, str):
        return value

    if isinstance(value, dict):
        return str(
            get_value(
                value,
                "response",
                "customer_response",
                "reply",
                "draft",
                default=str(value)
            )
        )

    return str(value)


# ==========================================================
# 3. INITIALIZE AGENTS
# ==========================================================

@st.cache_resource
def load_agents():
    return {
        "understanding": TicketUnderstandingAgent(),
        "decision": DecisionAgent(),
        "knowledge": KnowledgeAgent(),
        "response": ResponseAgent(),
        "feedback": FeedbackAgent()
    }


# ==========================================================
# 4. COMPLETE MULTI-AGENT PIPELINE
# ==========================================================

def process_ticket(subject, body):

    agents = load_agents()

    # ------------------------------------------------------
    # AGENT 1: TICKET UNDERSTANDING
    # ------------------------------------------------------

    understanding = agents[
        "understanding"
    ].analyze_ticket(subject, body)

    understanding = as_dict(understanding)

    ticket_type = get_value(
        understanding,
        "ticket_type",
        "type",
        "predicted_type"
    )

    priority = get_value(
        understanding,
        "priority",
        "predicted_priority",
        default="medium"
    )

    department = get_value(
        understanding,
        "department",
        "predicted_department",
        default="Customer Support"
    )

    # ------------------------------------------------------
    # AGENT 2: DECISION MAKING
    # ------------------------------------------------------

    decision_raw = agents["decision"].make_decision(
        understanding,
        subject,
        body
    )

    decision = as_dict(decision_raw)

    # ------------------------------------------------------
    # AGENT 3: KNOWLEDGE RETRIEVAL
    # ------------------------------------------------------

    query = subject + "\n" + body

    policies_raw = agents["knowledge"].search_policy(
        query,
        top_k=3
    )

    policies = normalize_policies(policies_raw)

    # ------------------------------------------------------
    # AGENT 4: RESPONSE GENERATION
    # ------------------------------------------------------

    response_raw = agents["response"].generate_response(
        subject,
        body,
        decision,
        policies
    )

    customer_response = extract_response(response_raw)

    # ResponseAgent returns metadata about Gemini and retrieved policy context.
    # Preserve this information so the dashboard can show what actually ran.
    response_metadata = response_raw if isinstance(response_raw, dict) else {}

    # ------------------------------------------------------
    # SQLITE DATABASE
    # ------------------------------------------------------

    memory = TicketMemory()

    ticket_id = call_with_options(
        memory,
        ["save_ticket"],
        [
            (subject, body, decision),
            (subject, body, understanding, decision),
            (subject, body, decision, customer_response)
        ]
    )

    memory.create_review(
        ticket_id,
        {
            "understanding": understanding,
            "decision": decision
        },
        customer_response
    )

    # ------------------------------------------------------
    # AGENT 5: FEEDBACK-BASED ADAPTABILITY
    # ------------------------------------------------------

    feedback_result = agents["feedback"].suggest(
        subject,
        body,
        exclude_ticket_id=ticket_id
    )

    # ------------------------------------------------------
    # RETURN COMPLETE RESULTS
    # ------------------------------------------------------

    return {
        "subject": subject,
        "body": body,
        "ticket_id": ticket_id,
        "understanding": understanding,
        "decision": decision,
        "policies": policies,
        "response": customer_response,
        "response_metadata": response_metadata,
        "feedback": feedback_result,
        "ticket_type": ticket_type,
        "priority": priority,
        "department": get_value(
            decision,
            "department",
            default=department
        ),
        "action": get_value(
            decision,
            "action",
            default="Human review"
        ),
        "status": "Pending Human Review",
        "requires_human_review": True
    }


# ==========================================================
# 5. SESSION STATE
# ==========================================================

if "ticket_result" not in st.session_state:
    st.session_state.ticket_result = None


# ==========================================================
# 6. SIDEBAR
# ==========================================================

with st.sidebar:

    st.header("System Information")

    st.success("Four processing agents available")

    st.write("**Agent 1:** Ticket Understanding")
    st.write("**Agent 2:** Decision Making")
    st.write("**Agent 3:** Knowledge Retrieval")
    st.write("**Agent 4:** Response Generation")

    st.divider()

    st.success("Feedback Agent available")

    st.write("**Agent 5:** Feedback-Based Adaptability")

    st.divider()

    st.write("**Database:** SQLite")
    st.write("**Knowledge Base:** Company Policies")
    st.write("**Learning Method:** Case-Based Reasoning")

    st.info(
        "Every ticket requires human approval. "
        "Feedback suggestions are advisory only. "
        "No customer messages are sent automatically."
    )


# ==========================================================
# 7. MAIN DASHBOARD
# ==========================================================

st.title("🤖 Intelligent Customer Support System")

st.write(
    "AI-powered multi-agent customer support ticket "
    "analysis, decision-making, knowledge retrieval, "
    "response generation, and feedback-based adaptability."
)

st.divider()


# ==========================================================
# 8. CUSTOMER INPUT FORM
# ==========================================================

st.header("📩 Submit Customer Support Ticket")

with st.form("ticket_form"):

    subject = st.text_input(
        "Ticket Subject",
        placeholder="Example: Laptop not working"
    )

    body = st.text_area(
        "Customer Message",
        placeholder=(
            "Example: My laptop stopped working yesterday. "
            "Please help me fix it."
        ),
        height=150
    )

    submitted = st.form_submit_button(
        "Analyze Ticket",
        type="primary",
        use_container_width=True
    )


# ==========================================================
# 9. PROCESS SUBMITTED TICKET
# ==========================================================

if submitted:

    if not subject.strip() or not body.strip():

        st.warning(
            "Please provide both the subject and message."
        )

    else:

        try:

            with st.spinner(
                "Processing customer ticket..."
            ):

                result = process_ticket(
                    subject.strip(),
                    body.strip()
                )

            st.session_state.ticket_result = result

        except Exception as error:

            st.session_state.ticket_result = None

            st.error(
                f"Ticket processing failed: {error}"
            )

            st.exception(error)


# ==========================================================
# 10. OUTPUT TABS
# ==========================================================

result = st.session_state.ticket_result

if result is not None:

    st.divider()

    business_tab, agent_tab = st.tabs([
        "💼 Business Output",
        "🧠 Agent Processing"
    ])

    # ======================================================
    # TAB 1: BUSINESS OUTPUT
    # ======================================================

    with business_tab:

        st.header("Business Output")

        st.caption(
            "Customer support operational results"
        )

        # --------------------------------------------------
        # TICKET SUMMARY
        # --------------------------------------------------

        st.subheader("Ticket Summary")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Ticket ID",
                str(result["ticket_id"])
            )

        with col2:
            st.metric(
                "Priority",
                str(result["priority"]).title()
            )

        with col3:
            st.metric(
                "Ticket Type",
                str(result["ticket_type"])
            )

        with col4:
            st.metric(
                "Status",
                str(result["status"])
            )

        st.divider()

        # --------------------------------------------------
        # CUSTOMER REQUEST
        # --------------------------------------------------

        st.subheader("Customer Request")

        st.write(
            "**Subject:**",
            result["subject"]
        )

        st.write(
            "**Customer Message:**",
            result["body"]
        )

        st.divider()

        # --------------------------------------------------
        # BUSINESS DECISION
        # --------------------------------------------------

        st.subheader("Business Decision")

        st.write(
            "**Assigned Department:**",
            result["department"]
        )

        st.write(
            "**Recommended Action:**",
            result["action"]
        )

        st.write(
            "**Current Status:**",
            result["status"]
        )

        st.warning(
            "Human review is required for every ticket."
        )

        st.divider()

        # --------------------------------------------------
        # FEEDBACK-BASED RECOMMENDATION
        # --------------------------------------------------

        st.subheader("🧠 Feedback-Based Recommendation")

        st.info(
            "This component searches previously approved "
            "customer tickets and suggests classifications "
            "based on similar cases. "
            "The suggestions do not automatically change "
            "the original predictions."
        )

        feedback = result["feedback"]

        st.write(
            "**Feedback Status:**",
            feedback["status"]
        )

        st.write(
            "**Approved Cases Searched:**",
            feedback["approved_cases_searched"]
        )

        suggestion = feedback.get("suggestion")

        if suggestion:

            st.success(
                "A recommendation was generated "
                "using previous human-approved feedback."
            )

            st.write("### Original AI vs Feedback Recommendation")

            comparison_rows = [
                {
                    "Field": "Ticket Type",
                    "Original AI": result["ticket_type"],
                    "Feedback Suggestion": suggestion.get(
                        "ticket_type",
                        "No suggestion"
                    )
                },
                {
                    "Field": "Priority",
                    "Original AI": result["priority"],
                    "Feedback Suggestion": suggestion.get(
                        "priority",
                        "No suggestion"
                    )
                },
                {
                    "Field": "Department",
                    "Original AI": result["department"],
                    "Feedback Suggestion": suggestion.get(
                        "department",
                        "No suggestion"
                    )
                }
            ]

            st.table(comparison_rows)

            # Identify differences

            differences = []

            original_values = {
                "ticket_type": result["ticket_type"],
                "priority": result["priority"],
                "department": result["department"]
            }

            for field, suggested_value in suggestion.items():

                original_value = original_values.get(field)

                if (
                    original_value is not None
                    and str(original_value).strip().lower()
                    != str(suggested_value).strip().lower()
                ):

                    differences.append({
                        "Field": field.replace("_", " ").title(),
                        "Original": original_value,
                        "Suggested": suggested_value
                    })

            if differences:

                st.warning(
                    "The Feedback Agent found differences "
                    "between previous human decisions "
                    "and the current AI predictions."
                )

                st.table(differences)

            else:

                st.success(
                    "Available feedback suggestions agree "
                    "with the original AI predictions."
                )

        else:

            st.info(
                "No classification recommendation is "
                "available from previous approved cases."
            )

        # --------------------------------------------------
        # SIMILAR PREVIOUS TICKETS
        # --------------------------------------------------

        st.write("### Similar Previously Approved Tickets")

        similar_cases = feedback.get("similar_cases", [])

        if similar_cases:

            for case in similar_cases:

                similarity_percentage = (
                    float(case["similarity"]) * 100
                )

                with st.expander(
                    f"Ticket #{case['ticket_id']} — "
                    f"{case['subject']} "
                    f"({similarity_percentage:.2f}% similarity)"
                ):

                    st.write(
                        "**Previous Ticket ID:**",
                        case["ticket_id"]
                    )

                    st.write(
                        "**Subject:**",
                        case["subject"]
                    )

                    st.write(
                        "**Similarity Score:**",
                        f"{similarity_percentage:.2f}%"
                    )

                    st.write(
                        "**Human-Approved Ticket Type:**",
                        case["ticket_type"]
                    )

                    st.write(
                        "**Human-Approved Priority:**",
                        case["priority"]
                    )

                    st.write(
                        "**Human-Approved Department:**",
                        case["department"]
                    )

                    st.write(
                        "**Approved Action:**",
                        case.get("action", "")
                    )

                    st.write(
                        "**Previous Review Notes:**",
                        case.get("review_note") or "None"
                    )

        else:

            st.warning(
                "No sufficiently similar approved "
                "tickets were found."
            )

        st.caption(
            "Similarity is based on TF-IDF and cosine "
            "similarity. It is not a confidence or "
            "accuracy percentage. Human review remains mandatory."
        )

        st.divider()

        # --------------------------------------------------
        # CUSTOMER RESPONSE DRAFT
        # --------------------------------------------------

        st.subheader("Customer Response Draft")

        response_meta = result.get("response_metadata", {})
        generator = response_meta.get("generator", "Not reported")
        llm_model = response_meta.get("llm_model")
        rag_used = response_meta.get("rag_used", False)
        policy_sources = response_meta.get("policy_sources", []) or []

        st.write("**Response Generator:**", generator)
        st.write("**LLM Model:**", llm_model or "Not used")
        st.write("**RAG Context Used:**", "Yes" if rag_used else "No")
        st.write(
            "**Retrieved Policy Sources:**",
            ", ".join(map(str, policy_sources)) if policy_sources else "None"
        )

        if "fallback" in str(generator).lower():
            st.warning(
                "The LLM was unavailable, so a rule-based draft was generated."
            )

        st.text_area(
            "Generated Response",
            value=result["response"],
            height=220,
            disabled=True,
            key=f"business_response_{result['ticket_id']}"
        )

        st.caption(
            "This response has not been sent "
            "to the customer."
        )

        st.divider()

        # --------------------------------------------------
        # SQLITE DATABASE
        # --------------------------------------------------

        st.subheader("SQLite Database")

        st.success(
            f"Ticket #{result['ticket_id']} "
            "saved successfully."
        )

        st.info(
            "Every ticket is pending review "
            "until approved or rejected."
        )

    # ======================================================
    # TAB 2: AGENT PROCESSING
    # ======================================================

    with agent_tab:

        st.header("Agent Processing")

        st.caption(
            "Technical details of the multi-agent system"
        )

        # --------------------------------------------------
        # AGENT 1
        # --------------------------------------------------

        st.subheader(
            "🧠 Agent 1: Ticket Understanding"
        )

        st.write(
            "Machine learning predictions:"
        )

        st.json(
            result["understanding"]
        )

        st.divider()

        # --------------------------------------------------
        # AGENT 2
        # --------------------------------------------------

        st.subheader(
            "🎯 Agent 2: Decision Making"
        )

        st.write(
            "Selected business action:"
        )

        st.json(
            result["decision"]
        )

        st.warning(
            "The dashboard requires human review "
            "for every ticket, regardless of the "
            "Decision Agent's internal review flag."
        )

        st.divider()

        # --------------------------------------------------
        # AGENT 3
        # --------------------------------------------------

        st.subheader(
            "📚 Agent 3: Knowledge Retrieval"
        )

        policies = result["policies"]

        st.write(
            f"Retrieved {len(policies)} "
            "relevant policy passages."
        )

        if policies:

            for index, policy in enumerate(
                policies,
                start=1
            ):

                source = get_value(
                    policy,
                    "source",
                    "filename",
                    default="Unknown"
                )

                content = get_value(
                    policy,
                    "content",
                    "policy",
                    "text",
                    default=""
                )

                similarity = get_value(
                    policy,
                    "similarity",
                    "score",
                    default="N/A"
                )

                with st.expander(
                    f"Policy {index}: {source}"
                ):

                    st.write(
                        "**Source:**",
                        source
                    )

                    st.write(
                        "**Content:**",
                        content
                    )

                    st.write(
                        "**Similarity:**",
                        similarity
                    )

        else:

            st.warning(
                "No relevant policies found."
            )

        st.divider()

        # --------------------------------------------------
        # AGENT 4
        # --------------------------------------------------

        st.subheader(
            "💬 Agent 4: Response Generation"
        )

        response_meta = result.get("response_metadata", {})
        st.write("**Generator:**", response_meta.get("generator", "Not reported"))
        st.write("**LLM Model:**", response_meta.get("llm_model") or "Not used")
        st.write(
            "**RAG Context Used:**",
            response_meta.get("rag_used", False)
        )
        st.write(
            "**Policy Sources:**",
            response_meta.get("policy_sources", []) or []
        )
        if response_meta.get("llm_error"):
            st.warning("LLM request failed; the fallback response was used.")
            with st.expander("LLM error details"):
                st.code(str(response_meta["llm_error"]))

        st.text_area(
            "Generated Customer Response",
            value=result["response"],
            height=200,
            disabled=True,
            key=f"agent_response_{result['ticket_id']}"
        )

        st.divider()

        # --------------------------------------------------
        # AGENT 5
        # --------------------------------------------------

        st.subheader(
            "🔄 Agent 5: Feedback-Based Adaptability"
        )

        st.write(
            "Previous human-approved tickets are "
            "used as advisory examples."
        )

        st.json(
            result["feedback"]
        )

        st.info(
            "The Feedback Agent uses case-based reasoning "
            "with TF-IDF and cosine similarity. "
            "It does not retrain the SVM models "
            "or automatically override decisions."
        )

        st.divider()

        st.success(
            "All agents completed processing."
        )

        st.write(
            "**SQLite Ticket ID:**",
            result["ticket_id"]
        )


# ==========================================================
# 11. HUMAN REVIEW AND APPROVAL
# ==========================================================

st.divider()

st.header("Human Review & Approval")

st.caption(
    "All tickets require a reviewer. "
    "Approving does not send an email."
)

memory = TicketMemory()

review_rows = memory.get_all_reviews()

if not review_rows:

    st.info(
        "Submit a ticket to create a review request."
    )

else:

    pending = [
        r for r in review_rows
        if r["review_status"] == "Pending Human Review"
    ]

    st.metric(
        "Tickets awaiting review",
        len(pending)
    )

    labels = {
        r["ticket_id"]: (
            f"#{r['ticket_id']} — "
            f"{r['subject']} "
            f"({r['review_status']})"
        )
        for r in review_rows
    }

    ticket_ids = list(labels)

    current_result = st.session_state.ticket_result

    default_index = 0

    if (
        current_result is not None
        and current_result["ticket_id"] in ticket_ids
    ):

        default_index = ticket_ids.index(
            current_result["ticket_id"]
        )

    selected_id = st.selectbox(
        "Select ticket",
        ticket_ids,
        format_func=lambda i: labels[i],
        index=default_index
    )

    ticket = memory.get_ticket(selected_id)

    review = memory.get_review(selected_id)

    if ticket and review:

        st.write(
            "**Customer subject:**",
            ticket["subject"]
        )

        st.write(
            "**Customer message:**",
            ticket["body"]
        )

        st.write(
            "**Review status:**",
            review["review_status"]
        )

        original = json.loads(
            review["original_predictions"]
        )

        with st.expander(
            "Original AI predictions and decision"
        ):

            st.json(original)

        # --------------------------------------------------
        # FEEDBACK FOR SELECTED TICKET
        # --------------------------------------------------

        if review["review_status"] == "Pending Human Review":

            st.subheader(
                "Feedback Assistance for Human Reviewer"
            )

            selected_feedback = FeedbackAgent().suggest(
                ticket["subject"],
                ticket["body"],
                exclude_ticket_id=selected_id
            )

            st.write(
                "**Feedback Status:**",
                selected_feedback["status"]
            )

            if selected_feedback["suggestion"]:

                st.write(
                    "**Suggested Classification Based "
                    "on Previous Human Decisions:**"
                )

                st.json(
                    selected_feedback["suggestion"]
                )

                st.caption(
                    "Suggestions are advisory. "
                    "The reviewer must decide whether "
                    "to apply them."
                )

            else:

                st.info(
                    "No feedback-based classification "
                    "suggestion is available."
                )

            if selected_feedback["similar_cases"]:

                with st.expander(
                    "View supporting approved cases"
                ):

                    for case in selected_feedback["similar_cases"]:

                        st.write(
                            f"**Ticket #{case['ticket_id']}** "
                            f"— {case['subject']}"
                        )

                        st.write(
                            "Similarity:",
                            f"{case['similarity']:.2%}"
                        )

                        st.write(
                            "Approved type:",
                            case["ticket_type"]
                        )

                        st.write(
                            "Approved priority:",
                            case["priority"]
                        )

                        st.write(
                            "Approved department:",
                            case["department"]
                        )

                        st.divider()

            # --------------------------------------------------
            # HUMAN REVIEW FORM
            # --------------------------------------------------

            st.subheader("Review and Final Decision")

            with st.form(
                f"review_form_{selected_id}"
            ):

                reviewer = st.text_input(
                    "Reviewer name (required)"
                )

                # Ticket type

                ticket_type_options = [
                    "Change",
                    "Incident",
                    "Problem",
                    "Request"
                ]

                current_type = ticket["ticket_type"]

                if current_type not in ticket_type_options:
                    ticket_type_options.insert(
                        0,
                        current_type or "Unknown"
                    )

                ticket_type = st.selectbox(
                    "Ticket type",
                    ticket_type_options,
                    index=ticket_type_options.index(
                        current_type
                        if current_type in ticket_type_options
                        else ticket_type_options[0]
                    )
                )

                # Priority

                priority_options = [
                    "low",
                    "medium",
                    "high"
                ]

                current_priority = str(
                    ticket["priority"]
                ).lower()

                priority = st.selectbox(
                    "Priority",
                    priority_options,
                    index=(
                        priority_options.index(current_priority)
                        if current_priority in priority_options
                        else 1
                    )
                )

                # Department

                department_options = [
                    "Billing and Payments",
                    "Customer Service",
                    "General Inquiry",
                    "Human Resources",
                    "IT Support",
                    "Product Support",
                    "Returns and Exchanges",
                    "Sales and Pre-Sales",
                    "Service Outages and Maintenance",
                    "Technical Support"
                ]

                current_dept = ticket["department"]

                if current_dept not in department_options:

                    department_options.insert(
                        0,
                        current_dept or "Unknown"
                    )

                department = st.selectbox(
                    "Department",
                    department_options,
                    index=department_options.index(
                        current_dept
                        if current_dept in department_options
                        else department_options[0]
                    )
                )

                # Action

                action = st.text_input(
                    "Recommended action",
                    value=ticket["action"] or ""
                )

                # Editable response

                response = st.text_area(
                    "Customer response draft (editable)",
                    value=review["original_response"],
                    height=220
                )

                # Notes

                note = st.text_area(
                    "Review notes / reason for corrections"
                )

                col_a, col_b = st.columns(2)

                with col_a:

                    approved = st.form_submit_button(
                        "Approve reviewed ticket",
                        type="primary"
                    )

                with col_b:

                    rejected = st.form_submit_button(
                        "Reject ticket"
                    )

                # ------------------------------------------
                # SAVE REVIEW
                # ------------------------------------------

                if approved or rejected:

                    if not reviewer.strip():

                        st.error(
                            "Please enter the reviewer name."
                        )

                    elif approved and not response.strip():

                        st.error(
                            "An approved ticket must "
                            "have a response draft."
                        )

                    else:

                        corrections = {
                            "ticket_type": ticket_type,
                            "priority": priority,
                            "department": department,
                            "action": action,
                            "response": response
                        }

                        try:

                            outcome = (
                                "Approved"
                                if approved
                                else "Rejected"
                            )

                            memory.submit_review(
                                selected_id,
                                outcome,
                                reviewer,
                                corrections,
                                note
                            )

                            st.success(
                                f"Ticket #{selected_id} "
                                f"marked {outcome}. "
                                "No email was sent."
                            )

                            st.rerun()

                        except Exception as exc:

                            st.error(
                                str(exc)
                            )

        # --------------------------------------------------
        # COMPLETED REVIEW
        # --------------------------------------------------

        else:

            if review["review_status"] == "Approved":

                st.success(
                    f"Ticket #{selected_id} was approved."
                )

            elif review["review_status"] == "Rejected":

                st.error(
                    f"Ticket #{selected_id} was rejected."
                )

            st.write(
                "**Reviewed by:**",
                review["reviewer"]
            )

            st.write(
                "**Reviewed at:**",
                review["reviewed_at"]
            )

            st.write(
                "**Final ticket type:**",
                review["reviewed_ticket_type"]
            )

            st.write(
                "**Final priority:**",
                review["reviewed_priority"]
            )

            st.write(
                "**Final department:**",
                review["reviewed_department"]
            )

            st.write(
                "**Final action:**",
                review["reviewed_action"]
            )

            st.text_area(
                "Reviewed response",
                value=review["reviewed_response"] or "",
                disabled=True,
                height=200
            )

            st.write(
                "**Review notes:**",
                review["review_note"] or "None"
            )


# ==========================================================
# 12. REVIEW HISTORY
# ==========================================================

st.divider()

st.header("Review History")

if review_rows:

    st.dataframe(
        review_rows,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info(
        "No review history is available yet."
    )

# ==========================================================
# 13. INCOMING CUSTOMER PORTAL TICKETS
# ==========================================================
# This is admin-only functionality. Never expose this dashboard publicly.
import sqlite3 as _portal_sqlite3
from pathlib import Path as _portal_Path

st.divider()
st.header("📨 Incoming Customer Portal Tickets")
_portal_db = _portal_Path(__file__).resolve().parent / "tickets.db"
with _portal_sqlite3.connect(_portal_db, timeout=10) as _conn:
    _conn.row_factory = _portal_sqlite3.Row
    _table = _conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='customer_portal_tickets'").fetchone()
    _incoming = []
    if _table:
        _incoming = [dict(row) for row in _conn.execute("""
            SELECT p.ticket_id, p.customer_name, t.subject, t.status, p.processing_json
            FROM customer_portal_tickets p JOIN tickets t ON t.id = p.ticket_id
            ORDER BY p.ticket_id DESC
        """).fetchall()]
if not _incoming:
    st.info("No customer portal tickets submitted yet.")
else:
    st.dataframe([{
        "Ticket ID": r["ticket_id"], "Customer": r["customer_name"],
        "Subject": r["subject"], "Status": r["status"]
    } for r in _incoming], use_container_width=True, hide_index=True)
    _selected = st.selectbox("Inspect customer ticket agents", _incoming,
        format_func=lambda r: f"#{r['ticket_id']} — {r['subject']}")
    _processing = json.loads(_selected["processing_json"])
    st.subheader("Saved Agent Processing")
    st.caption("These are the original outputs captured when the customer submitted the ticket.")
    for _title, _key in [
        ("Agent 1 — Ticket Understanding", "understanding"),
        ("Agent 2 — Decision Making", "decision"),
        ("Agent 3 — RAG Policy Retrieval", "policies"),
        ("Agent 4 — Gemini Response Metadata", "response_metadata"),
        ("Agent 5 — Feedback Adaptability", "feedback"),
    ]:
        with st.expander(_title):
            st.json(_processing.get(_key, {}))
    st.caption("To approve or reject this ticket, use Human Review & Approval above and select its ticket ID.")

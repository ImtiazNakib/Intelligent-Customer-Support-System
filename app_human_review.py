

import inspect
import streamlit as st

from ticket_understanding_agent import TicketUnderstandingAgent
from decision_agent import DecisionAgent
from knowledge_agent import KnowledgeAgent
from response_agent import ResponseAgent
from ticket_memory import TicketMemory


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
    """
    Call an available method with compatible arguments.
    """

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
# 3. INITIALIZE FOUR AGENTS
# ==========================================================

@st.cache_resource
def load_agents():

    return {
        "understanding": TicketUnderstandingAgent(),
        "decision": DecisionAgent(),
        "knowledge": KnowledgeAgent(),
        "response": ResponseAgent()
    }


# ==========================================================
# 4. COMPLETE FOUR-AGENT PIPELINE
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

    # Updated to support the new DecisionAgent
    # and its human-review rules.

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

    memory.create_review(ticket_id, {
        "understanding": understanding,
        "decision": decision
    }, customer_response)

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

    st.success("Four AI agents available")

    st.write("**Agent 1:** Ticket Understanding")
    st.write("**Agent 2:** Decision Making")
    st.write("**Agent 3:** Knowledge Retrieval")
    st.write("**Agent 4:** Response Generation")

    st.divider()

    st.write("**Database:** SQLite")
    st.write("**Knowledge Base:** Company Policies")

    st.info(
        "Every ticket requires human approval. "
        "No customer messages are sent automatically."
    )


# ==========================================================
# 7. MAIN DASHBOARD
# ==========================================================

st.title("🤖 Intelligent Customer Support System")

st.write(
    "AI-powered multi-agent customer support ticket "
    "analysis, decision-making, knowledge retrieval "
    "and response generation."
)

st.divider()


# ==========================================================
# 8. CUSTOMER INPUT FORM
# ==========================================================

st.header("ðŸ“© Submit Customer Support Ticket")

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
# 10. TWO MAIN OUTPUT TABS
# ==========================================================

result = st.session_state.ticket_result

if result is not None:

    st.divider()

    business_tab, agent_tab = st.tabs([
        "ðŸ’¼ Business Output",
        "ðŸ§  Agent Processing"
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

        st.warning("Human review is required for every ticket.")

        st.divider()

        # --------------------------------------------------
        # CUSTOMER RESPONSE DRAFT
        # --------------------------------------------------

        st.subheader("Customer Response Draft")

        st.text_area(
            "Generated Response",
            value=result["response"],
            height=220,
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

        st.info("Every ticket is pending review until approved or rejected.")

    # ======================================================
    # TAB 2: AGENT PROCESSING
    # ======================================================

    with agent_tab:

        st.header("Agent Processing")

        st.caption(
            "Technical details of the four-agent system"
        )

        # --------------------------------------------------
        # AGENT 1
        # --------------------------------------------------

        st.subheader(
            "ðŸ§  Agent 1: Ticket Understanding"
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
            "ðŸŽ¯ Agent 2: Decision Making"
        )

        st.write(
            "Selected business action:"
        )

        st.json(
            result["decision"]
        )

        if result["requires_human_review"]:

            st.warning(
                "Agent 2 flagged this ticket "
                "for human review."
            )

        st.divider()

        # --------------------------------------------------
        # AGENT 3
        # --------------------------------------------------

        st.subheader(
            "ðŸ“š Agent 3: Knowledge Retrieval"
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
            "ðŸ’¬ Agent 4: Response Generation"
        )

        st.text_area(
            "Generated Customer Response",
            value=result["response"],
            height=200,
            key=f"agent_response_{result['ticket_id']}"
        )

        st.divider()

        st.success(
            "All four agents completed processing."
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
st.caption("All tickets require a reviewer. Approving does not send an email.")

memory = TicketMemory()
review_rows = memory.get_all_reviews()

if not review_rows:
    st.info("Submit a ticket to create a review request.")
else:
    pending = [r for r in review_rows if r["review_status"] == "Pending Human Review"]
    st.metric("Tickets awaiting review", len(pending))
    labels = {r["ticket_id"]: f"#{r['ticket_id']} — {r['subject']} ({r['review_status']})" for r in review_rows}
    selected_id = st.selectbox("Select ticket", list(labels), format_func=lambda i: labels[i],
        index=0)
    ticket = memory.get_ticket(selected_id)
    review = memory.get_review(selected_id)

    if ticket and review:
        st.write("**Customer subject:**", ticket["subject"])
        st.write("**Customer message:**", ticket["body"])
        st.write("**Review status:**", review["review_status"])
        original = __import__("json").loads(review["original_predictions"])
        with st.expander("Original AI predictions and decision"):
            st.json(original)

        if review["review_status"] == "Pending Human Review":
            with st.form(f"review_form_{selected_id}"):
                reviewer = st.text_input("Reviewer name (required)")
                ticket_type = st.selectbox("Ticket type", ["Change", "Incident", "Problem", "Request"],
                    index=["Change", "Incident", "Problem", "Request"].index(ticket["ticket_type"])
                    if ticket["ticket_type"] in ["Change", "Incident", "Problem", "Request"] else 0)
                priority_options = ["low", "medium", "high"]
                priority = st.selectbox("Priority", priority_options,
                    index=priority_options.index(str(ticket["priority"]).lower())
                    if str(ticket["priority"]).lower() in priority_options else 1)
                department_options = [
                    "Billing and Payments", "Customer Service", "General Inquiry",
                    "Human Resources", "IT Support", "Product Support",
                    "Returns and Exchanges", "Sales and Pre-Sales",
                    "Service Outages and Maintenance", "Technical Support"
                ]
                current_dept = ticket["department"]
                if current_dept not in department_options:
                    department_options.insert(0, current_dept)
                department = st.selectbox("Department", department_options,
                    index=department_options.index(current_dept))
                action = st.text_input("Recommended action", value=ticket["action"] or "")
                response = st.text_area("Customer response draft (editable)",
                    value=review["original_response"], height=220)
                note = st.text_area("Review notes / reason for corrections")
                col_a, col_b = st.columns(2)
                with col_a:
                    approved = st.form_submit_button("Approve reviewed ticket", type="primary")
                with col_b:
                    rejected = st.form_submit_button("Reject ticket")

                if approved or rejected:
                    if not reviewer.strip():
                        st.error("Please enter the reviewer name.")
                    elif approved and not response.strip():
                        st.error("An approved ticket must have a response draft.")
                    else:
                        corrections = {
                            "ticket_type": ticket_type,
                            "priority": priority,
                            "department": department,
                            "action": action,
                            "response": response
                        }
                        try:
                            outcome = "Approved" if approved else "Rejected"
                            memory.submit_review(selected_id, outcome, reviewer, corrections, note)
                            st.success(f"Ticket #{selected_id} marked {outcome}. No email was sent.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
        else:
            st.success(f"Reviewed by {review['reviewer']} on {review['reviewed_at']}")
            st.write("**Final ticket type:**", review["reviewed_ticket_type"])
            st.write("**Final priority:**", review["reviewed_priority"])
            st.write("**Final department:**", review["reviewed_department"])
            st.write("**Final action:**", review["reviewed_action"])
            st.text_area("Reviewed response", value=review["reviewed_response"] or "", disabled=True)
            st.write("**Review notes:**", review["review_note"] or "None")

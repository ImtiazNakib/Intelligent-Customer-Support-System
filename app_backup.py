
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
        "status": get_value(
            decision,
            "status",
            default="Pending"
        ),
        "requires_human_review": get_value(
            decision,
            "requires_human_review",
            default=False
        )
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
        "Customer responses are drafts. "
        "Refunds, replacements and warranty approvals "
        "require human review."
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
# 10. TWO MAIN OUTPUT TABS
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

        # Human review information

        if result["requires_human_review"]:

            st.warning(
                "Human review is required before "
                "this request can be approved."
            )

        else:

            st.success(
                "Ticket routed according to "
                "the automated business rules."
            )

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

        st.info(
            "Refund, replacement and warranty "
            "approvals require human review."
        )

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

# ==========================================================
# INTELLIGENT CUSTOMER SUPPORT MULTI-AGENT SYSTEM
# ==========================================================

from ticket_understanding_agent import TicketUnderstandingAgent
from decision_agent import DecisionAgent
from knowledge_agent import KnowledgeAgent
from response_agent import ResponseAgent
from feedback_agent import FeedbackAgent
from ticket_memory import TicketMemory


def main():

    print("\n===== INTELLIGENT CUSTOMER SUPPORT SYSTEM =====")

    # ======================================================
    # STEP 1: Initialize Agents and Database
    # ======================================================

    agent1 = TicketUnderstandingAgent()
    agent2 = DecisionAgent()
    agent3 = KnowledgeAgent()
    agent4 = ResponseAgent()
    agent5 = FeedbackAgent()

    memory = TicketMemory()

    # ======================================================
    # STEP 2: Example Customer Ticket
    # ======================================================

    subject = "Laptop not working"

    body = (
        "My laptop stopped working yesterday. "
        "I purchased it last month and want a warranty repair."
    )

    print("\nCustomer Subject:", subject)
    print("Customer Message:", body)

    # ======================================================
    # STEP 3: Agent 1 — Ticket Understanding
    # ======================================================

    understanding = agent1.analyze_ticket(subject, body)

    print("\n===== AGENT 1: TICKET UNDERSTANDING =====")
    print("Ticket Type:", understanding["ticket_type"])
    print("Priority:", understanding["priority"])
    print("Department:", understanding["department"])

    # ======================================================
    # STEP 4: Agent 5 — Feedback Memory
    # ======================================================

    feedback = agent5.suggest(subject, body)

    print("\n===== AGENT 5: FEEDBACK MEMORY =====")

    print("Status:", feedback["status"])
    print(
        "Approved Cases Searched:",
        feedback["approved_cases_searched"]
    )

    print("Suggested Labels:", feedback["suggestion"])

    if feedback["similar_cases"]:

        print("\nSimilar Human-Approved Tickets:")

        for case in feedback["similar_cases"]:

            print("\nTicket ID:", case["ticket_id"])
            print("Subject:", case["subject"])
            print("Similarity:", case["similarity"])
            print("Ticket Type:", case["ticket_type"])
            print("Priority:", case["priority"])
            print("Department:", case["department"])

    else:
        print("No sufficiently similar approved tickets found.")

    print("\nFeedback is advisory only.")

    # ======================================================
    # STEP 5: Agent 2 — Decision Making
    # ======================================================

    decision = agent2.make_decision(
        understanding,
        subject,
        body
    )

    print("\n===== AGENT 2: DECISION MAKING =====")

    print("Action:", decision["action"])
    print("Status:", decision["status"])
    print(
        "Requires Escalation:",
        decision["requires_human_review"]
    )

    # ======================================================
    # STEP 6: Agent 3 — Knowledge Retrieval
    # ======================================================

    customer_message = subject + " " + body

    policies = agent3.search_policy(
        customer_message,
        top_k=3
    )

    print("\n===== AGENT 3: KNOWLEDGE RETRIEVAL =====")

    if not policies:
        print("No relevant policies found.")

    for i, policy in enumerate(policies, start=1):

        print(f"\nPolicy {i}")
        print("Source:", policy["source"])
        print("Content:", policy["content"])
        print("Similarity:", policy["score"])

    # ======================================================
    # STEP 7: Agent 4 — Gemini + RAG Response Generation
    # ======================================================

    response_result = agent4.generate_response(
        subject,
        body,
        decision,
        policies
    )

    print("\n===== AGENT 4: RESPONSE GENERATION =====")

    print("\nCustomer Response Draft:")
    print(response_result["response"])

    print("\nGenerator:", response_result["generator"])
    print("LLM Model:", response_result["llm_model"])
    print("RAG Used:", response_result["rag_used"])
    print("Policy Sources:", response_result["policy_sources"])

    if response_result.get("llm_error"):
        print("LLM Error:", response_result["llm_error"])

    # ======================================================
    # STEP 8: Save Ticket in SQLite
    # ======================================================

    ticket_id = memory.save_ticket(
        subject,
        body,
        decision
    )

    print("\n===== SQLITE DATABASE =====")
    print("Saved Ticket ID:", ticket_id)

    # ======================================================
    # STEP 9: Create Human Review Record
    # ======================================================

    memory.create_review(
        ticket_id=ticket_id,
        predictions=decision,
        response=response_result["response"]
    )

    review = memory.get_review(ticket_id)

    print("\n===== HUMAN REVIEW =====")

    print("Ticket ID:", ticket_id)
    print("Review Status:", review["review_status"])
    print("Original Predictions Saved: Yes")
    print("Original Response Saved: Yes")

    # ======================================================
    # STEP 10: Final System Summary
    # ======================================================

    print("\n===== FIVE-AGENT PIPELINE COMPLETED =====")

    print("Agent 1: Ticket understanding completed.")
    print("Agent 5: Feedback retrieval completed.")
    print("Agent 2: Decision making completed.")
    print("Agent 3: Knowledge retrieval completed.")
    print("Agent 4: Response generation completed.")

    print("\nTicket saved in SQLite.")
    print("Human review record created.")

    print("\nFINAL STATUS: Pending Human Review")

    print(
        "\nIMPORTANT: The generated response is a draft. "
        "A human reviewer must approve it before sending."
    )


if __name__ == "__main__":
    main()
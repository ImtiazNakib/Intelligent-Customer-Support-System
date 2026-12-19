
class DecisionAgent:

    def make_decision(self, analysis, subject="", body=""):

        # Step 1: Receive ML predictions from Agent 1
        ticket_type = analysis["ticket_type"]
        priority = str(analysis["priority"]).lower()
        department = analysis["department"]

        # Step 2: Understand the customer's request
        message = (subject + " " + body).lower()

        # Step 3: Identify requests needing human approval
        sensitive_keywords = [
            "refund",
            "warranty",
            "replacement",
            "replace",
            "repair"
        ]

        requires_approval = any(
            keyword in message
            for keyword in sensitive_keywords
        )

        # Step 4: Apply business decision rules
        if requires_approval or priority == "high":
            action = "Escalate for human review"
            status = "Pending Human Review"

        elif priority == "medium":
            action = f"Assign to {department}"
            status = "Assigned"

        else:
            action = f"Add to {department} support queue"
            status = "Queued"

        # Step 5: Return decision
        return {
            "ticket_type": ticket_type,
            "priority": priority,
            "department": department,
            "action": action,
            "status": status,
            "requires_human_review": (
                requires_approval or priority == "high"
            )
        }


# ==================================================
# TEST AGENT 2
# ==================================================

if __name__ == "__main__":

    agent = DecisionAgent()

    sample_analysis = {
        "ticket_type": "Request",
        "priority": "medium",
        "department": "IT Support"
    }

    subject = "Laptop warranty repair"

    body = (
        "My laptop stopped working yesterday. "
        "I purchased it last month and want a warranty repair."
    )

    result = agent.make_decision(
        sample_analysis,
        subject,
        body
    )

    print("\n===== AGENT 2 OUTPUT =====")

    for key, value in result.items():
        print(f"{key}: {value}")

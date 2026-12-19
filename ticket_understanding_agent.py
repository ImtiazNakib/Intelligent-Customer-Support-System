
import joblib

class TicketUnderstandingAgent:

    def __init__(self):
        # Load trained ML models
        self.type_model = joblib.load("models/type_svm.pkl")
        self.priority_model = joblib.load("models/priority_svm.pkl")
        self.department_model = joblib.load("models/queue_svm.pkl")

    def analyze_ticket(self, subject, body):
        # Combine customer information
        text = (subject + " " + body).strip()

        if not text:
            raise ValueError("Customer ticket cannot be empty.")

        # Predict ticket details
        ticket_type = self.type_model.predict([text])[0]
        priority = self.priority_model.predict([text])[0]
        department = self.department_model.predict([text])[0]

        # Return structured output
        return {
            "ticket_type": ticket_type,
            "priority": priority,
            "department": department
        }


# Test Agent 1
if __name__ == "__main__":

    agent = TicketUnderstandingAgent()

    result = agent.analyze_ticket(
        "Laptop not working",
        "My laptop stopped working yesterday. Please help me fix it."
    )

    print("\n===== AGENT 1 OUTPUT =====")
    print("Ticket Type:", result["ticket_type"])
    print("Priority:", result["priority"])
    print("Department:", result["department"])

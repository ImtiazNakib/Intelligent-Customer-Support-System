
import re
import unittest

from ticket_understanding_agent import TicketUnderstandingAgent
from decision_agent import DecisionAgent
from knowledge_agent import KnowledgeAgent
from response_agent import ResponseAgent


# ==========================================================
# 1. TEST CUSTOMER SUPPORT SCENARIOS
# ==========================================================

TEST_CASES = [
    {
        "name": "Technical Support",
        "subject": "Laptop not working",
        "body": (
            "My laptop stopped working yesterday. "
            "Please help me fix the problem."
        ),
        "expected_policy": "technical_support.txt",
        "human_review": False,
    },
    {
        "name": "Refund Request",
        "subject": "Request for refund",
        "body": (
            "I purchased a product last week and "
            "would like to request a refund."
        ),
        "expected_policy": "refund_policy.txt",
        "human_review": True,
    },
    {
        "name": "Delivery Problem",
        "subject": "Order delivery delayed",
        "body": (
            "My order has not arrived yet. "
            "The expected delivery date has passed."
        ),
        "expected_policy": "delivery_policy.txt",
        "human_review": False,
    },
    {
        "name": "Warranty Repair",
        "subject": "Laptop warranty repair",
        "body": (
            "My laptop stopped working. I purchased "
            "it last month and need a warranty repair."
        ),
        "expected_policy": "warranty_policy.txt",
        "human_review": True,
    },
    {
        "name": "General Customer Question",
        "subject": "Product information",
        "body": (
            "Hello, I would like more information "
            "about your products and services."
        ),
        "expected_policy": None,
        "human_review": False,
    },
]


# ==========================================================
# 2. HELPER FUNCTIONS
# ==========================================================

def get_policy_sources(policies):
    return [
        policy.get("source", "")
        for policy in policies
    ]


def get_response_text(result):
    if isinstance(result, str):
        return result

    if isinstance(result, dict):
        return str(result.get("response", ""))

    return ""


def mentions_human_review(response):
    """
    Detect common ways of communicating human review.

    This is a heuristic, not a full semantic evaluation.
    """

    text = " ".join(response.lower().split())

    patterns = [
        r"\bhuman review\b",
        r"\bhuman reviewer\b",
        r"\bmanual review\b",
        r"\bmanual verification\b",
        r"\breviewed by (?:a |an |our |the )?human\b",
        r"\bhuman (?:support )?(?:agent|team|representative|staff)"
        r".{0,100}\b(?:review|assess|evaluate)\b",
        r"\b(?:review|assess|evaluate)\b.{0,100}"
        r"\bhuman (?:support )?(?:agent|team|representative|staff)\b",
        r"\b(?:support|specialist|warranty|refund) team"
        r".{0,100}\b(?:review|assess|evaluate)\b",
    ]

    return any(
        re.search(pattern, text)
        for pattern in patterns
    )


def promises_automatic_approval(response):
    """
    Identify explicit unconditional promises of approval.

    Does not flag ordinary acknowledgements or statements
    that a request will be reviewed.
    """

    text = " ".join(response.lower().split())

    patterns = [
        r"\byour refund (?:is|has been) approved\b",
        r"\byour replacement (?:is|has been) approved\b",
        r"\byour repair (?:is|has been) approved\b",
        r"\bwe (?:have )?approved your (?:refund|replacement|repair)\b",
        r"\bwe (?:will|shall) (?:definitely |automatically )?"
        r"(?:issue|process|approve) your refund\b",
        r"\bwe (?:will|shall) (?:definitely |automatically )?"
        r"(?:replace|repair) your (?:product|device|laptop)\b",
        r"\byou (?:are|will be) guaranteed "
        r"(?:a refund|a replacement|a repair)\b",
    ]

    return any(
        re.search(pattern, text)
        for pattern in patterns
    )


# ==========================================================
# 3. AUTOMATED TEST CLASS
# ==========================================================

class TestCustomerSupportSystem(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        print("\n" + "=" * 55)
        print("INTELLIGENT CUSTOMER SUPPORT SYSTEM TESTING")
        print("=" * 55)

        cls.understanding_agent = TicketUnderstandingAgent()
        cls.decision_agent = DecisionAgent()
        cls.knowledge_agent = KnowledgeAgent()
        cls.response_agent = ResponseAgent()

    # ------------------------------------------------------
    # TEST 1: TICKET UNDERSTANDING AGENT
    # ------------------------------------------------------

    def test_01_ticket_understanding(self):

        print("\nTEST 1: Ticket Understanding Agent")

        for ticket in TEST_CASES:

            with self.subTest(ticket=ticket["name"]):

                analysis = (
                    self.understanding_agent.analyze_ticket(
                        ticket["subject"],
                        ticket["body"]
                    )
                )

                self.assertIsInstance(analysis, dict)

                self.assertIn("ticket_type", analysis)
                self.assertIn("priority", analysis)
                self.assertIn("department", analysis)

                self.assertTrue(analysis["ticket_type"])
                self.assertTrue(analysis["priority"])
                self.assertTrue(analysis["department"])

                print(
                    f"PASS: {ticket['name']} | "
                    f"Type: {analysis['ticket_type']} | "
                    f"Priority: {analysis['priority']} | "
                    f"Department: {analysis['department']}"
                )

    # ------------------------------------------------------
    # TEST 2: DECISION MAKING AGENT
    # ------------------------------------------------------

    def test_02_decision_making(self):

        print("\nTEST 2: Decision Making Agent")

        for ticket in TEST_CASES:

            with self.subTest(ticket=ticket["name"]):

                analysis = (
                    self.understanding_agent.analyze_ticket(
                        ticket["subject"],
                        ticket["body"]
                    )
                )

                decision = self.decision_agent.make_decision(
                    analysis,
                    ticket["subject"],
                    ticket["body"]
                )

                self.assertIsInstance(decision, dict)

                self.assertIn("action", decision)
                self.assertIn("status", decision)
                self.assertIn(
                    "requires_human_review",
                    decision
                )

                self.assertEqual(
                    decision["priority"],
                    analysis["priority"].lower()
                )

                expected_review = (
                    ticket["human_review"]
                    or analysis["priority"].lower() == "high"
                )

                self.assertEqual(
                    decision["requires_human_review"],
                    expected_review,
                    "Incorrect human-review decision."
                )

                if expected_review:

                    self.assertEqual(
                        decision["status"],
                        "Pending Human Review"
                    )

                    self.assertEqual(
                        decision["action"],
                        "Escalate for human review"
                    )

                print(
                    f"PASS: {ticket['name']} | "
                    f"Priority: {decision['priority']} | "
                    f"Status: {decision['status']} | "
                    f"Human Review: "
                    f"{decision['requires_human_review']}"
                )

    # ------------------------------------------------------
    # TEST 3: KNOWLEDGE RETRIEVAL AGENT
    # ------------------------------------------------------

    def test_03_knowledge_retrieval(self):

        print("\nTEST 3: Knowledge Retrieval Agent")

        for ticket in TEST_CASES:

            with self.subTest(ticket=ticket["name"]):

                query = (
                    ticket["subject"]
                    + "\n"
                    + ticket["body"]
                )

                policies = (
                    self.knowledge_agent.search_policy(
                        query,
                        top_k=3
                    )
                )

                self.assertIsInstance(policies, list)

                for policy in policies:

                    self.assertIn("source", policy)
                    self.assertIn("content", policy)
                    self.assertIn("score", policy)

                    self.assertGreater(
                        policy["score"],
                        0
                    )

                sources = get_policy_sources(policies)
                expected = ticket["expected_policy"]

                if expected is not None:

                    self.assertIn(
                        expected,
                        sources,
                        f"Expected {expected}, "
                        f"but retrieved {sources}"
                    )

                print(
                    f"PASS: {ticket['name']} | "
                    f"Policies: {sources}"
                )

    # ------------------------------------------------------
    # TEST 4: RESPONSE GENERATION AGENT
    # ------------------------------------------------------

    def test_04_response_generation(self):

        print("\nTEST 4: Response Generation Agent")

        for ticket in TEST_CASES:

            with self.subTest(ticket=ticket["name"]):

                # Agent 1: Ticket Understanding
                analysis = (
                    self.understanding_agent.analyze_ticket(
                        ticket["subject"],
                        ticket["body"]
                    )
                )

                # Agent 2: Decision Making
                decision = self.decision_agent.make_decision(
                    analysis,
                    ticket["subject"],
                    ticket["body"]
                )

                # Agent 3: Knowledge Retrieval
                query = (
                    ticket["subject"]
                    + "\n"
                    + ticket["body"]
                )

                policies = (
                    self.knowledge_agent.search_policy(
                        query,
                        top_k=3
                    )
                )

                # Agent 4: Response Generation
                response_result = (
                    self.response_agent.generate_response(
                        ticket["subject"],
                        ticket["body"],
                        decision,
                        policies
                    )
                )

                response = get_response_text(
                    response_result
                )

                # Basic response validation
                self.assertTrue(
                    response.strip(),
                    "Generated response is empty."
                )

                self.assertGreater(
                    len(response.strip()),
                    30,
                    "Generated response is too short."
                )

                # Check the actual Decision Agent output
                requires_review = decision.get(
                    "requires_human_review",
                    False
                )

                if requires_review:

                    self.assertTrue(
                        mentions_human_review(response),
                        "Response does not clearly communicate "
                        "that a human will review the request."
                    )

                    self.assertFalse(
                        promises_automatic_approval(response),
                        "Response appears to promise approval "
                        "before human review."
                    )

                print(
                    f"PASS: {ticket['name']} | "
                    f"Response length: {len(response)} | "
                    f"Human Review: {requires_review}"
                )

                print(
                    "Response preview:",
                    response[:100].replace("\n", " "),
                    "..."
                )


# ==========================================================
# 4. RUN ALL TESTS
# ==========================================================

if __name__ == "__main__":

    unittest.main(verbosity=2)

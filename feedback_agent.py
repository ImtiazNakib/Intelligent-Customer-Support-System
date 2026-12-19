
"""Retrieve human-approved support ticket decisions as advisory feedback.

Run: python feedback_agent.py
Requires: scikit-learn and the existing tickets.db.
"""

import json
import sqlite3
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


DB_PATH = Path(__file__).resolve().parent / "tickets.db"


class FeedbackAgent:

    def __init__(
        self,
        db_path=DB_PATH,
        similarity_threshold=0.15,
        max_examples=3
    ):
        self.db_path = Path(db_path)
        self.similarity_threshold = similarity_threshold
        self.max_examples = max_examples

    def _approved_cases(self, exclude_ticket_id=None):
        """Load only human-approved historical tickets."""

        if not self.db_path.is_file():
            return []

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            sql = """
                SELECT
                    t.id AS ticket_id,
                    t.subject,
                    t.body,
                    r.reviewed_ticket_type AS ticket_type,
                    r.reviewed_priority AS priority,
                    r.reviewed_department AS department,
                    r.reviewed_action AS action,
                    r.review_note AS review_note

                FROM tickets AS t

                JOIN ticket_reviews AS r
                    ON r.ticket_id = t.id

                WHERE r.review_status = 'Approved'
                  AND r.reviewed_ticket_type IS NOT NULL
                  AND r.reviewed_priority IS NOT NULL
                  AND r.reviewed_department IS NOT NULL
            """

            params = []

            if exclude_ticket_id is not None:
                sql += " AND t.id != ?"
                params.append(exclude_ticket_id)

            rows = conn.execute(sql, params).fetchall()

            return [dict(row) for row in rows]

    def suggest(self, subject, body, exclude_ticket_id=None):
        """
        Find similar approved tickets.

        Returns:
        - Similar historical cases
        - Advisory classification suggestions
        - Similarity diagnostics

        Never automatically changes a ticket.
        """

        query = f"{subject or ''} {body or ''}".strip()

        if not query:
            raise ValueError(
                "Subject and body cannot both be empty."
            )

        cases = self._approved_cases(
            exclude_ticket_id=exclude_ticket_id
        )

        result = {
            "status": "No matching approved feedback",
            "suggestion": None,
            "similar_cases": [],
            "approved_cases_searched": len(cases),
            "note": (
                "Advisory only. Human review is always required."
            ),
        }

        if not cases:
            return result

        documents = [
            f"{case['subject'] or ''} {case['body'] or ''}".strip()
            for case in cases
        ]

        try:
            vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2)
            )

            vectors = vectorizer.fit_transform(
                documents + [query]
            )

        except ValueError:
            return result

        scores = cosine_similarity(
            vectors[-1],
            vectors[:-1]
        ).ravel()

        ranked = sorted(
            range(len(cases)),
            key=lambda i: scores[i],
            reverse=True
        )

        # Diagnostic information for testing.
        result["highest_similarity"] = round(
            float(scores[ranked[0]]), 4
        )

        result["similarity_threshold"] = (
            self.similarity_threshold
        )

        # Only return cases meeting the threshold.
        matches = [
            i for i in ranked
            if scores[i] >= self.similarity_threshold
        ]

        matches = matches[:self.max_examples]

        if not matches:
            return result

        evidence = []

        for i in matches:
            case = cases[i]

            evidence.append({
                "ticket_id": case["ticket_id"],
                "subject": case["subject"],
                "similarity": round(
                    float(scores[i]), 4
                ),
                "ticket_type": case["ticket_type"],
                "priority": case["priority"],
                "department": case["department"],
                "action": case["action"],
                "review_note": case["review_note"],
            })

        # Only suggest labels when all retrieved
        # approved examples agree.
        suggestion = {}

        for field in (
            "ticket_type",
            "priority",
            "department"
        ):
            values = [
                example[field]
                for example in evidence
            ]

            if len(set(values)) == 1:
                suggestion[field] = values[0]

        result["status"] = (
            "Similar approved cases found"
        )

        result["similar_cases"] = evidence

        result["suggestion"] = (
            suggestion if suggestion else None
        )

        return result


if __name__ == "__main__":

    agent = FeedbackAgent()

    output = agent.suggest(
        subject="Laptop not working",
        body=(
            "My laptop stopped working yesterday. "
            "Please help me fix the problem. "
            "I have already restarted the laptop, "
            "but the issue remains unresolved."
        ),
        exclude_ticket_id=24
    )

    print("\n===== AGENT 5: FEEDBACK OUTPUT =====")

    print(
        json.dumps(
            output,
            indent=2,
            ensure_ascii=False
        )
    )

    print("\n===== AGENT 5 SUMMARY =====")
    print("Status:", output["status"])
    print(
        "Approved cases searched:",
        output["approved_cases_searched"]
    )
    print(
        "Highest similarity:",
        output.get("highest_similarity")
    )
    print(
        "Similar cases found:",
        len(output["similar_cases"])
    )
    print(
        "Advisory suggestion:",
        output["suggestion"]
    )

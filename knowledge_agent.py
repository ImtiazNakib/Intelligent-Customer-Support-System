
from pathlib import Path
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class KnowledgeAgent:
    def __init__(self):
        self.folder = Path(__file__).resolve().parent / "knowledge_base"
        self.documents = []

        for file in sorted(self.folder.glob("*.txt")):
            content = file.read_text(encoding="utf-8")

            # Split policies into individual rules
            sections = re.split(r"\n\s*\d+\.\s+", content)

            for section in sections:
                section = section.strip()
                if section:
                    self.documents.append({
                        "source": file.name,
                        "content": section
                    })

        if not self.documents:
            raise ValueError("No policy documents found.")

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2)
        )

        self.matrix = self.vectorizer.fit_transform(
            [doc["content"] for doc in self.documents]
        )

    def search_policy(self, query, top_k=3):
        query_vector = self.vectorizer.transform([query])

        scores = cosine_similarity(
            query_vector, self.matrix
        )[0]

        ranked = scores.argsort()[::-1]

        results = []

        for index in ranked:
            if scores[index] <= 0:
                continue

            results.append({
                "source": self.documents[index]["source"],
                "content": self.documents[index]["content"],
                "score": round(float(scores[index]), 4)
            })

            if len(results) >= top_k:
                break

        return results


if __name__ == "__main__":
    agent = KnowledgeAgent()

    customer_message = (
        "My laptop stopped working yesterday. "
        "I want a refund or warranty repair."
    )

    results = agent.search_policy(customer_message, top_k=4)

    print("\n===== AGENT 3: KNOWLEDGE RETRIEVAL =====")
    print("Customer:", customer_message)

    if not results:
        print("No relevant policy found.")

    for result in results:
        print("\nSource:", result["source"])
        print("Policy:", result["content"])
        print("Similarity:", result["score"])

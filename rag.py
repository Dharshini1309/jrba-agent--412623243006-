
# AI-assisted

import re
import math
from pathlib import Path


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "to", "of", "and",
    "or", "in", "on", "for", "my", "i", "me", "you", "your",
    "we", "our", "it", "this", "that", "do", "does", "what",
    "how", "can", "with", "be", "if", "at", "by", "from"
}


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [word for word in words if word not in STOPWORDS]


def load_chunks(docs_dir="docs"):
    chunks = []

    for file in sorted(Path(docs_dir).glob("*.md")):
        text = file.read_text(encoding="utf-8")
        blocks = re.split(r"\n\s*\n", text)

        chunk_number = 0

        for block in blocks:
            block = block.strip()

            if not block or block.startswith("# "):
                continue

            chunk_number += 1

            chunks.append({
                "id": f"{file.name}#{chunk_number}",
                "source": file.name,
                "text": block
            })

    return chunks


class PolicySearch:

    def __init__(self, docs_dir="docs"):
        self.chunks = load_chunks(docs_dir)

    def search(self, query, k=3):
        query_words = tokenize(query)

        if not query_words:
            return []

        documents = [
            tokenize(chunk["text"]) for chunk in self.chunks
        ]

        N = len(documents)

        if N == 0:
            return []

        avgdl = sum(len(doc) for doc in documents) / N

        k1 = 1.5
        b = 0.75
        results = []

        for i, doc in enumerate(documents):
            score = 0

            for word in query_words:
                tf = doc.count(word)

                if tf == 0:
                    continue

                df = sum(1 for d in documents if word in d)

                idf = math.log(
                    1 + (N - df + 0.5) / (df + 0.5)
                )

                dl = len(doc)

                score += (
                    idf * tf * (k1 + 1)
                    / (tf + k1 * (1 - b + b * dl / avgdl))
                )

            if score > 0:
                results.append({
                    **self.chunks[i],
                    "score": round(score, 3)
                })

        results.sort(
            key=lambda item: (-item["score"], item["id"])
        )

        return results[:k]


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python rag.py <question>")
        sys.exit(1)

    search = PolicySearch()

    for result in search.search(" ".join(sys.argv[1:])):
        print(
            result["score"],
            result["id"],
            result["text"][:70]
        )

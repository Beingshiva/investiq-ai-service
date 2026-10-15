"""
RAG service — INVESTIQ's Q&A engine.

Retrieval strategy:
- Extract meaningful keywords from the question
- Score pages by keyword density (not just page order)
- Prefer pages with numbers (likely financial tables)
- Send the top 3 focused pages to the LLM
"""
from typing import List, Dict, Any
from pathlib import Path
import re

from app.services.pdf_reader import PDFReader
from app.services.llm_service import LLMService


SYSTEM_PROMPT = """You are INVESTIQ, a financial analyst assistant.

Your job: answer the user's question using ONLY the context pages provided.

Rules:
1. Read the context carefully. The answer is often in a table or a sentence with a $ amount.
2. Answer directly and concisely — one or two sentences.
3. Always include page citations in the format [page N].
4. Include the exact dollar amount or figure from the context.
5. If the context truly doesn't contain the answer, say: "I could not find this in the provided report."
"""


class RAGService:

    def __init__(self):
        self.llm = LLMService()

    def _extract_keywords(self, question: str) -> List[str]:
        stop_words = {
            "what", "was", "were", "the", "in", "of", "is", "for", "to", "and",
            "a", "an", "on", "at", "by", "with", "how", "did", "does", "do",
            "from", "that", "this", "it", "as", "or", "be", "are", "please",
            "tell", "me", "about", "compare", "compared", "comparison",
            "much", "many", "when", "where", "which", "who", "whom",
        }
        words = re.findall(r"\b[a-zA-Z]{3,}\b", question.lower())
        keywords = [w for w in words if w not in stop_words]
        # Also extract years like 2025
        years = re.findall(r"\b20\d{2}\b", question)
        return list(set(keywords + years))

    def _score_page(self, text: str, keywords: List[str]) -> int:
        """
        Score a page based on keyword hits and financial signals.
        Pages with more keyword mentions + numbers win.
        """
        text_lower = text.lower()
        score = 0

        # Keyword hits
        for kw in keywords:
            score += text_lower.count(kw) * 3

        # Financial signals — tables with $ signs and numbers
        score += len(re.findall(r"\$\s?\d", text)) * 5
        score += len(re.findall(r"\b\d+,\d{3}\b", text)) * 4  # e.g. 94,827
        score += len(re.findall(r"\b\d+\.\d+\s?(billion|million|%)\b", text_lower)) * 4

        # Revenue/income specific boost
        for term in ["total revenue", "total revenues", "results of operations", "income statement"]:
            score += text_lower.count(term) * 8

        return score

    def _retrieve_context(
        self, pdf_path: Path, question: str, max_pages: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant pages, ranked by score (not page number).
        """
        reader = PDFReader(str(pdf_path))
        keywords = self._extract_keywords(question)

        # Get all matches across all keywords (deduplicated by page)
        page_texts: Dict[int, str] = {}
        for kw in keywords:
            for match in reader.search_keyword(kw):
                page = match["page"]
                if page not in page_texts:
                    page_texts[page] = match["snippet"]

        if not page_texts:
            return []

        # Score each page
        scored = []
        for page, text in page_texts.items():
            score = self._score_page(text, keywords)
            scored.append({"page": page, "score": score, "snippet": text})

        # Sort by score descending, take top N
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:max_pages]

    def answer_question(self, pdf_filename: str, question: str, uploads_dir: Path) -> Dict[str, Any]:
        pdf_path = uploads_dir / pdf_filename
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_filename}")

        context_pages = self._retrieve_context(pdf_path, question)

        if not context_pages:
            return {
                "question": question,
                "answer": "I could not find this in the provided report.",
                "citations": [],
                "context_pages_used": 0,
                "model": self.llm.model,
            }

        # Build a clean, focused prompt
        context_text = "\n\n".join(
            f"--- Page {p['page']} ---\n{p['snippet']}" for p in context_pages
        )

        user_prompt = f"""CONTEXT PAGES:

{context_text}

QUESTION: {question}

Instructions:
- Read the context pages above carefully.
- Find the exact answer (look for $ amounts, percentages, or years).
- Write your final answer in 1-2 sentences.
- End with the page citation in [page N] format.
"""

        answer = self.llm.chat(SYSTEM_PROMPT, user_prompt)

        return {
            "question": question,
            "answer": answer,
            "citations": [
                {"page": p["page"], "score": p["score"]} for p in context_pages
            ],
            "context_pages_used": len(context_pages),
            "model": self.llm.model,
        }
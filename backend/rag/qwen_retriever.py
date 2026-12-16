import json
import os
import requests
from rag.vector_store import PolicyVectorStore


DEFAULT_CONSTRAINTS = {
    "max_periods_per_day_per_section": 6,
    "max_consecutive_periods_same_teacher_section": 2,
    "max_weekly_teaching_periods": 18,
    "max_weekly_substitution_periods": 6,
    "balance_across_days": True,
    "summary_rules": [
        "No teacher can be assigned to two sections in the same day and period.",
        "No section can have two classes in the same day and period.",
        "Respect teacher weekly teaching capacity and availability slots.",
        "Distribute subject periods evenly across Monday to Friday.",
    ],
}


class QwenRuleRetriever:
    def __init__(self, vector_store: PolicyVectorStore | None = None):
        self.vector_store = vector_store or PolicyVectorStore()
        self.ollama_url = os.getenv("QWEN_API_URL", "http://localhost:11434/api/generate")
        self.model_name = os.getenv("QWEN_MODEL", "qwen2.5:7b")

    def retrieve_context(self, topic: str = "college timetable constraints and teacher workload", k: int = 4) -> list[str]:
        hits = self.vector_store.query(topic, n_results=k)
        return [h["text"] for h in hits if h.get("text")]

    def extract_constraints(self, semester_id: int | None = None) -> dict:
        context_chunks = self.retrieve_context(
            f"timetable scheduling rules teacher capacity section periods semester {semester_id or 'all'}"
        )
        if not context_chunks:
            return {
                "constraints": DEFAULT_CONSTRAINTS,
                "source": "default_fallback",
                "retrieved_chunks": [],
            }

        prompt = (
            "You are a scheduling rule parser for a college timetable system. "
            "Given the policy excerpts below, return ONLY a valid JSON object with keys: "
            "max_periods_per_day_per_section (int), max_consecutive_periods_same_teacher_section (int), "
            "max_weekly_teaching_periods (int), max_weekly_substitution_periods (int), "
            "balance_across_days (bool), summary_rules (list of short strings).\n\n"
            "Policy Excerpts:\n" + "\n---\n".join(context_chunks)
        )

        try:
            resp = requests.post(
                self.ollama_url,
                json={"model": self.model_name, "prompt": prompt, "stream": False},
                timeout=8,
            )
            resp.raise_for_status()
            raw_text = resp.json().get("response", "").strip()
            start = raw_text.find("{")
            end = raw_text.rfind("}")
            if start != -1 and end != -1 and end > start:
                parsed = json.loads(raw_text[start : end + 1])
                merged = {**DEFAULT_CONSTRAINTS, **parsed}
                return {
                    "constraints": merged,
                    "source": f"qwen:{self.model_name}",
                    "retrieved_chunks": context_chunks,
                }
        except Exception:
            pass

        return {
            "constraints": DEFAULT_CONSTRAINTS,
            "source": "rag_with_default_fallback",
            "retrieved_chunks": context_chunks,
        }

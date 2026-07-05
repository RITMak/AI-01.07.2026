"""
RAG Evaluation — прогон 10 вопросов, сравнение без RAG vs с RAG.
Использует ту же LLM, что в чате (settings.json).
Требует: embed_server :9090 (запущенный)
"""
import sys
import os
import json
from datetime import datetime

# ── fix Windows cp1251 encoding ──
if sys.stdout.encoding == "cp1251":
    sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from rag_agent import ask_no_rag, ask_with_rag, ask_with_rag_rewrite, ask_with_rag_full, ask_grade

QUESTIONS_FILE = os.path.join(SCRIPT_DIR, "test_questions.json")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)


__all__ = ["load_questions", "grade_answer", "QUESTIONS_FILE", "OUTPUT_DIR"]


def load_questions():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def grade_answer(answer, expected):
    """LLM-ассессор: оценка ответа exact / partial / miss"""
    g = ask_grade(expected, answer)
    if g == "exact":
        return "✅ exact"
    if g == "partial":
        return "🟡 partial"
    return "❌ miss"


def run_eval():
    questions = load_questions()
    s = _load_settings()
    print("=" * 90)
    print(f"  RAG EVALUATION — {s.get('provider','?')} / {s.get('model','?')}")
    print(f"  Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  Questions: {len(questions)}")
    print("=" * 90)
    print()

    results = []

    for q in questions:
        qid = q["id"]
        question = q["question"]
        expected = q["expected"]

        print(f"[{qid}] {question}")
        print(f"      Ожидание: {expected}")

        # --- Без RAG ---
        print("      → Без RAG...", end=" ", flush=True)
        try:
            r1 = ask_no_rag(question)
            resp_no_rag = r1.get("response", "")
        except Exception as e:
            resp_no_rag = f"ERROR: {e}"
        print("OK")

        # --- С RAG (как сейчас) ---
        print("      → RAG...", end=" ", flush=True)
        try:
            r2 = ask_with_rag(question)
            resp_with_rag = r2.get("response", "")
            sources = r2.get("sources", [])
        except Exception as e:
            resp_with_rag = f"ERROR: {e}"
            sources = []
        print("OK")

        # --- RAG + Rewrite ---
        print("      → RAG+Rewrite...", end=" ", flush=True)
        try:
            r3 = ask_with_rag_rewrite(question)
            resp_rewrite = r3.get("response", "")
            rewritten = r3.get("rewritten", "")
        except Exception as e:
            resp_rewrite = f"ERROR: {e}"
            rewritten = ""
        print("OK")

        # --- RAG + Rewrite + Rerank ---
        print("      → RAG+Rewrite+Rerank...", end=" ", flush=True)
        try:
            r4 = ask_with_rag_full(question)
            resp_full = r4.get("response", "")
            rewritten_full = r4.get("rewritten", "")
        except Exception as e:
            resp_full = f"ERROR: {e}"
            rewritten_full = ""
        print("OK")

        grade_no = grade_answer(resp_no_rag, expected)
        grade_with = grade_answer(resp_with_rag, expected)
        grade_rewrite = grade_answer(resp_rewrite, expected)
        grade_full = grade_answer(resp_full, expected)

        results.append({
            "id": qid,
            "question": question,
            "expected": expected,
            "no_rag": resp_no_rag,
            "no_rag_grade": grade_no,
            "with_rag": resp_with_rag,
            "with_rag_grade": grade_with,
            "with_rag_rewrite": resp_rewrite,
            "with_rag_rewrite_grade": grade_rewrite,
            "with_rag_rewrite_rewritten": rewritten,
            "with_rag_full": resp_full,
            "with_rag_full_grade": grade_full,
            "with_rag_full_rewritten": rewritten_full,
            "sources": sources,
        })

        print(f"      📛 Без RAG:           {grade_no}")
        print(f"      📚 RAG:               {grade_with}")
        print(f"      🔄 RAG+Rewrite:       {grade_rewrite}" + (f"  (rewritten: {rewritten})" if rewritten else ""))
        print(f"      🎯 RAG+Rewrite+Rerank: {grade_full}" + (f"  (rewritten: {rewritten_full})" if rewritten_full else ""))
        print()

    # ── итоговая таблица (4 колонки) ──
    print("=" * 130)
    print("  ТАБЛИЦА СРАВНЕНИЯ (4 режима)")
    print("=" * 130)
    header = f"{'#':>2} | {'Вопрос':<35} | {'Ожидание':<25} | {'Без RAG':<10} | {'RAG':<10} | {'Rewrite':<10} | {'Full':<10}"
    print(header)
    print("-" * 130)
    for r in results:
        q_short = r["question"][:33] + ".." if len(r["question"]) > 35 else r["question"]
        e_short = r["expected"][:23] + ".." if len(r["expected"]) > 25 else r["expected"]
        print(f"{r['id']:>2} | {q_short:<35} | {e_short:<25} | {r['no_rag_grade']:<10} | {r['with_rag_grade']:<10} | {r['with_rag_rewrite_grade']:<10} | {r['with_rag_full_grade']:<10}")

    # ── статистика ──
    print()
    exact_no = sum(1 for r in results if r["no_rag_grade"] == "✅ exact")
    partial_no = sum(1 for r in results if r["no_rag_grade"] == "🟡 partial")
    miss_no = sum(1 for r in results if r["no_rag_grade"] == "❌ miss")

    exact_with = sum(1 for r in results if r["with_rag_grade"] == "✅ exact")
    partial_with = sum(1 for r in results if r["with_rag_grade"] == "🟡 partial")
    miss_with = sum(1 for r in results if r["with_rag_grade"] == "❌ miss")

    exact_rewrite = sum(1 for r in results if r["with_rag_rewrite_grade"] == "✅ exact")
    partial_rewrite = sum(1 for r in results if r["with_rag_rewrite_grade"] == "🟡 partial")
    miss_rewrite = sum(1 for r in results if r["with_rag_rewrite_grade"] == "❌ miss")

    exact_full = sum(1 for r in results if r["with_rag_full_grade"] == "✅ exact")
    partial_full = sum(1 for r in results if r["with_rag_full_grade"] == "🟡 partial")
    miss_full = sum(1 for r in results if r["with_rag_full_grade"] == "❌ miss")

    print("=" * 130)
    print(f"  ИТОГ:")
    print(f"  Без RAG:          ✅ exact={exact_no:<2}  🟡 partial={partial_no:<2}  ❌ miss={miss_no:<2}")
    print(f"  RAG:              ✅ exact={exact_with:<2}  🟡 partial={partial_with:<2}  ❌ miss={miss_with:<2}")
    print(f"  RAG+Rewrite:      ✅ exact={exact_rewrite:<2}  🟡 partial={partial_rewrite:<2}  ❌ miss={miss_rewrite:<2}")
    print(f"  RAG+Rewrite+Rerank: ✅ exact={exact_full:<2}  🟡 partial={partial_full:<2}  ❌ miss={miss_full:<2}")
    print("=" * 130)

    # ── сохраняем отчёт ──
    report = {
        "date": datetime.now().isoformat(),
        "provider": s.get("provider", "?"),
        "model": s.get("model", "?"),
        "rag_settings": {
            "rewrite": s.get("rag_rewrite", True),
            "rerank": s.get("rag_rerank", True),
            "retrieve_k": s.get("rag_retrieve_k", 20),
            "rerank_k": s.get("rag_rerank_k", 5),
            "threshold": s.get("rag_threshold", 0.5),
        },
        "total": len(questions),
        "stats": {
            "no_rag": {"exact": exact_no, "partial": partial_no, "miss": miss_no},
            "with_rag": {"exact": exact_with, "partial": partial_with, "miss": miss_with},
            "with_rag_rewrite": {"exact": exact_rewrite, "partial": partial_rewrite, "miss": miss_rewrite},
            "with_rag_full": {"exact": exact_full, "partial": partial_full, "miss": miss_full},
        },
        "results": results,
    }

    report_path = os.path.join(OUTPUT_DIR, "rag_comparison.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n  Отчёт сохранён: {report_path}")
    print("=" * 90)


def _load_settings():
    s = {}
    sf = os.path.join(SCRIPT_DIR, "data", "settings.json")
    if os.path.exists(sf):
        with open(sf, "r", encoding="utf-8") as f:
            s = json.load(f)
    return s


if __name__ == "__main__":
    run_eval()
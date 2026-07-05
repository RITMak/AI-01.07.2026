"""
Re-ranker — два инструмента для улучшения результатов поиска:
1. threshold_filter — отсекает чанки с низким similarity score
2. llm_rerank — LLM пересортировывает чанки по релевантности (1 вызов на все)
"""

import json
import sys
import os


def threshold_filter(results: list, threshold: float = 0.5) -> list:
    """
    Отсекает чанки с similarity score ниже порога.

    Args:
        results: список чанков от FAISS (каждый c полем 'score')
        threshold: минимальный score для прохода (0.0-1.0)

    Returns:
        отфильтрованный список
    """
    return [r for r in results if r.get("score", 0) >= threshold]


RERANK_SYSTEM_PROMPT = (
    "Ты — реранкер. Оцени релевантность каждого фрагмента текста "
    "вопросу пользователя. Для каждого фрагмента поставь оценку 0-10, "
    "где 0 = совсем не релевантно, 10 = идеально подходит. "
    "Учитывай название файла-источника: фрагмент из того же файла, "
    "что и тема вопроса, получает бонус. "
    "Верни ТОЛЬКО JSON-массив без пояснений: "
    '[{"idx": 0, "score": N}, {"idx": 1, "score": N}, ...]'
)


def llm_rerank(question: str, results: list) -> list:
    """
    LLM-реранкер: один запрос со всеми чанками, получает оценки,
    сортирует по убыванию.

    Args:
        question: оригинальный вопрос пользователя
        results: список чанков от FAISS

    Returns:
        отсортированный по релевантности список чанков
    """
    if not results:
        return results

    # Собираем фрагменты в один промпт
    fragments = []
    for i, r in enumerate(results):
        text = r.get("text", "")[:500]  # обрезаем до 500 символов на чанк
        src = r.get("source", "?")
        fragments.append(f"Фрагмент {i} [Источник: {src}]: {text}")

    user_prompt = (
        f"Вопрос: {question}\n\n"
        + "\n\n".join(fragments)
    )

    messages = [
        {"role": "system", "content": RERANK_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    # Локальный импорт, чтобы избежать циркулярного
    from rag_agent import _call_llm
    # temperature=0 для детерминизма
    resp = _call_llm(messages, temperature=0)
    if "error" in resp:
        # Fallback: возвращаем как есть
        return results

    reply = (
        resp.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
        .strip()
    )

    # Парсим JSON
    try:
        scores = json.loads(reply)
    except (json.JSONDecodeError, TypeError):
        return results

    if not isinstance(scores, list):
        return results

    # Создаем словарь idx → score
    score_map = {}
    for item in scores:
        idx = item.get("idx")
        score = item.get("score", 0)
        if isinstance(idx, int) and 0 <= idx < len(results):
            score_map[idx] = score

    # Проставляем rerank_score, сортируем
    for i, r in enumerate(results):
        r["rerank_score"] = score_map.get(i, 0)

    results.sort(key=lambda r: r.get("rerank_score", 0), reverse=True)
    return results
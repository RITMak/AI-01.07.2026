"""
Query Rewriter — LLM переписывает пользовательский вопрос
для более эффективного поиска по FAISS.

Зачем: эмбеддер (nomic-embed-text) лучше находит векторы
для ключевых слов, чем для разговорных фраз с местоимениями.

Пример:
  "расскажи про первого" → "первая глава документации проекта"
  "как зовут доктора, который оживляет мертвых?" → "доктор Хирт оживление мертвых Сила Од"
"""

import sys
import os


# Кеш rewrite: {question: rewritten}
# Гарантирует одинаковый rewritten для RAG+Rewrite и RAG+Full
_rewrite_cache = {}


REWRITE_SYSTEM_PROMPT = (
    "Ты — ассистент для поиска по документам. "
    "Дополни запрос пользователя ключевыми словами для поиска. "
    "Сохрани исходный запрос полностью, без изменений. "
    "После него через запятую добавь synonyms и related terms из документов. "
    "Отвечай ТОЛЬКО дополненным текстом, без пояснений."
)


def rewrite_query(question: str) -> str:
    """
    Переписывает пользовательский вопрос для поиска по FAISS.

    Args:
        question: Оригинальный вопрос пользователя

    Returns:
        Переписанный запрос (str). Если LLM упала — оригинальный вопрос.
    """
    if not question or not question.strip():
        return question

    # Если уже переписывали — возвращаем из кеша (без вызова LLM)
    if question in _rewrite_cache:
        return _rewrite_cache[question]

    messages = [
        {"role": "system", "content": REWRITE_SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    # Локальный импорт, чтобы избежать циркулярного (rag_agent → query_rewriter → rag_agent)
    from rag_agent import _call_llm
    # temperature=0 для детерминизма — одинаковый rewrite на одинаковый вопрос
    resp = _call_llm(messages, temperature=0)
    if "error" in resp:
        # Fallback: возвращаем исходный вопрос
        return question

    rewritten = (
        resp.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
        .strip()
    )

    if not rewritten:
        return question

    # Сохраняем в кеш
    _rewrite_cache[question] = rewritten
    return rewritten

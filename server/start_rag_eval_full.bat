@echo off
title RAG Eval (4 режима)
cd /d "%~dp0"
echo ========================================
echo   RAG EVAL — 4 режима: no_rag / rag / rewrite / full
echo   Требуется: embed_server :9090
echo ========================================
py rag_eval.py
pause
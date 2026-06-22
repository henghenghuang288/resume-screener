# Resume Batch Screener

> 🇨🇳 [中文版见下方](#中文说明)

Upload a JD + multiple resumes. The AI scores each resume against the JD in parallel, returning: match score (0–100), highlights, gaps, interview recommendation, and one-line summary. Results sorted by score.

## Key Design

**Genuine concurrency.** Resumes are independent — scoring resume A doesn't depend on resume B's result. Uses `asyncio.gather` so 10 resumes take roughly the same time as 1.

**JD-anchored scoring.** The system prompt explicitly requires scoring based only on what the JD states — not general impressions. Prevents "halo effect" where a well-formatted resume scores higher than a well-matched one.

**Structured output.** Returns highlights and gaps as arrays (not a prose paragraph), so downstream tools or humans can act on specific items without re-parsing.

## Offline Mode

Keyword overlap scoring when no API key is configured — demonstrates the full pipeline structure without token cost.

## Stack

Python · FastAPI · asyncio · DeepSeek/OpenAI-compatible · Docker

## Quick Start

```bash
pip install -r requirements.txt
export DEEPSEEK_API_KEY=sk-xxxx   # optional
uvicorn backend.main:app --reload
```

---

## 中文说明

上传 JD + 多份简历，AI 并发打分，按分数排序，输出匹配度、亮点、缺口、是否推荐面试。

各简历独立无依赖，asyncio.gather 并发处理，多份简历耗时约等于一份。评分严格基于 JD 文本，不凭感觉——防止"印象分"。

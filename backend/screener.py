"""
简历批量筛选助手

场景:HR 手上一份 JD、一堆简历,逐个看太慢。
流程:
  1. 上传 JD(文本)
  2. 上传多份简历(文本,每份独立)
  3. 每份简历独立和 JD 对比,输出:匹配分(0-100)、匹配亮点、不足/缺口、是否推荐面试
  4. 按分数排序,高分排前面

技术亮点:
  - 各简历独立评分,互不依赖 -> asyncio.gather 真正并发,简历多时显著提速
  - 评分标准锁定在 JD 文本本身,不凭感觉打分,防止"印象分"
  - 离线模拟模式:无 key 时用关键词重叠度做简化打分,整条流程能演示
"""

import asyncio
import json
import time
from typing import Any

from .llm_client import call_llm, is_live

SCREENER_SYSTEM = (
    "你是一名专业的招聘筛选助手。用户会给你一份岗位 JD 和一份应聘者简历。"
    "请严格基于 JD 要求对该简历打分,不要凭印象,只看 JD 写了什么、简历里有没有对应的。"
    "只输出一个 JSON 对象(不要 markdown 代码块标记),字段:"
    "score(整数 0-100,综合匹配分), "
    "highlights(数组,2-4 条该候选人与 JD 匹配的亮点), "
    "gaps(数组,2-4 条 JD 要求但简历里缺失或不足的地方), "
    "recommend(布尔值,是否推荐进入面试), "
    "summary(字符串,一句话总结这个候选人适不适合)。"
)


def _offline_score(jd: str, resume: str) -> dict:
    """离线模拟:用关键词重叠做简化打分,无 key 时让流程能演示。"""
    import re
    jd_words = set(re.findall(r'[\w]+', jd.lower()))
    res_words = set(re.findall(r'[\w]+', resume.lower()))
    overlap = len(jd_words & res_words)
    base = min(40 + overlap * 2, 85)
    return {
        "score": base,
        "highlights": ["简历与 JD 存在关键词重叠(离线规则初判)", "具体匹配度需开启智能模式查看"],
        "gaps": ["离线模式无法做语义层面的匹配分析", "建议配置 API Key 获得准确评分"],
        "recommend": base >= 60,
        "summary": f"关键词重叠初判得分 {base}/100,开启智能模式后可获得精确分析。",
        "_offline": True,
    }


async def _score_one(idx: int, name: str, resume: str, jd: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    if not is_live():
        result = _offline_score(jd, resume)
        return {"index": idx, "name": name, "resume": resume, **result, "latency_ms": 0, "usage": None}

    user_prompt = f"【岗位 JD】\n{jd}\n\n【应聘者简历】\n{resume}"
    res = await call_llm(SCREENER_SYSTEM, user_prompt, max_tokens=800)
    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    cleaned = res["text"].replace("```json", "").replace("```", "").strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        parsed = {"score": 50, "highlights": [], "gaps": ["模型输出解析失败,建议人工复核"],
                  "recommend": False, "summary": "解析失败,请人工复核"}
    return {"index": idx, "name": name, "resume": resume, **parsed,
            "latency_ms": latency_ms, "usage": res["usage"]}


async def screen_resumes(jd: str, resumes: list[dict]) -> dict[str, Any]:
    """
    resumes: [{"name": "候选人姓名", "text": "简历内容"}, ...]
    各简历互相独立,用 asyncio.gather 并发评分。
    """
    t0 = time.perf_counter()
    tasks = [_score_one(i + 1, r["name"], r["text"], jd) for i, r in enumerate(resumes)]
    results = await asyncio.gather(*tasks)

    # 按分数降序排列
    results_sorted = sorted(results, key=lambda x: x.get("score", 0), reverse=True)

    total_tokens = sum(
        (r["usage"]["total_tokens"] or 0)
        for r in results if r.get("usage") and r["usage"].get("total_tokens")
    )
    recommended = sum(1 for r in results if r.get("recommend"))

    return {
        "mode": "offline_simulation" if not is_live() else "live",
        "jd_length": len(jd),
        "total_resumes": len(resumes),
        "recommended_count": recommended,
        "results": results_sorted,
        "total_latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        "total_tokens": total_tokens or None,
    }

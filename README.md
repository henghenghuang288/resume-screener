# 简历批量筛选助手

上传一份 JD + 多份简历,AI 逐份打分说明匹配度,按分数排序,高分排前。

## 核心设计

- **并发筛选**:各简历互相独立,用 `asyncio.gather` 并发评分,10 份简历的耗时约等于 1 份的耗时
- **基于 JD 打分**:评分标准锁定在 JD 文本本身,不凭感觉,只看 JD 写了什么、简历里有没有对应的
- **结构化输出**:每份简历给出匹配分(0-100)、亮点、缺口、是否推荐面试、一句话总结
- **离线降级**:无 key 时用关键词重叠度做简化打分,整条流程可演示

## 与其他三个项目的关系

| 项目 | 形态 |
|------|------|
| doc-qa-agent | 问答型:基于文档精确回答 |
| ecom-agent-crew | 协作型:多角色接力生成 |
| contract-review-agent | 审查型:逐条标记风险 |
| resume-screener(本项目) | 评估型:批量对比打分 |

## 运行

```bash
pip install -r requirements.txt
export DEEPSEEK_API_KEY=sk-xxxx  # 可选
uvicorn backend.main:app --reload
```

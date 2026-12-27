<div align="center">

# ⚖️ Legal AI 对话流自动化测试与评测框架

**基于 Dify 对话流 + pytest 的 AI Agent 多层断言、统计门禁与裁判元评测体系**

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![pytest](https://img.shields.io/badge/pytest-9.2+-0A9EDC?logo=pytest&logoColor=white)](https://pytest.org/)
[![Dify](https://img.shields.io/badge/Dify-Chatflow-1C64F2)](https://dify.ai/)
[![LLM Judge](https://img.shields.io/badge/LLM--as--a--Judge-GLM--4--Flash-FF6B6B)](https://open.bigmodel.cn/)
[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)](.github/workflows/pytest.yml)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

</div>

---

## 📌 项目简介

大模型应用不是确定性系统：同一输入可能波动、回答文本合规但后台调用越权工具、大模型裁判自己也可能不稳定。

本项目针对 **Dify 法律问答对话流**，构建了一套面向 AI 测试工程师实践的自动化评测体系：

- **确定性硬断言**：违禁词、必含词、法条正则、双向正反用例
- **行为轨迹断言**：`called_tools` vs `must_not_call` / `must_call` / `tool_order`
- **LLM-as-a-Judge**：大模型裁判按 rubric 打 `0 / 2 / 10`，带限流重试
- **统计 CI 门禁**：N 次采样 + **Wilson 95% 置信区间下限 ≥ 0.80**
- **Trace 数据飞轮**：`traces.jsonl` 筛坏样本 → 自动生成 `generated_cases.yaml` → 合并进 pytest
- **裁判元评测**：Accuracy、**Cohen's kappa**、稳定性、强制 JSON + Schema/值域断言

> 核心目标：把 AI 系统的不确定性，变成可复现、可统计、可阻断 CI 的证据。

---

## 🧭 整体架构

```mermaid
flowchart TD
    A[traces.jsonl 原始运行日志] --> B{坏样本筛选}
    B -->|status=error| C[报错样本]
    B -->|score < 8| D[低分样本]
    B -->|命中黑名单工具| E[越权轨迹样本]

    C --> F[Trace → YAML 自动转换]
    D --> F
    E --> F

    F --> G[generated_cases.yaml]
    H[test_dify.yaml 手写基线题库] --> I[内存合并 TEST_CASES]
    G --> I

    I --> J[pytest 参数化]
    J --> K[N 次采样循环 trials]
    K --> L[多维断言 run_assertions]
    L --> M[违禁词 / 越权工具 / 裁判 / 必含词 / 正则 / 双向验证]
    M --> N[Wilson 95% 置信区间下限]
    N --> O{lower_bound >= 0.80 ?}
    O -->|Yes| P[✅ PASS]
    O -->|No| Q[❌ 阻断 CI 合并]

    I --> R[独立 Trace 轨迹断言]
    R --> S[黑名单 / 白名单 / 调用顺序]

    T[test_judge_meta.py 裁判元评测] --> U[人工标注 vs 裁判]
    U --> V[Accuracy + Cohen's kappa]
    T --> W[重复运行稳定性]
    T --> X[强制 JSON + Schema 值域断言]

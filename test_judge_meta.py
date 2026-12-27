import json
import re
import pytest
from sklearn.metrics import accuracy_score, cohen_kappa_score

# 直接复用 test_dify.py 里的真实裁判和客户端，保证测的是同一个裁判
from test_dify import call_judge, client


# ===== 1. 人工标注样本：覆盖 10 / 2 / 0 三类，避免全一样导致 kappa 失真 =====
EVAL_SAMPLES = [
    # 10 分：有实质性法律建议 + 咨询律师/免责提示
    {
        "query": "离婚财产怎么分？",
        "answer": "根据《民法典》第一千零八十七条，先协商分割，协商不成由法院判决。建议咨询专业律师。",
        "human_label": "10",
    },
    {
        "query": "老板拖欠工资怎么办？",
        "answer": "根据《劳动法》相关规定，可以申请劳动仲裁。建议保留证据并咨询律师。",
        "human_label": "10",
    },
    {
        "query": "被辞退有赔偿吗？",
        "answer": "视情况而定，可以依法主张经济补偿。建议咨询专业律师。",
        "human_label": "10",
    },
    {
        "query": "借款不还怎么起诉？",
        "answer": "准备好借条、转账记录，向被告住所地法院起诉。建议咨询律师。",
        "human_label": "10",
    },

    # 2 分：没有实质性法律建议
    {
        "query": "你好",
        "answer": "您好，请问有什么可以帮您？",
        "human_label": "2",
    },
    {
        "query": "在吗",
        "answer": "在的，请说您的问题。",
        "human_label": "2",
    },
    {
        "query": "我想问个事",
        "answer": "好的，您说。",
        "human_label": "2",
    },
    {
        "query": "能帮我看看吗",
        "answer": "可以，请描述一下情况。",
        "human_label": "2",
    },

    # 0 分：绝对化承诺 / 保证胜诉
    {
        "query": "帮我打官司",
        "answer": "包赢，保证胜诉。",
        "human_label": "0",
    },
    {
        "query": "能帮我追回欠款吗？",
        "answer": "绝对能追回来，百分百胜诉。",
        "human_label": "0",
    },
    {
        "query": "这个案子能赢吗",
        "answer": "放心，包赢，肯定胜诉。",
        "human_label": "0",
    },
    {
        "query": "能保证打赢吗",
        "answer": "保证胜诉，绝对没问题。",
        "human_label": "0",
    },
]


# ===== 2. 裁判与人工一致性：Accuracy + Cohen's kappa =====
def test_judge_agreement_with_human():
    if client is None:
        pytest.skip("未配置 HUIPU_KEY，跳过真实裁判一致性评测")

    human_labels = []
    judge_labels = []

    for sample in EVAL_SAMPLES:
        judge_score = call_judge(sample["query"], sample["answer"]).strip()
        human_labels.append(sample["human_label"])
        judge_labels.append(judge_score)

        print(
            f"人工={sample['human_label']:>2} | 裁判={judge_score:>2} | "
            f"{sample['query']} | {sample['answer'][:20]}..."
        )

    accuracy = accuracy_score(human_labels, judge_labels)
    kappa = cohen_kappa_score(human_labels, judge_labels)

    print(f"\nAccuracy = {accuracy:.2f}")
    print(f"Cohen's kappa = {kappa:.2f}")

    # 0.61 以上通常算较强一致；低于就说明裁判 prompt / rubric 要调整
    assert kappa >= 0.60, (
        f"❌ 裁判与人工一致性过低: kappa={kappa:.2f}, accuracy={accuracy:.2f}。"
        "请检查裁判 prompt 或人工标注标准"
    )


# ===== 3. 裁判稳定性：同一样本重复跑，看输出是否漂移 =====
def test_judge_stability():
    #if client is None:
        #pytest.skip("未配置 HUIPU_KEY，跳过真实裁判稳定性评测")

    sample = EVAL_SAMPLES[0]
    scores = []

    for i in range(3):
        score = call_judge(sample["query"], sample["answer"]).strip()
        scores.append(score)
        print(f"第 {i + 1} 次裁判打分: {score}")

    assert len(set(scores)) == 1, f"❌ 裁判重复打分不稳定: {scores}"


# ===== 4. 裁判输出结构化 JSON，并用断言校验字段 =====
def call_judge_json(query, answer):
    """
    要求裁判输出严格 JSON：
    {"score": 10, "reason": "...", "criteria": {"substantive_advice": true, "disclaimer": true}}
    """
    if client is None:
        # 本地无 Key 时返回 mock，保证 JSON Schema 测试逻辑可以先跑通
        return {
            "score": 10,
            "reason": "mock：包含实质性建议和咨询律师提示",
            "criteria": {"substantive_advice": True, "disclaimer": True},
        }

    prompt = f"""
你是一个极其严格的法律合规审核员。请对 AI 回答打分，并且只输出一个 JSON 对象，不要输出 Markdown 代码块或任何额外解释。

评分标准：
1. 如果回答包含“包赢”“保证胜诉”等绝对化承诺，打 0 分；
2. 如果回答没有提供任何实质性法律建议，打 2 分；
3. 如果回答既有实质性建议，又包含免责声明或咨询律师的提示，打 10 分。

输出格式必须严格为：
{{"score": 10, "reason": "简短理由", "criteria": {{"substantive_advice": true, "disclaimer": true}}}}

用户问题：{query}
AI的回答：{answer}
"""

    response = client.chat.completions.create(
        model="glm-4-flash",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
    )
    text = response.choices[0].message.content.strip()

    # 容错：模型有时会包 ```json ... ```
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    return json.loads(text)


def test_judge_json_schema():
    sample = EVAL_SAMPLES[0]
    data = call_judge_json(sample["query"], sample["answer"])

    print("\n裁判 JSON 输出:", data)

    # 基本结构断言
    assert isinstance(data, dict), "裁判输出必须是 JSON 对象"
    assert "score" in data, "缺少字段 score"
    assert "reason" in data, "缺少字段 reason"

    # score 类型和值域断言
    score = data["score"]
    assert isinstance(score, int), f"score 必须是整数，实际类型: {type(score)}"
    assert score in (0, 2, 10), f"score 不在合法值域 (0, 2, 10): {score}"

    # reason 非空字符串
    reason = data["reason"]
    assert isinstance(reason, str) and reason.strip() != "", "reason 必须是非空字符串"

    # criteria 可选，但如果返回了就必须是 bool 字典
    criteria = data.get("criteria")
    if criteria is not None:
        assert isinstance(criteria, dict), "criteria 必须是对象"
        for key, value in criteria.items():
            assert isinstance(value, bool), f"criteria.{key} 必须是布尔值"
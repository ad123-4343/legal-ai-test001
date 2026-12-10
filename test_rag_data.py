import requests
import json
import urllib3

# 忽略 https 证书报警（有些环境需要）
urllib3.disable_warnings()

# ================= 1. 配置区 =================
API_URL = "http://192.168.255.137/v1/chat-messages"
API_KEY = "app-o8loXLV7rVXj2bKbcMiqB1IJ"


def get_rag_data(query):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "inputs": {},
        "query": query,
        "response_mode": "blocking",
        "user": "rag_tester_001"
    }

    print(f"正在向 Dify 发送问题: {query} ...")
    # 加上 verify=False 防止本地代理导致 SSL 报错
    response = requests.post(API_URL, headers=headers, json=payload, verify=False, timeout=30)

    # 检查请求是否成功
    if response.status_code != 200:
        print(f"❌ 请求失败，状态码: {response.status_code}")
        print(f"报错信息: {response.text}")
        return None, None, None

    data = response.json()

    # 1. 拿到 AI 的最终回答
    answer = data.get("answer", "")

    # 2. 拿到 AI 检索到的参考资料（RAG的核心！）
    contexts = []
    if "metadata" in data and "retriever_resources" in data["metadata"]:
        for item in data["metadata"]["retriever_resources"]:
            # 把每一段检索到的原文提出来
            contexts.append(item.get("content", ""))

    return query, answer, contexts


if __name__ == "__main__":
    # 3. 提问：必须问一个你上传的《劳动法》文档里绝对有标准答案的问题！
    my_query = "劳动合同法规定试用期最长多久？"

    q, a, c = get_rag_data(my_query)

    if q:
        print("\n================ 抓取结果 ================")
        print(f"【测试问题】: {q}")
        print(f"\n【AI 回答】:\n{a}")

        print(f"\n【检索到的上下文】(共 {len(c)} 段):")
        if len(c) == 0:
            print("⚠️ 警告：没有抓取到上下文！请去 Dify 的【功能】面板，打开【引用和归属】开关，然后重新发布应用。")
        else:
            for i, context in enumerate(c):
                # 只打印前100个字，防止刷屏
                clean_context = context.replace('\n', ' ')
                print(f" - 段落 {i + 1}: {clean_context[:100]}...")
        print("==========================================\n")
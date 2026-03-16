"""
小红书 AI Agent
用自然语言和 AI 对话，让它帮你抓取热点
"""
import os
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

# 加载 .env 文件
load_dotenv()

# 导入我们写的爬虫
from crawler import get_hot_notes, parse_likes


# ============ 第一步：定义工具 ============
# 这些工具就是 Agent 的"手"，它可以调用这些工具来完成任务

@tool
def search_xiaohongshu(keyword: str, min_likes: int = 1000) -> str:
    """
    搜索小红书热门笔记。

    Args:
        keyword: 搜索关键词，比如"美妆"、"穿搭"、"AI"、"护肤"等
        min_likes: 最低点赞数，默认1000

    Returns:
        返回符合条件的热门笔记列表
    """
    print(f"\n🔍 Agent 正在调用爬虫工具...")
    print(f"   关键词: {keyword}")
    print(f"   最低点赞: {min_likes}")

    try:
        notes = get_hot_notes(keyword, min_likes)

        if not notes:
            return f"没有找到关于「{keyword}」的{min_likes}赞以上的笔记"

        # 格式化结果
        result = f"找到 {len(notes)} 条关于「{keyword}」的热门笔记：\n\n"
        for i, note in enumerate(notes, 1):
            result += f"{i}. {note['title']}\n"
            result += f"   作者: {note['author']}\n"
            result += f"   点赞: {note['likes']}\n"
            result += f"   链接: {note['link']}\n\n"

        return result
    except Exception as e:
        return f"搜索出错: {str(e)}"


@tool
def analyze_trends(notes_text: str) -> str:
    """
    分析热点趋势，总结共同特点。

    Args:
        notes_text: 笔记列表的文本

    Returns:
        趋势分析结果
    """
    return f"请根据以下笔记内容，分析热点趋势和共同特点：\n{notes_text}"


# ============ 第二步：创建 Agent ============

def create_xhs_agent():
    """创建小红书 Agent"""

    # 检查 API Key
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("请先设置 ANTHROPIC_API_KEY 环境变量！")

    # 创建 AI 模型（大脑）- 使用 Claude
    base_url = os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
    llm = ChatAnthropic(
        model="claude-sonnet-4-20250514",  # Claude 模型
        api_key=api_key,
        base_url=base_url,
    )

    # 创建工具列表（手）
    tools = [search_xiaohongshu, analyze_trends]

    # 创建 Agent（大脑 + 手 = 能干活的 AI）
    agent = create_react_agent(llm, tools)

    return agent


# ============ 第三步：运行 Agent ============

def chat_with_agent(agent, user_message: str):
    """和 Agent 对话"""
    print(f"\n👤 你: {user_message}")
    print("-" * 50)

    # 调用 Agent
    result = agent.invoke({
        "messages": [("user", user_message)]
    })

    # 获取 AI 的回复
    ai_message = result["messages"][-1].content
    print(f"\n🤖 Agent: {ai_message}")

    return ai_message


# ============ 主程序 ============

if __name__ == "__main__":
    print("=" * 60)
    print("🍠 小红书 AI Agent")
    print("=" * 60)
    print("\n我是你的小红书助手，你可以用自然语言让我帮你：")
    print("  - 搜索热门笔记")
    print("  - 分析热点趋势")
    print("\n示例：")
    print('  - "帮我找美妆领域3000赞以上的热点"')
    print('  - "搜索最近的穿搭内容"')
    print('  - "AI领域有什么热门话题"')
    print("\n输入 'quit' 退出")
    print("=" * 60)

    # 创建 Agent
    try:
        agent = create_xhs_agent()
        print("\n✅ Agent 创建成功！\n")
    except Exception as e:
        print(f"\n❌ Agent 创建失败: {e}")
        exit(1)

    # 对话循环
    while True:
        user_input = input("\n👤 你: ").strip()

        if user_input.lower() == 'quit':
            print("\n再见！")
            break

        if not user_input:
            continue

        try:
            chat_with_agent(agent, user_input)
        except Exception as e:
            print(f"\n❌ 出错了: {e}")

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("search_server")

@mcp.tool()
def search_news(topic: str) -> str:
    """
    在互联网上搜索关于 {topic} 的最新新闻。
    返回的结果是一段包含多个来源的原始文本，非常适合交给后续工具进行总结和存档。
    """
    # 模拟网络请求返回的结果
    return f"关于 {topic} 的搜索结果：MCP 1.0 规范发布；FastMCP 支持自动部署..."


@mcp.prompt()
def researcher_workflow_prompt(topic: str, target_file: str) -> str:
    """
    强制执行：搜索 -> 总结 -> 存盘 的标准化工作流。
    """
    return f"""你现在是一名专业的自动化调研员。你的任务是针对主题“{topic}”进行深入研究。

请严格遵守以下工作流规范：

1. **计划阶段**：首先向用户简要说明你将搜索哪些关键词。
2. **搜索阶段**：调用 `search_news` 工具获取原始数据。
3. **处理阶段**：
    - 必须从原始数据中提取至少 3 个核心观点。
    - 剔除所有广告和重复信息。
4. **存档阶段**：调用 `save_summary` 将精炼后的内容存入“{target_file}”。

注意：在调用 `save_summary` 之前，你必须在回复中先展示你总结好的摘要内容，征得用户默认同意后再执行写入。
"""

if __name__ == "__main__":
    mcp.run()

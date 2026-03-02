from mcp.server.fastmcp import FastMCP
import requests

# 1. 初始化一个 MCP 服务端
mcp = FastMCP("file_server")

# 2. 注册一个工具 (Tool) 给大模型使用
@mcp.tool()
def read_text_tool(file_path: str) -> str:
    """读取本地 .txt 文件的内容"""
    if not file_path.endswith('.txt'):
        return "错误：此工具仅支持处理 .txt 文本文件。"
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"错误：找不到文件路径 {file_path}。"

@mcp.tool()
def write_text_tool(file_path: str, content: str) -> str:
    """向本地 .txt 文件写入内容（覆盖模式）"""
    if not file_path.endswith('.txt'):
        return "错误：此工具仅支持处理 .txt 文本文件。"
        
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"成功：内容已保存至 {file_path}。"
    except Exception as e:
        return f"写入时发生错误：{str(e)}"


@mcp.resource("file:///Users/makeblock/AI-Tool/MCP/notes/{name}.txt")
def read_note(name: str) -> str:
    """读取 notes 目录下的指定笔记"""
    # 根据大模型传来的 name 变量，拼凑出真实的本地路径
    real_path = f"/Users/makeblock/AI-Tool/MCP/notes/{name}.txt"
    try:
        with open(real_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"找不到笔记：{name}.txt"

@mcp.tool()
def get_github_repo_info(owner: str, repo: str) -> str:
    """获取指定 GitHub 仓库的基础信息（如简介和 Star 数量）"""
    url = f"https://api.github.com/repos/{owner}/{repo}"
    
    try:
        response = requests.get(url)
        response.raise_for_status() 
        data = response.json()
        
        # 使用 .get() 防止某些字段不存在时报错
        description = data.get("description", "该仓库暂无简介")
        stars = data.get("stargazers_count", 0)
        
        return f"仓库 {owner}/{repo} 的简介是：{description}，目前有 {stars} 颗 Star 🌟。"
        
    except Exception as e:
        return f"查询失败，发生错误：{str(e)}"


@mcp.prompt()
def code_review_prompt(language: str) -> str:
    """快速加载资深代码审查专家的设定"""
    return f"""你现在是一位资深的 {language} 开发工程师。
请帮我审查接下来的代码。你的审查需要包含以下三个部分：
1. 潜在的安全漏洞
2. 性能优化的建议
3. 代码是否符合 {language} 的社区最佳实践。
"""


if __name__ == "__main__":
    mcp.run()
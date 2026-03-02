import subprocess
import json
import re
from typing import Optional
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("git_search_server")


# ============================================================
# 通用工具函数
# ============================================================

def _run_git(args: list[str], cwd: str) -> subprocess.CompletedProcess:
    """执行 git 命令并返回结果。"""
    return subprocess.run(
        ["git"] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _safe_json_value(text: str) -> str:
    """转义 commit message 中可能破坏 JSON 的特殊字符。"""
    return (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )


def _parse_log_output(stdout: str) -> list[dict]:
    """
    解析 git log 的自定义格式输出（每行一个 JSON）。
    使用 record-separator 分隔以安全处理多行 commit message。
    """
    if not stdout or not stdout.strip():
        return []
    records = stdout.strip().split("\x1e")
    commits = []
    for record in records:
        record = record.strip()
        if not record:
            continue
        try:
            commits.append(json.loads(record))
        except json.JSONDecodeError:
            # 如果 JSON 解析失败，尝试提取基本信息
            continue
    return commits


# 统一的 log format，使用 record-separator (\x1e) 分隔记录
_LOG_FORMAT = '%x1e{"commit_hash":"%H","author":"%an","date":"%ad","message":"%s"}'
_LOG_FORMAT_WITH_FILES = '%x1e{"commit_hash":"%H","author":"%an","date":"%ad","message":"%s","files":""}'


def _error(msg: str) -> str:
    return json.dumps({"status": "error", "message": msg}, ensure_ascii=False)


def _success(data, message: str = "") -> str:
    result = {"status": "success", "data": data}
    if message:
        result["message"] = message
    return json.dumps(result, ensure_ascii=False)


# ============================================================
# 工具 1: search_git_commits（增强版）
# ============================================================

@mcp.tool()
def search_git_commits(
    repo_path: str,
    search_query: str = "",
    max_count: int = 5,
    author: Optional[str] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
    path: Optional[str] = None,
) -> str:
    """
    在指定 Git 仓库中按 commit message 关键词检索提交历史。
    支持按作者、时间范围和文件路径过滤。

    参数:
        repo_path: Git 仓库的绝对路径
        search_query: 搜索关键词（匹配 commit message），留空则返回最近提交
        max_count: 返回的最大提交数量 (默认 5, 最大 20)
        author: 按作者过滤
        since: 起始日期，如 "2024-01-01" 或 "2 weeks ago"
        until: 截止日期，如 "2024-12-31" 或 "yesterday"
        path: 限定在某个文件或目录路径下的提交
    """
    max_count = min(max_count, 20)
    args = [
        "log",
        "-n", str(max_count),
        f"--pretty=format:{_LOG_FORMAT}",
        "--date=iso",
    ]
    if search_query:
        args.append(f"--grep={search_query}")
        args.append("-i")  # 不区分大小写
    if author:
        args.append(f"--author={author}")
    if since:
        args.append(f"--since={since}")
    if until:
        args.append(f"--until={until}")
    if path:
        args.append("--")
        args.append(path)

    try:
        result = _run_git(args, repo_path)
        if result.returncode != 0:
            return _error(f"Git 命令执行失败: {result.stderr.strip()}")
        commits = _parse_log_output(result.stdout)
        if not commits:
            return _success([], "未找到匹配的提交")
        return _success(commits)
    except subprocess.TimeoutExpired:
        return _error("Git 命令执行超时")
    except Exception as e:
        return _error(f"发生内部错误: {str(e)}")


# ============================================================
# 工具 2: search_code_changes (Pickaxe Search)
# ============================================================

@mcp.tool()
def search_code_changes(
    repo_path: str,
    keyword: str,
    max_count: int = 5,
    author: Optional[str] = None,
    file_path: Optional[str] = None,
) -> str:
    """
    搜索引入或删除了指定代码关键词的提交 (Pickaxe Search)。
    适用场景: "哪个提交添加了这个函数", "这行代码是什么时候被删除的"。

    参数:
        repo_path: Git 仓库的绝对路径
        keyword: 要搜索的代码关键词（精确匹配）
        max_count: 返回的最大提交数量 (默认 5, 最大 20)
        author: 按作者过滤
        file_path: 限定在某个文件中搜索
    """
    max_count = min(max_count, 20)
    args = [
        "log",
        "-n", str(max_count),
        f"--pretty=format:{_LOG_FORMAT}",
        "--date=iso",
        f"-S{keyword}",
    ]
    if author:
        args.append(f"--author={author}")
    if file_path:
        args.append("--")
        args.append(file_path)

    try:
        result = _run_git(args, repo_path)
        if result.returncode != 0:
            return _error(f"Git 命令执行失败: {result.stderr.strip()}")
        commits = _parse_log_output(result.stdout)
        if not commits:
            return _success([], f'未找到引入或删除 "{keyword}" 的提交')
        return _success(commits, f'找到 {len(commits)} 个引入或删除 "{keyword}" 的提交')
    except subprocess.TimeoutExpired:
        return _error("Git 命令执行超时")
    except Exception as e:
        return _error(f"发生内部错误: {str(e)}")


# ============================================================
# 工具 3: search_code_by_regex
# ============================================================

@mcp.tool()
def search_code_by_regex(
    repo_path: str,
    pattern: str,
    max_count: int = 5,
    file_path: Optional[str] = None,
) -> str:
    """
    使用正则表达式搜索代码变更。
    适用场景: 模糊匹配方法签名、查找特定代码模式的变动。
    与 search_code_changes 的区别: 此工具匹配 diff 中任意行, -S 只匹配出现次数变化。

    参数:
        repo_path: Git 仓库的绝对路径
        pattern: 正则表达式（匹配 diff 内容）
        max_count: 返回的最大提交数量 (默认 5, 最大 20)
        file_path: 限定在某个文件中搜索
    """
    max_count = min(max_count, 20)
    args = [
        "log",
        "-n", str(max_count),
        f"--pretty=format:{_LOG_FORMAT}",
        "--date=iso",
        f"-G{pattern}",
    ]
    if file_path:
        args.append("--")
        args.append(file_path)

    try:
        result = _run_git(args, repo_path)
        if result.returncode != 0:
            return _error(f"Git 命令执行失败: {result.stderr.strip()}")
        commits = _parse_log_output(result.stdout)
        if not commits:
            return _success([], f'未找到匹配正则 "{pattern}" 的代码变更')
        return _success(commits, f'找到 {len(commits)} 个匹配正则 "{pattern}" 的提交')
    except subprocess.TimeoutExpired:
        return _error("Git 命令执行超时")
    except Exception as e:
        return _error(f"发生内部错误: {str(e)}")


# ============================================================
# 工具 4: trace_symbol_history（核心功能）
# ============================================================

@mcp.tool()
def trace_symbol_history(
    repo_path: str,
    symbol: str,
    file_path: Optional[str] = None,
    max_count: int = 5,
    show_diff: bool = True,
) -> str:
    """
    追踪某个变量、方法或类的完整修改历史，可显示每次变更的具体 diff。
    这是定位 "这个方法何时被修改过"、"这个变量的值变化历程" 的最佳工具。

    参数:
        repo_path: Git 仓库的绝对路径
        symbol: 要追踪的变量名、方法名或类名
        file_path: 限定在某个文件中追踪（强烈建议提供，能大幅提升精度）
        max_count: 返回的最大提交数量 (默认 5, 最大 20)
        show_diff: 是否返回具体的 diff 变更内容 (默认 True)
    """
    max_count = min(max_count, 20)

    # 策略 1: 如果提供了 file_path，尝试 git log -L 精确追踪函数
    if file_path and not show_diff:
        # -L :symbol:file 只在能识别函数定义时有效
        args = [
            "log",
            "-n", str(max_count),
            f"--pretty=format:{_LOG_FORMAT}",
            "--date=iso",
            "--no-patch",
            f"-L:{symbol}:{file_path}",
        ]
        try:
            result = _run_git(args, repo_path)
            if result.returncode == 0 and result.stdout.strip():
                commits = _parse_log_output(result.stdout)
                if commits:
                    return _success(commits, f'通过 -L 精确追踪到 "{symbol}" 在 {file_path} 中的 {len(commits)} 次变更')
        except Exception:
            pass  # fallback 到策略 2

    # 策略 2: 使用 -S + -p 搜索并提取 diff
    args = [
        "log",
        "-n", str(max_count),
        "--date=iso",
        f"-S{symbol}",
    ]
    if show_diff:
        args.append("-p")
    args.append(f"--pretty=format:{_LOG_FORMAT}")
    if file_path:
        args.append("--")
        args.append(file_path)

    try:
        result = _run_git(args, repo_path)
        if result.returncode != 0:
            return _error(f"Git 命令执行失败: {result.stderr.strip()}")

        if not result.stdout.strip():
            # 策略 3: -S 没找到，尝试 -G 正则匹配
            args_fallback = [
                "log",
                "-n", str(max_count),
                "--date=iso",
                f"-G{re.escape(symbol)}",
                f"--pretty=format:{_LOG_FORMAT}",
            ]
            if file_path:
                args_fallback.append("--")
                args_fallback.append(file_path)
            result = _run_git(args_fallback, repo_path)
            if result.returncode != 0:
                return _error(f"Git 命令执行失败: {result.stderr.strip()}")

        if not result.stdout.strip():
            return _success([], f'未找到 "{symbol}" 的修改历史')

        if show_diff:
            return _parse_diff_output(result.stdout, symbol)
        else:
            commits = _parse_log_output(result.stdout)
            return _success(commits, f'找到 {len(commits)} 个涉及 "{symbol}" 的提交')

    except subprocess.TimeoutExpired:
        return _error("Git 命令执行超时")
    except Exception as e:
        return _error(f"发生内部错误: {str(e)}")


def _parse_diff_output(stdout: str, symbol: str) -> str:
    """
    从带有 -p (patch) 的 git log 输出中，提取每个 commit 及其相关 diff。
    只保留与 symbol 相关的变更行，避免输出过大。
    """
    commits = []
    # 按 record-separator 分隔每个 commit 块
    blocks = stdout.split("\x1e")
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        # 尝试提取 JSON 头部
        json_end = block.find("}")
        if json_end == -1:
            continue
        json_str = block[: json_end + 1]
        try:
            commit_info = json.loads(json_str)
        except json.JSONDecodeError:
            continue

        # 提取 diff 中与 symbol 相关的行
        diff_section = block[json_end + 1:]
        relevant_lines = []
        current_file = ""
        for line in diff_section.split("\n"):
            if line.startswith("diff --git"):
                current_file = line.split(" b/")[-1] if " b/" in line else ""
            elif line.startswith("@@"):
                relevant_lines.append(f"\n--- {current_file} {line}")
            elif (line.startswith("+") or line.startswith("-")) and not line.startswith("+++") and not line.startswith("---"):
                if symbol.lower() in line.lower():
                    relevant_lines.append(line)

        commit_info["diff_summary"] = "\n".join(relevant_lines[:30])  # 限制行数
        commits.append(commit_info)

    if not commits:
        return _success([], f'未找到 "{symbol}" 的相关 diff')
    return _success(commits, f'找到 {len(commits)} 个涉及 "{symbol}" 的变更，已附带 diff 摘要')


# ============================================================
# 工具 5: search_file_history
# ============================================================

@mcp.tool()
def search_file_history(
    repo_path: str,
    file_path: str,
    max_count: int = 10,
    follow_renames: bool = True,
    show_stats: bool = True,
) -> str:
    """
    查看某个文件的完整提交历史，支持追踪文件重命名。

    参数:
        repo_path: Git 仓库的绝对路径
        file_path: 文件的相对路径（相对于仓库根目录）
        max_count: 返回的最大提交数量 (默认 10, 最大 20)
        follow_renames: 是否追踪文件重命名历史 (默认 True)
        show_stats: 是否显示每次提交的变更统计 (默认 True)
    """
    max_count = min(max_count, 20)

    # 构建 format：如果需要 stats，使用 --stat 并分开解析
    args = [
        "log",
        "-n", str(max_count),
        f"--pretty=format:{_LOG_FORMAT}",
        "--date=iso",
    ]
    if follow_renames:
        args.append("--follow")
    if show_stats:
        args.append("--stat")
    args.append("--")
    args.append(file_path)

    try:
        result = _run_git(args, repo_path)
        if result.returncode != 0:
            return _error(f"Git 命令执行失败: {result.stderr.strip()}")

        if not result.stdout.strip():
            return _success([], f'未找到文件 "{file_path}" 的提交历史，请确认文件路径是否正确')

        if show_stats:
            return _parse_log_with_stats(result.stdout, file_path)
        else:
            commits = _parse_log_output(result.stdout)
            return _success(commits, f'找到 {len(commits)} 个涉及 "{file_path}" 的提交')

    except subprocess.TimeoutExpired:
        return _error("Git 命令执行超时")
    except Exception as e:
        return _error(f"发生内部错误: {str(e)}")


def _parse_log_with_stats(stdout: str, file_path: str) -> str:
    """解析带有 --stat 的 git log 输出。"""
    commits = []
    blocks = stdout.split("\x1e")
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        json_end = block.find("}")
        if json_end == -1:
            continue
        json_str = block[: json_end + 1]
        try:
            commit_info = json.loads(json_str)
        except json.JSONDecodeError:
            continue
        # 提取 stat 信息
        stat_section = block[json_end + 1:].strip()
        stat_lines = [l.strip() for l in stat_section.split("\n") if l.strip()]
        # 最后一行通常是总结行，如 "1 file changed, 5 insertions(+), 3 deletions(-)"
        commit_info["stats"] = "\n".join(stat_lines[-3:]) if stat_lines else ""
        commits.append(commit_info)

    return _success(commits, f'找到 {len(commits)} 个涉及 "{file_path}" 的提交（含变更统计）')


# ============================================================
# 工具 6: diff_branches
# ============================================================

@mcp.tool()
def diff_branches(
    repo_path: str,
    base_branch: str,
    target_branch: str,
    file_path: Optional[str] = None,
    max_count: int = 10,
) -> str:
    """
    对比两个分支（或标签、commit）之间的提交差异。
    显示 target_branch 有而 base_branch 没有的提交。

    参数:
        repo_path: Git 仓库的绝对路径
        base_branch: 基准分支名、标签名或 commit hash
        target_branch: 目标分支名、标签名或 commit hash
        file_path: 可选，限定在某个文件路径下的差异
        max_count: 返回的最大提交数量 (默认 10, 最大 20)
    """
    max_count = min(max_count, 20)
    args = [
        "log",
        "-n", str(max_count),
        f"--pretty=format:{_LOG_FORMAT}",
        "--date=iso",
        f"{base_branch}..{target_branch}",
    ]
    if file_path:
        args.append("--")
        args.append(file_path)

    try:
        result = _run_git(args, repo_path)
        if result.returncode != 0:
            return _error(f"Git 命令执行失败: {result.stderr.strip()}")
        commits = _parse_log_output(result.stdout)
        if not commits:
            return _success([], f'"{target_branch}" 相对于 "{base_branch}" 没有额外的提交')
        return _success(
            commits,
            f'"{target_branch}" 相对于 "{base_branch}" 有 {len(commits)} 个额外提交',
        )
    except subprocess.TimeoutExpired:
        return _error("Git 命令执行超时")
    except Exception as e:
        return _error(f"发生内部错误: {str(e)}")


# ============================================================
# 入口
# ============================================================

if __name__ == "__main__":
    mcp.run()

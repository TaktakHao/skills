# Git Search MCP Server 接入文档

本指令文档将指导您如何将 `git_search_server` (基于 FastMCP 开发的 Git 历史检索技能) 接入到 Cursor 或 Claude Desktop 等支持 MCP (Model Context Protocol) 的 AI 客户端中。

## 1. 环境准备

在接入之前，请确保您的系统中已满足以下条件：
- 具备 **Python 环境** (建议 3.10+) 
- 已安装 `mcp` 依赖包。您可以在终端中执行以下命令安装：
  ```bash
  pip install mcp
  ```
- 系统已安装 **Git**，并且可以在命令行中正常执行 `git` 相关操作。

## 2. 接入 Cursor

Cursor 目前已经原生支持 MCP 服务器的接入。

1. 打开 Cursor 编辑器。
2. 打开设置面板：点击右上角齿轮图标，或者使用快捷键 (`Cmd + ,` 或 `Ctrl + ,`)。
3. 导航到 **Features** -> **MCP Server** (向下滑动寻找)。
4. 点击 **+ Add New MCP Server** 按钮。
5. 在弹出的表单中填写以下信息：
   - **Name**: `git-search-mcp` (可自定义)
   - **Type**: `command`
   - **Command**: `python /<你的电脑绝对路径>/Skill/scripts/git_search.py`
     *(⚠️ 注意：请务必将路径替换为 `git_search.py` 文件在你电脑上的**真实绝对路径**。如果默认 `python` 命令调不通，请替换为具体的 python 解释器路径，如 `/opt/homebrew/bin/python3`)*
6. 点击 **Save** 保存。
7. 如果配置正确，Cursor 的 MCP 列表中该项会亮起绿灯 (Connected)，并展开列出 6 个可用的工具（如 `search_git_commits`, `trace_symbol_history` 等）。

## 3. 接入 Claude Desktop

Claude Desktop 可以通过修改本地 JSON 配置文件来接入局域网或本地的 MCP Server。

1. 打开 Claude Desktop 的配置文件。路径通常为：
   - **Mac**: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
2. 如果该文件或文件夹不存在，请手动创建。使用文本编辑器打开该文件，在 `mcpServers` 节点下添加 `git_search` 配置，如下所示：

   ```json
   {
     "mcpServers": {
       "git_search": {
         "command": "python",
         "args": [
           "/<你的电脑绝对路径>/Skill/scripts/git_search.py"
         ]
       }
     }
   }
   ```
   *(⚠️ 注意：同样需要替换为你电脑上的绝对路径。如果你使用了虚拟环境，建议将 `"command"` 的值写为虚拟环境下的 python 绝对二进制路径。)*

3. 保存此配置文件。
4. **完全退出并重启 Claude Desktop** (Mac 上需在顶部菜单栏选择 Quit，Windows 上需退出托盘图标)。
5. 重启后打开任意对话框，点击右下角的 🔨 (小锤子图案) 按钮，就可以在列表中看到新接入的 Git 检索工具了。

## 4. 可用工具概览

接入成功后，AI 即可帮您自动调用以下工具分析 Git 仓库：
- `search_git_commits`: 按关键词、作者、时间等检索历史提交。
- `search_code_changes`: 查找引入或删除某段精确代码的提交 (Pickaxe 搜索)。
- `search_code_by_regex`: 使用正则表达式模糊匹配代码变更历史。
- `trace_symbol_history`: 追踪某个变量、方法或类的完整修改历史，支持附带变更 Diff。
- `search_file_history`: 查看某个文件的完整提交历史及重命名记录。
- `diff_branches`: 对比两个分支、标签或 Commit 之间的代码差异。

## 5. 常见问题 (FAQ)

- **Q: 连接失败，Cursor 亮红灯，或者 Claude 读取不到？**
  - A: 请检查 Python 命令和脚本文件绝对路径是否正确。可以在终端里手动复制执行你配置的命令 `python /.../git_search.py`，看看是否会报错。如果提示 `ModuleNotFoundError: No module named 'mcp'`，说明你的当前环境没安装 mcp，请先执行 `pip install mcp`，或者指定安装了该包的 Python 绝对路径。
- **Q: 工具执行超时？**
  - A: 如果代码仓库过大或提交历史极度复杂，全局 Git 检索可能会比较耗时。建议在让 AI 查询时，提示 AI 加入限定文件范围 (`file_path`)，或者把搜索跨度缩短。

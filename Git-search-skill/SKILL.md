---
name: search-git-commits
description: 强大的 Git 历史检索与分析技能。支持按 commit message 搜索、代码内容搜索、变量/方法历史追踪、文件变更记录、分支差异对比等多种场景。
---

# 智能 Git 历史检索与分析

## 🎯 触发时机 (When to use this skill)
当用户提出以下任何需求时，请立即激活此技能：
* 查找特定的代码提交记录、审查历史代码
* 追溯某个 Bug 是在何时、由谁引入或修复的
* 检索包含特定关键词的 commit message
* **追踪某个变量、方法或类的历史修改记录**
* 查看某个文件的完整变更历史
* 对比两个分支之间的提交差异
* 想要了解特定开发者最近的工作进展

## 🧠 工具选择决策树 (Which tool to use)

收到用户请求后，请按以下决策树选择最合适的工具：

```
用户需求
│
├── 搜索 commit message 中的关键词
│   └─▶ search_git_commits
│
├── 某段代码/关键词何时被引入或删除
│   └─▶ search_code_changes（精确匹配）
│
├── 模糊匹配代码模式（如方法签名、正则）
│   └─▶ search_code_by_regex（正则匹配）
│
├── 追踪变量/方法/类的修改历史
│   └─▶ trace_symbol_history（核心功能）
│
├── 查看某个文件的变更记录
│   └─▶ search_file_history
│
└── 对比分支、标签或 commit 之间的差异
    └─▶ diff_branches
```

**常见场景 → 工具映射示例：**
| 用户说的话 | 应选工具 |
|-----------|---------|
| "最近的提交" / "这周的提交" | `search_git_commits` |
| "谁修复了 login 的 bug" | `search_git_commits` (grep: "login"/"fix") |
| "这个 `calculatePrice` 方法什么时候加的" | `search_code_changes` (keyword: "calculatePrice") |
| "所有修改过 `onClick` 的提交" | `trace_symbol_history` (symbol: "onClick") |
| "这个方法的完整修改历史和 diff" | `trace_symbol_history` (show_diff: true) |
| "`config.py` 的变更记录" | `search_file_history` |
| "develop 和 main 有什么区别" | `diff_branches` |

## 🛠️ 参数提取与执行规则 (How to use)

### 通用规则
1. **`repo_path`**：默认提取当前用户所在工作区的绝对路径。
2. **`max_count`**：**极其重要**。为防止上下文窗口被撑爆，默认必须设置为 `5`。只有在用户明确要求"多找一些"时，才可放宽到最大 `20`。
3. **`author`**：如果用户明确提到了人名，将其提取并传入。

### 各工具专用参数

**search_git_commits:**
- `search_query`: 从用户话语中提取核心关键词，泛泛地问"最近的提交"则传空字符串
- `since` / `until`: 时间范围，支持 "2024-01-01" 和 "2 weeks ago" 格式

**search_code_changes:**
- `keyword`: 要搜索的精确代码字符串。需要精确匹配，不是模糊搜索

**search_code_by_regex:**
- `pattern`: 正则表达式。适合模糊匹配，如 `def\s+calculate.*`

**trace_symbol_history:**
- `symbol`: 变量名、方法名或类名
- `file_path`: **强烈建议提供**，能大幅提升搜索精度和速度
- `show_diff`: 默认 true，显示每次变更的具体 diff

**search_file_history:**
- `file_path`: 文件的相对路径（相对于仓库根目录）
- `follow_renames`: 默认 true，追踪文件重命名

**diff_branches:**
- `base_branch` / `target_branch`: 分支名、标签名或 commit hash

## 📊 输出规范 (Formatting the output)

当你成功获取到返回的 Git 历史数据后：

1. **绝对禁止**向用户直接输出原始的 JSON 字符串。
2. 使用清晰的 **Markdown 表格**呈现基础结果，表格需包含：`Commit Hash`（截取前7位）、`作者`、`日期`、`提交说明`。
3. 如果结果包含 **diff 信息**（如 `trace_symbol_history` 返回的 `diff_summary`），需使用 diff 代码块语法高亮展示：
   ```diff
   -旧代码
   +新代码
   ```
4. 如果结果包含 **变更统计**（如 `search_file_history` 返回的 `stats`），附在对应提交下方。
5. 在所有结果呈现完毕后，基于用户的初始问题，用一两句自然语言给出**总结或分析结论**。

### 输出示例

**基础搜索结果：**

| Commit | 作者 | 日期 | 说明 |
|--------|------|------|------|
| `a1b2c3d` | Zhang San | 2024-03-15 | fix: 修复登录页面异常 |
| `e4f5g6h` | Li Si | 2024-03-14 | feat: 添加用户认证模块 |

**带 diff 的结果：**
> **Commit `a1b2c3d`** by Zhang San (2024-03-15): fix: 修复 calculatePrice 逻辑
> ```diff
> -    return price * 0.8
> +    return price * discount_rate
> ```

**总结示例：**
> 📌 `calculatePrice` 方法在过去一个月内被修改了 3 次，主要变更集中在折扣计算逻辑，最近一次由 Zhang San 修改，将硬编码折扣改为动态参数。
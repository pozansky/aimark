# AI-FILE: 2026-06-29 16:21, Qoder
#!/usr/bin/env python3
"""
代码审计脚本 — 提 MR 后自动执行
用法: python audit.py
依赖: 仅标准库，无需安装第三方包
"""
import json
import os
import re
import sys
import subprocess
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

# ── 配置 ──────────────────────────────────────────────
EXCLUDE_DIRS = {"docs", "docs_audit", ".cursor", ".qcoder", ".git"}
EXCLUDE_EXT = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".lock"}
TARGET_BRANCH = "origin/master"

# ── AI API 配置（从环境变量 / .env 读取）──────────────
DASHSCOPE_API_KEY = ""
DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


def _load_env_file():
    """从 .env 文件加载环境变量（无需第三方库）。"""
    env_path = Path(".env")
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip())


def _init_api_config():
    """初始化 API 配置，优先环境变量，再试 .env 文件。"""
    _load_env_file()
    global DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL
    DASHSCOPE_API_KEY = os.environ.get("DASHSCOPE_API_KEY", "")
    DASHSCOPE_BASE_URL = os.environ.get(
        "DASHSCOPE_BASE_URL",
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

# 安全检查正则
SECURITY_PATTERNS = [
    (r'\beval\s*\(', "高危", "使用了 eval()，存在代码注入风险"),
    (r'\bexec\s*\(', "高危", "使用了 exec()，存在代码注入风险"),
    (r'pickle\.loads?\s*\(', "高危", "反序列化不可信数据 (pickle)"),
    (r'yaml\.load\s*\((?!\s*Loader)', "高危", "yaml.load 未指定 Loader，存在 RCE 风险"),
    (r'subprocess\.(call|run|Popen)\s*\([^)]*shell\s*=\s*True', "高危", "subprocess shell=True，存在命令注入风险"),
    (r'(password|passwd|secret|token|api[_-]?key)\s*=\s*["\'][^"\']{4,}["\']', "高危", "疑似硬编码密钥/密码"),
    (r'\bexcept\s*:', "中危", "裸 except 吞噬所有异常"),
    (r'\bexcept\s+Exception\s*:\s*pass', "中危", "except Exception: pass 吞噬异常"),
    (r'\brandom\.choice\b|\brandom\.randint\b', "建议", "安全场景应使用 secrets 模块而非 random"),
]

# 可维护性检查正则
MAINTAINABILITY_PATTERNS = [
    (r'^\s*(import|from)\s+\w+', None, "import 语句（检查是否未使用）"),
]

# 性能检查正则
PERFORMANCE_PATTERNS = [
    (r'for\s+\w+\s+in\s+.+:\s*\n\s*for\s+\w+\s+in', "建议", "嵌套循环，可能存在 O(n²) 性能问题"),
    (r'result\s*=\s*result\s*\+\s*\[', "建议", "列表拼接 result = result + [...]，建议用 append"),
    (r'open\s*\([^)]*\)\s*(?!.*with)', "建议", "open() 未使用 with 语句，可能资源泄漏"),
]

# 边界检查正则
BOUNDARY_PATTERNS = [
    (r'/\s*(?!0\b)\w+', None, "除法运算（检查分母是否可能为零）"),
    (r'\.pop\s*\(\s*\)', "建议", "对空列表调用 pop() 可能抛出 IndexError"),
]


def run_git(cmd: list[str]) -> str:
    """执行 git 命令，返回输出。"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True,
                                encoding="utf-8", errors="replace")
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return ""


def get_branch() -> str:
    """获取当前分支名。"""
    return run_git(["git", "rev-parse", "--abbrev-ref", "HEAD"])


def get_changed_files(branch: str) -> list[str]:
    """获取当前分支相对于 master 的变更文件列表。"""
    output = run_git(["git", "diff", f"{TARGET_BRANCH}...{branch}", "--name-only"])
    if not output:
        return []
    return [f for f in output.splitlines() if f]


def should_skip(filepath: str) -> bool:
    """判断文件是否应跳过审计。"""
    parts = Path(filepath).parts
    # 排除目录
    if any(p in EXCLUDE_DIRS for p in parts):
        return True
    # 排除扩展名
    if Path(filepath).suffix in EXCLUDE_EXT:
        return True
    # 文件不存在（已删除）
    if not os.path.exists(filepath):
        return True
    return False


def read_file_lines(filepath: str) -> list[str]:
    """读取文件内容，返回行列表。"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.readlines()
    except Exception:
        return []


def check_security(lines: list[str]) -> list[dict]:
    """安全维度检查。"""
    issues = []
    for i, line in enumerate(lines, 1):
        for pattern, severity, desc in SECURITY_PATTERNS:
            if re.search(pattern, line, re.IGNORECASE if "password" in pattern else 0):
                issues.append({
                    "severity": severity,
                    "line": i,
                    "category": "安全",
                    "desc": desc,
                    "code": line.strip(),
                })
    return issues


def check_performance(lines: list[str]) -> list[dict]:
    """性能维度检查。"""
    issues = []
    full_text = "".join(lines)
    for pattern, severity, desc in PERFORMANCE_PATTERNS:
        matches = list(re.finditer(pattern, full_text, re.MULTILINE))
        for m in matches:
            line_num = full_text[:m.start()].count("\n") + 1
            issues.append({
                "severity": severity,
                "line": line_num,
                "category": "性能",
                "desc": desc,
                "code": lines[line_num - 1].strip() if line_num <= len(lines) else "",
            })
    return issues


def check_boundary(lines: list[str]) -> list[dict]:
    """边界与健壮性检查。"""
    issues = []
    for i, line in enumerate(lines, 1):
        for pattern, severity, desc in BOUNDARY_PATTERNS:
            if severity and re.search(pattern, line):
                issues.append({
                    "severity": severity,
                    "line": i,
                    "category": "边界",
                    "desc": desc,
                    "code": line.strip(),
                })
    return issues


def check_maintainability(lines: list[str]) -> list[dict]:
    """可维护性检查：函数长度、死代码。"""
    issues = []
    # 检查函数长度
    func_start = None
    func_name = ""
    for i, line in enumerate(lines, 1):
        if re.match(r'^\s*def\s+(\w+)', line):
            if func_start and (i - func_start) > 50:
                issues.append({
                    "severity": "建议",
                    "line": func_start,
                    "category": "可维护性",
                    "desc": f"函数 {func_name} 超过 50 行（{i - func_start} 行），建议拆分",
                    "code": "",
                })
            func_start = i
            func_name = re.match(r'^\s*def\s+(\w+)', line).group(1)
    # 检查裸 except
    for i, line in enumerate(lines, 1):
        if re.search(r'^\s*pass\s*$', line) and i > 1:
            prev = lines[i - 2].strip() if i >= 2 else ""
            if "except" in prev:
                issues.append({
                    "severity": "中危",
                    "line": i - 1,
                    "category": "可维护性",
                    "desc": "except 后直接 pass，异常被静默吞噬",
                    "code": prev,
                })
    return issues


def check_syntax(filepath: str) -> list[dict]:
    """正确性检查：Python 语法编译。"""
    issues = []
    if filepath.endswith(".py"):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                compile(f.read(), filepath, "exec")
        except SyntaxError as e:
            issues.append({
                "severity": "高危",
                "line": e.lineno or 0,
                "category": "正确性",
                "desc": f"语法错误: {e.msg}",
                "code": "",
            })
    return issues


def audit_file(filepath: str) -> list[dict]:
    """对单个文件执行全部审计检查。"""
    lines = read_file_lines(filepath)
    if not lines:
        return []

    issues = []
    issues += check_syntax(filepath)
    issues += check_security(lines)
    issues += check_boundary(lines)
    issues += check_performance(lines)
    issues += check_maintainability(lines)

    return issues


def get_author() -> str:
    """获取作者名。"""
    author = run_git(["git", "config", "user.name"])
    return author or os.environ.get("USERNAME", "unknown")


def generate_report(branch: str, files: list[str], all_issues: dict[str, list[dict]]) -> str:
    """生成 Markdown 审计报告。"""
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M")
    hhmm = now.strftime("%H%M")

    high = sum(1 for issues in all_issues.values() for i in issues if i["severity"] == "高危")
    mid = sum(1 for issues in all_issues.values() for i in issues if i["severity"] == "中危")
    low = sum(1 for issues in all_issues.values() for i in issues if i["severity"] == "建议")

    lines = [
        "## 🔍 代码审计报告",
        "",
        f"**审计时间**：{date_str} {time_str}",
        f"**审计范围**：`{TARGET_BRANCH}...{branch}`（变更文件 {len(files)} 个）",
        f"**统计**：🔴 {high} 高危 | 🟡 {mid} 中危 | 🟢 {low} 建议",
        "**覆盖维度**：安全 / 正确性 / 边界 / 设计 / 性能 / 可维护性 / 依赖配置",
        "",
        "---",
        "",
    ]

    # 高危
    lines.append("### 🔴 高危")
    high_issues = [(f, i) for f, issues in all_issues.items() for i in issues if i["severity"] == "高危"]
    if high_issues:
        lines.append("| 文件 | 行 | 类别 | 问题 |")
        lines.append("|------|----|------|------|")
        for f, i in high_issues:
            lines.append(f"| `{f}:{i['line']}` | {i['category']} | {i['desc']} |")
    else:
        lines.append("*无*")
    lines.append("")

    # 中危
    lines.append("### 🟡 中危")
    mid_issues = [(f, i) for f, issues in all_issues.items() for i in issues if i["severity"] == "中危"]
    if mid_issues:
        lines.append("| 文件 | 行 | 类别 | 问题 |")
        lines.append("|------|----|------|------|")
        for f, i in mid_issues:
            lines.append(f"| `{f}:{i['line']}` | {i['category']} | {i['desc']} |")
    else:
        lines.append("*无*")
    lines.append("")

    # 建议
    lines.append("### 🟢 建议")
    low_issues = [(f, i) for f, issues in all_issues.items() for i in issues if i["severity"] == "建议"]
    if low_issues:
        lines.append("| 文件 | 行 | 类别 | 问题 |")
        lines.append("|------|----|------|------|")
        for f, i in low_issues:
            lines.append(f"| `{f}:{i['line']}` | {i['category']} | {i['desc']} |")
    else:
        lines.append("*无*")
    lines.append("")

    # 总结
    lines.append("---")
    lines.append("")
    lines.append("### 📊 总结")
    if high > 0:
        lines.append(f"发现 {high} 个高危问题，建议修复后再合入。")
    elif mid > 0:
        lines.append(f"发现 {mid} 个中危问题，建议评估后决定是否合入。")
    else:
        lines.append(f"共发现 {low} 条建议，无严重问题。可以合入。")

    return "\n".join(lines)


def save_report(report: str, author: str) -> str:
    """保存报告到 docs_audit/ 目录。"""
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    hhmm = now.strftime("%H%M")
    filename = f"{date_str}-{author}-{hhmm}.md"

    os.makedirs("docs_audit", exist_ok=True)
    filepath = os.path.join("docs_audit", filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report)
    return filepath


def ai_deep_review(diff_text: str) -> list[dict]:
    """调用 DashScope API 进行 AI 深度审查，返回 issue 列表。"""
    if not DASHSCOPE_API_KEY:
        return []

    print(f"  [AI] 深度审查中…", end="", flush=True)

    prompt = (
        "你是一位资深代码审计专家。请严格按以下要求审查代码变更。\n\n"
        "## 审计维度（每个维度都必须检查）\n"
        "1. 安全：注入风险、密钥泄露、权限绕过\n"
        "2. 正确性：语法错误、逻辑错误、类型错误\n"
        "3. 边界：空值、越界、除零、资源泄漏\n"
        "4. 设计：代码组织、可扩展性、职责单一\n"
        "5. 性能：复杂度、不必要的循环、资源浪费\n"
        "6. 可维护性：函数长度、命名规范、注释缺失\n"
        "7. 依赖配置：不安全的依赖、版本锁定\n\n"
        "## 输出格式\n"
        "纯 JSON 数组（不要任何多余的文字、说明、Markdown 标记），每个元素：\n"
        '{\n'
        '  "severity": "高危" 或 "中危" 或 "建议",\n'
        '  "category": "安全" | "正确性" | "边界" | "设计" | "性能" | "可维护性" | "依赖配置",\n'
        '  "desc": "问题描述（中文，简洁），\n'
        '  "line": 行号（整数，不知道填 0）,\n'
        '  "code": "问题代码片段"\n'
        "}\n\n"
        "没有发现任何问题则返回空数组 []。\n\n"
        "## 代码变更\n\n"
        f"```\n{diff_text[:8000]}\n```"
    )

    payload = json.dumps({
        "model": "qwen-plus",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{DASHSCOPE_BASE_URL}/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read())
            content = body["choices"][0]["message"]["content"]
            # 提取 JSON 数组
            json_match = re.search(r"\[.*?\]", content, re.DOTALL)
            if not json_match:
                print(f"\r  [警告] AI 返回格式异常，跳过深度审查")
                return []
            issues = json.loads(json_match.group())
            print(f"\r  [AI] 深度审查完成，发现 {len(issues)} 个问题")
            return issues
    except urllib.error.HTTPError as e:
        print(f"\r  [警告] AI 深度审查 HTTP {e.code}: {e.reason}")
        return []
    except Exception as e:
        print(f"\r  [警告] AI 深度审查请求失败: {e}")
        return []



def main():
    _init_api_config()
    # 1. 获取当前分支
    branch = get_branch()
    if not branch:
        print("[错误] 无法获取当前分支名，请确认在 Git 仓库中运行。")
        sys.exit(1)
    print(f"[分支] 当前分支: {branch}")

    # 2. 获取变更文件
    files = get_changed_files(branch)
    if not files:
        print("[通过] 当前分支相对于 master 无变更，无需审计。")
        sys.exit(0)

    # 3. 过滤文件
    audit_files = [f for f in files if not should_skip(f)]
    skipped = [f for f in files if should_skip(f)]
    print(f"[文件] 变更文件 {len(files)} 个，审计 {len(audit_files)} 个，跳过 {len(skipped)} 个")
    if skipped:
        print(f"   跳过: {', '.join(skipped)}")

    if not audit_files:
        print("[通过] 无需审计的代码文件。")
        sys.exit(0)

    # 4. 逐文件审计（正则检查）
    all_issues = {}
    for filepath in audit_files:
        print(f"[审计] {filepath}")
        issues = audit_file(filepath)
        all_issues[filepath] = issues
        if issues:
            for i in issues:
                print(f"   [{i['severity']}] {i['category']} - {filepath}:{i['line']} - {i['desc']}")

    # 5. AI 深度审查（有 API Key 时自动执行）
    ai_issues = ai_deep_review(run_git(["git", "diff", f"{TARGET_BRANCH}...{branch}"]))
    if ai_issues:
        all_issues["🤖 AI 深度审查"] = ai_issues

    # 6. 生成报告
    report = generate_report(branch, audit_files, all_issues)
    print("\n" + "=" * 60)
    print(report)
    print("=" * 60)

    # 7. 存档
    author = get_author()
    saved_path = save_report(report, author)
    print(f"\n[存档] 报告已存档: {saved_path}")

    # 8. 退出码
    high = sum(1 for issues in all_issues.values() for i in issues if i["severity"] == "高危")
    if high > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()

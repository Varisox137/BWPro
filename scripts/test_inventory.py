"""按 Git 历史生成测试项来源与用途清单。"""
from __future__ import annotations

import ast
import pathlib
import re
import subprocess
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "test-inventory.md"
COMMIT_RE = re.compile(r"^COMMIT\t([0-9a-f]+)\t(.*)$")
DEF_RE = re.compile(r"^[+-]\s*(?:async\s+)?def\s+(test_[A-Za-z0-9_]+)")
CONTEXT_DEF_RE = re.compile(r"^\s*(?:async\s+)?def\s+(test_[A-Za-z0-9_]+)")
HUNK_DEF_RE = re.compile(r"def\s+(test_[A-Za-z0-9_]+)")


def history():
    intro, latest = {}, {}
    proc = subprocess.Popen(
        ["git", "log", "--reverse", "--format=COMMIT%x09%H%x09%s",
         "--patch", "--unified=3", "--", "tests/"],
        cwd=ROOT, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    current = current_test = None
    for line in proc.stdout:
        match = COMMIT_RE.match(line)
        if match:
            current = match.groups()
            current_test = None
            continue
        if line.startswith("diff --git"):
            current_test = None
            continue
        if line.startswith("@@"):
            match = HUNK_DEF_RE.search(line)
            if match:
                current_test = match.group(1)
        match = DEF_RE.match(line)
        if match and current:
            name = match.group(1)
            intro.setdefault(name, current)
            latest[name] = current
            current_test = name
            continue
        match = CONTEXT_DEF_RE.match(line)
        if match and current:
            current_test = match.group(1)
        if current and current_test and line[:1] in ("+", "-", " "):
            latest[current_test] = current
    if proc.wait() != 0:
        raise RuntimeError("读取测试 Git 历史失败")
    return intro, latest


def current_tests():
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                    and node.name.startswith("test_"):
                yield path, node.name, node.lineno, ast.get_docstring(node) or ""


def main():
    intro, latest = history()
    tests = list(current_tests())
    versions = {}

    def version_for(commit):
        if commit not in versions:
            tags = subprocess.check_output(
                ["git", "tag", "--contains", commit], cwd=ROOT, text=True).splitlines()
            candidates = sorted(
                (tag for tag in tags if re.fullmatch(r"v\d+\.\d+\.\d+", tag)),
                key=lambda tag: tuple(map(int, tag[1:].split("."))))
            versions[commit] = candidates[0] if candidates else ""
        return versions[commit]

    lines = [
        "# 测试项清单（自动生成）", "",
        f"- 当前共 {len(tests)} 个测试函数；引入/最近编辑版本按 Git 历史中该测试函数的提交及其后首个 Release 标签判定。",
        "- “引入原因”保留对应提交主题，测试 docstring 保留当时的行为说明；无法考据版本的留空。",
        "- 本清单只作审计索引，不替代测试本身；删除冗余时须复核行为覆盖，不删除结算/安全硬门禁。", "",
        "<!-- 由 `python scripts/test_inventory.py` 生成，请勿手工维护行号。 -->", "",
    ]
    by_file = defaultdict(list)
    for path, name, lineno, doc in tests:
        by_file[path].append((name, lineno, doc))
    for path, items in by_file.items():
        display = path.relative_to(ROOT).as_posix()
        lines += [f"## {display}（{len(items)} 项）", "",
                  "| 测试项 | 引入版本 | 最近编辑版本 | 引入原因 | 行为说明 |",
                  "|---|---|---|---|---|"]
        for name, lineno, doc in items:
            commit = intro.get(name)
            version = version_for(commit[0]) if commit else ""
            edited = latest.get(name)
            edited_version = version_for(edited[0]) if edited else ""
            reason = (commit[1] if commit else "尚未提交").replace("|", "\\|")
            summary = (doc.split("\n", 1)[0] if doc else "（无 docstring）").replace("|", "\\|")
            lines.append(
                f"| `{display}:{lineno} `{name}` | {version} | {edited_version} | {reason} | {summary} |")
        lines.append("")
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"已生成 {OUTPUT.relative_to(ROOT)}：{len(tests)} 个测试函数")


if __name__ == "__main__":
    main()

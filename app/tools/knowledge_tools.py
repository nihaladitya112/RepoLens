"""
Real tools for the chat agent to read files and search code in the repository
during conversation. These replace the previous dummy placeholder.
"""
from langchain_core.tools import tool
from app.tools.tool_context import get_root_path
from app.utils.file_utils import safe_read_text, find_files
from app.config.settings import Settings
from pathlib import Path
import json
import re


@tool
def read_repo_file(file_path: str) -> str:
    """
    Reads the content of a file from the repository being discussed.
    Use this when the user asks about a specific file, or when you need
    to look up code details to answer their question.
    file_path should be relative to the repository root.
    """
    root_path = get_root_path()
    root = Path(root_path).resolve()
    target = (root / file_path).resolve()

    if not str(target).startswith(str(root)):
        return "Error: Cannot read files outside the repository root."

    if not target.exists() or not target.is_file():
        return f"Error: File '{file_path}' does not exist or is not a file."

    content = safe_read_text(target)
    if content is None:
        return f"Error: Could not read file '{file_path}'. It may be binary or use an unsupported encoding."

    # Truncate for context window safety
    lines = content.split('\n')
    max_lines = 300
    if len(lines) > max_lines:
        content = '\n'.join(lines[:max_lines]) + f"\n... (Truncated, {len(lines) - max_lines} lines omitted)"

    return content


@tool
def search_repo_code(pattern: str) -> str:
    """
    Searches for a regex pattern across all source files in the repository.
    Use this to find where a function, class, variable, or keyword is used.
    Returns matching files with line numbers and snippets.
    """
    try:
        regex = re.compile(pattern)
    except re.error:
        return f"Error: Invalid regex pattern '{pattern}'"

    results = []
    root_path = get_root_path()
    root = Path(root_path)

    for file_path in find_files(root, Settings()):
        content = safe_read_text(file_path)
        if content:
            matches = list(regex.finditer(content))
            if matches:
                rel_path = str(file_path.relative_to(root)).replace('\\', '/')
                match = matches[0]
                line_no = content[:match.start()].count('\n') + 1
                line_start = max(0, content.rfind('\n', 0, match.start()) + 1)
                line_end = content.find('\n', match.end())
                if line_end == -1:
                    line_end = len(content)
                snippet = content[line_start:line_end].strip()

                results.append({
                    "file": rel_path,
                    "matches": len(matches),
                    "example": f"Line {line_no}: {snippet}"
                })

                if len(results) >= 15:
                    break

    if not results:
        return f"No matches found for pattern '{pattern}'"

    return json.dumps(results, indent=2)


#!/usr/bin/env python3
from __future__ import annotations

import re
from pydriller import Repository, ModificationType
from pydriller.domain.commit import Commit


def compile_issue_pattern(issue_ids: list[str]) -> re.Pattern[str]:
    escaped = [re.escape(issue_id.strip()) for issue_id in issue_ids if issue_id.strip()]
    pattern = r'\b(?:' + '|'.join(escaped) + r')\b'
    return re.compile(pattern, re.IGNORECASE)


def commit_matches_issue(commit: Commit, pattern: re.Pattern[str]) -> bool:
    msg = commit.msg or ""
    return bool(pattern.search(msg))


def commit_dmm_score(commit: Commit) -> float:
    unit_size = commit.dmm_unit_size if commit.dmm_unit_size is not None else 0.0
    complexity = commit.dmm_unit_complexity if commit.dmm_unit_complexity is not None else 0.0
    interfacing = commit.dmm_unit_interfacing if commit.dmm_unit_interfacing is not None else 0.0
    return (float(unit_size) + float(complexity) + float(interfacing)) / 3.0


def get_changed_file_paths(commit: Commit) -> set[str]:
    allowed_types = {
        ModificationType.ADD,
        ModificationType.MODIFY,
        ModificationType.DELETE,
    }
    paths: set[str] = set()

    for mod in commit.modified_files:
        if mod.change_type in allowed_types:
            path = mod.new_path or mod.old_path
            if path:
                paths.add(path)

    return paths


def main() -> None:
    repo_path = "https://github.com/apache/tika"
    issue_ids = [
        "TIKA-6",
        "TIKA-172",
        "TIKA-605",
        "TIKA-1722",
        "TIKA-3523"
    ]

    pattern = compile_issue_pattern(issue_ids)
    
    commits_analyzed = 0
    total_dmm_score = 0.0
    global_unique_files: set[str] = set()
    seen_hashes: set[str] = set()

    print(f"Analyzing Repository: {repo_path}\n")

    for commit in Repository(repo_path).traverse_commits():
        if commit.hash in seen_hashes:
            continue
            
        if commit_matches_issue(commit, pattern):
            seen_hashes.add(commit.hash)
            commits_analyzed += 1
            global_unique_files.update(get_changed_file_paths(commit))
            total_dmm_score += commit_dmm_score(commit)

    if commits_analyzed > 0:
        avg_files = len(global_unique_files) / commits_analyzed
        avg_dmm = total_dmm_score / commits_analyzed
    else:
        avg_files = 0.0
        avg_dmm = 0.0

    print(f"Total commits analyzed: {commits_analyzed}")
    if commits_analyzed == 0:
        print("\nNo commits found matching the issue IDs.")
    else:
        print(f"Average number of files changed: {avg_files}")
        print(f"Average DMM metrics: {avg_dmm}")


if __name__ == '__main__':
    main()
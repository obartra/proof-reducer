"""Decide which jobs a pull request needs, from the files that it changes.

A change to documentation or the website can't affect the native tests. Every
file that isn't listed here counts as code.
"""

import fnmatch
import os
import subprocess

# The website has its own workflow, which tests these files.
DOCUMENTS = [
    "*.md", "docs/*", "site-proposal/*", "LICENSE", "NOTICE", "CITATION.cff",
    ".github/ISSUE_TEMPLATE/*", ".github/workflows/website.yml", ".github/ci/readme_example.py",
]
README = {"README.md", ".github/ci/readme_example.py"}


def needed(files):
    """The jobs for these files. Without a list of files, run everything."""
    native = not files or any(not any(fnmatch.fnmatchcase(f, p) for p in DOCUMENTS) for f in files)
    return {"native": native, "readme": native or bool(README & set(files))}


def main():
    files = []
    if os.getenv("GITHUB_EVENT_NAME") == "pull_request":
        # Actions checks out the merge of the pull request. Its first parent is the base branch.
        diff = ["git", "diff", "--name-only", "--no-renames", "-z", "HEAD^1", "HEAD"]
        files = [f for f in subprocess.check_output(diff, text=True).split("\0") if f]
        print("\n".join(files))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        for name, value in needed(files).items():
            print(f"{name}: {value}")
            print(f"{name}={str(value).lower()}", file=output)


if __name__ == "__main__":
    main()

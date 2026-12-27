#!/usr/bin/env python3
"""Check README.md entries. --online also asks GitHub about each repository."""
import json, os, re, sys, urllib.error, urllib.request

ENTRY = re.compile(r"^- \[([^\]]+)\]\((https://[^)\s]+)\) - (.+\.)( \*\*Used it\.\*\*)?$")
SKIP = {"Contents", "Licence"}


def parse(text):
    entries, errors, section, seen, last = [], [], None, {}, ""
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            section, last = line[3:], ""
        elif section and section not in SKIP and re.match(r"\s*[-*+] ", line):
            m = ENTRY.match(line)
            if not m:
                errors.append(f"line {n}: use '- [name](https://...) - Sentence.'")
                continue
            name, url = m[1], m[2]
            key = url.lower().rstrip("/")
            if key in seen:
                errors.append(f"line {n}: duplicate of line {seen[key]}")
            if name.lower() < last:
                errors.append(f"line {n}: '{name}' is out of alphabetical order")
            seen[key], last = n, name.lower()
            entries.append((n, url))
    if not entries:
        errors.append("no entries found")
    return entries, errors


def online(entries):
    errors = []
    for n, url in entries:
        m = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/?", url)
        if not m:
            print(f"line {n}: not a GitHub repository, check by hand: {url}")
            continue
        req = urllib.request.Request(f"https://api.github.com/repos/{m[1]}", headers={"User-Agent": "list-check"})
        if os.environ.get("GITHUB_TOKEN"):
            req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                repo = json.load(r)
        except (urllib.error.URLError, TimeoutError) as e:
            errors.append(f"line {n}: {m[1]}: {e}")
            continue
        if repo["archived"]:
            errors.append(f"line {n}: {m[1]} is archived")
        if repo["full_name"].lower() != m[1].lower():
            errors.append(f"line {n}: {m[1]} moved to {repo['full_name']}")
    return errors


if __name__ == "__main__":
    with open(os.path.join(os.path.dirname(__file__), "..", "README.md"), encoding="utf-8") as f:
        entries, errors = parse(f.read())
    if "--online" in sys.argv:
        errors += online(entries)
    print("\n".join(errors) or f"ok: {len(entries)} entries")
    sys.exit(bool(errors))

#!/usr/bin/env python3
"""Everything Agent tooling.

  validate         check every <category>/resources.yml
  new              check repositories that are not in data/metadata.json yet
  refresh          update data/metadata.json from the GitHub API
  links            check that non-GitHub links open
  pages            check links between our own pages
  render           rebuild the generated tables and RADAR.md
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("EA_ROOT", Path(__file__).resolve().parent.parent))
LEVELS = ("beginner", "intermediate", "advanced")
REQUIRED = {"name", "url", "description", "use_case", "level"}
OPTIONAL = {"license", "status", "submitted_by_maker"}
STATUSES = ("active", "stable", "unmaintained")
HYPE = re.compile(r"\b(best|fastest|blazing|ultimate|revolutionary|game.?changing|state.of.the.art|powerful|polished)\b|#1\b", re.I)
# Text goes into Markdown tables, so markup is refused instead of escaped.
# GitHub also turns bare addresses into links, so those are refused as well.
MARKUP = re.compile(r"[<>\[\]`\\*~\n\r]|&#|&\w+;|https?:|www\.|\w@\w", re.I)
URL = re.compile(r"https://[a-z0-9.-]*[a-z0-9](/[^\s()<>\[\]\"'`|\\]*)?")
GITHUB = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/?$")
START, END = "<!-- generated:start -->", "<!-- generated:end -->"
RADAR_DAYS = 180


def categories():
    return yaml.safe_load((ROOT / "data/categories.yml").read_text())


def load(cat):
    p = ROOT / cat / "resources.yml"
    return (yaml.safe_load(p.read_text()) or []) if p.exists() else []


def repo_of(url):
    m = GITHUB.match(url)
    return m[1] if m else None


def norm(url):
    return re.sub(r"^https?://(www\.)?", "", url.lower()).rstrip("/")


def validate():
    errors, seen = [], {}
    for c in categories():
        last = ""
        try:
            items = load(c["id"])
        except yaml.YAMLError as e:
            errors.append(f"{c['id']}/resources.yml: not valid YAML: {e}")
            continue
        if not isinstance(items, list):
            errors.append(f"{c['id']}/resources.yml: must be a list")
            continue
        for i, r in enumerate(items, 1):
            if not isinstance(r, dict):
                errors.append(f"{c['id']} #{i}: must be a mapping")
                continue
            at = f"{c['id']}: {r.get('name', f'#{i}')}"
            if not all(isinstance(k, str) for k in r):
                errors.append(f"{at}: field names must be text")
                continue
            missing, extra = REQUIRED - r.keys(), r.keys() - REQUIRED - OPTIONAL
            if missing:
                errors.append(f"{at}: missing {', '.join(sorted(missing))}")
            if extra:
                errors.append(f"{at}: unknown field {', '.join(sorted(extra))}")
            text = [k for k in ("name", "url", "description", "use_case", "license") if k in r]
            bad = [k for k in text if not isinstance(r[k], str) or not r[k].strip()]
            if bad:
                errors.append(f"{at}: {', '.join(bad)} must be text")
            if missing or bad:
                continue
            if not URL.fullmatch(r["url"]):
                errors.append(f"{at}: url must be a plain https:// link with a lowercase host and no brackets or spaces")
            if re.match(r"https://(www\.)?github\.com\.?/", r["url"]) and (not repo_of(r["url"]) or re.search(r"\.git/?$", r["url"])):
                errors.append(f"{at}: use the plain form https://github.com/owner/repo")
            for k in ("name", "description", "use_case", "license"):
                if k in r and (MARKUP.search(r[k]) or any(unicodedata.category(ch) == "Cf" for ch in r[k])):
                    errors.append(f"{at}: {k} must be plain text, without markup or line breaks")
            if not isinstance(r.get("submitted_by_maker", False), bool):
                errors.append(f"{at}: submitted_by_maker must be true or false")
            if r["level"] not in LEVELS:
                errors.append(f"{at}: level must be one of {', '.join(LEVELS)}")
            for k in ("description", "use_case"):
                if len(r[k]) > 160 or not r[k].endswith("."):
                    errors.append(f"{at}: {k} must be one sentence ending in '.', 160 characters at most")
                if HYPE.search(r[k]):
                    errors.append(f"{at}: {k} has marketing words, describe it plainly")
            if not repo_of(r["url"]):
                if not r.get("license"):
                    errors.append(f"{at}: non-GitHub links need a license (or 'All rights reserved' / 'Not stated')")
                if r.get("status") not in STATUSES:
                    errors.append(f"{at}: non-GitHub links need a status: {', '.join(STATUSES)}")
            elif "status" in r:
                errors.append(f"{at}: leave out status, it is read from GitHub")
            if norm(r["url"]) in seen:
                errors.append(f"{at}: duplicate of {seen[norm(r['url'])]}")
            seen[norm(r["url"])] = at
            if r["name"].lower() < last:
                errors.append(f"{at}: out of alphabetical order")
            last = r["name"].lower()
    return errors, len(seen)


def fetch_repo(repo):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}", headers={"User-Agent": "everything-agent"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        return repo, None, f"{repo}: {e}"
    spdx = (d.get("license") or {}).get("spdx_id")
    meta = {"license": {None: "Not stated", "NOASSERTION": "Custom"}.get(spdx, spdx), "archived": d["archived"],
            "pushed": d["pushed_at"][:10], "created": d["created_at"][:10]}
    err = None
    if d["full_name"].lower() != repo.lower():
        err = f"{repo}: moved to {d['full_name']}"
    elif d["archived"]:
        err = f"{repo}: archived"
    return repo, meta, err


def meta_path():
    return ROOT / "data/metadata.json"


def refresh():
    old = json.loads(meta_path().read_text()) if meta_path().exists() else {}
    repos = sorted({repo_of(r["url"]) for c in categories() for r in load(c["id"])} - {None}, key=str.lower)
    new, errors = {}, []
    with cf.ThreadPoolExecutor(8) as ex:
        for repo, meta, err in ex.map(fetch_repo, repos):
            if meta or repo in old:
                new[repo] = meta or old[repo]
            if err:
                errors.append(err)
    meta_path().write_text(json.dumps(new, indent=1) + "\n")
    return errors, len(repos)


def new():
    """For pull requests: old entries that broke since are the weekly job's problem, not the contributor's."""
    known = {k.lower() for k in json.loads(meta_path().read_text())} if meta_path().exists() else set()
    repos = sorted({r for c in categories() for r in (repo_of(x["url"]) for x in load(c["id"])) if r and r.lower() not in known})
    return [err for repo in repos for err in [fetch_repo(repo)[2]] if err], len(repos)


def check_link(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (link check)"})
    try:
        with urllib.request.urlopen(req, timeout=25):
            return None
    except urllib.error.HTTPError as e:
        # These codes usually mean the site refuses scripts, not that the page is gone.
        return None if e.code in (401, 403, 405, 429, 503) else f"{url}: {e.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return f"{url}: {e}"


def links():
    urls = [r["url"] for c in categories() for r in load(c["id"]) if not repo_of(r["url"])]
    with cf.ThreadPoolExecutor(8) as ex:
        return [e for e in ex.map(check_link, urls) if e], len(urls)


def pages():
    errors, n = [], 0
    for page in sorted(ROOT.rglob("*.md")):
        text = re.sub(r"```.*?```", "", page.read_text(), flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            n += 1
            if not (page.parent / target.split("#")[0]).exists():
                errors.append(f"{page.relative_to(ROOT)}: broken link {target}")
    return errors, n


def status(r, meta, today):
    if "status" in r:
        return r["status"].capitalize()
    m = meta.get(repo_of(r["url"]))
    if not m:
        return "Unknown"
    if m["archived"]:
        return "Archived"
    age = (today - dt.date.fromisoformat(m["pushed"])).days
    return "Active" if age <= 90 else "Slow" if age <= 365 else "Dormant"


def cell(s):
    return s.replace("|", "\\|").replace("\n", " ")


def replace_block(path, body, header):
    text = path.read_text() if path.exists() else f"{header}\n\n{START}\n{END}\n"
    if START not in text or END not in text:
        raise SystemExit(f"{path}: missing generated markers")
    a, b = text.index(START) + len(START), text.index(END)
    path.write_text(text[:a] + "\n" + body + "\n" + text[b:])


def render(today=None):
    today = today or dt.date.today()
    meta = json.loads(meta_path().read_text()) if meta_path().exists() else {}
    index, recent = ["| Category | What is inside | Resources |", "|---|---|---|"], []
    for c in categories():
        items = load(c["id"])
        rows = ["| Resource | What it is | Use it when | Level | License | Status |", "|---|---|---|---|---|---|"]
        for r in items:
            m = meta.get(repo_of(r["url"]), {})
            lic = r.get("license") or m.get("license", "Unknown")
            rows.append("| " + " | ".join([f"[{cell(r['name'])}]({r['url']})" + (" (by its maker)" if r.get("submitted_by_maker") else ""), cell(r["description"]), cell(r["use_case"]),
                        r["level"].capitalize(), cell(lic), status(r, meta, today)]) + " |")
            if m and (today - dt.date.fromisoformat(m["created"])).days <= RADAR_DAYS:
                recent.append((m["created"], r, c["title"]))
        body = "\n".join(rows) if items else "Nothing here yet. [Add the first entry](../CONTRIBUTING.md)."
        replace_block(ROOT / c["id"] / "README.md", body, f"# {c['title']}\n\n{c['summary']}")
        index.append(f"| [{c['title']}]({c['id']}/README.md) | {c['summary']} | {len(items)} |")
    replace_block(ROOT / "README.md", "\n".join(index), "# Everything Agent")
    recent.sort(key=lambda x: (x[0], x[1]["name"]), reverse=True)
    rows = ["| Created | Resource | What it is | Category |", "|---|---|---|---|"]
    rows += [f"| {d} | [{cell(r['name'])}]({r['url']}) | {cell(r['description'])} | {t} |" for d, r, t in recent]
    replace_block(ROOT / "RADAR.md", "\n".join(rows), "# Agent Radar\n\nListed repositories created in the last "
                  f"{RADAR_DAYS} days, newest first. New does not mean good: check a project before you rely on it.")


def main(argv):
    cmd = argv[1] if len(argv) == 2 else ""
    if cmd == "render":
        render()
        return 0
    if cmd not in ("validate", "new", "refresh", "links", "pages"):
        print(__doc__)
        return 2
    errors, n = {"validate": validate, "new": new, "refresh": refresh, "links": links, "pages": pages}[cmd]()
    print("\n".join(errors) or f"{cmd}: {n} ok")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

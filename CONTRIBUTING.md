# Contributing

## Add a resource or your own project

Edit one file: `<category>/resources.yml`. Your own projects go in `community/resources.yml`. Keep the list in alphabetical order by name.

```yaml
- name: Example
  url: https://github.com/owner/example
  description: What it is, in one plain sentence.
  use_case: You want to do X without Y.
  level: beginner   # beginner, intermediate or advanced
```

- For GitHub repositories, leave out license and status. They are filled in automatically.
- For any other link, add `license:` (write `Not stated` if the page has none) and `status:` (`active`, `stable` or `unmaintained`).
- If you made it, add `submitted_by_maker: true`. The table then says so.

Don't edit the tables in the README files or `RADAR.md`. They are rebuilt after your pull request is merged.

No time for a pull request? Open a "Suggest a resource" issue.

## What gets in

- It is about AI agents and someone else can use it today.
- Its README or page explains how to start.
- The description is plain text, without links or markup. No "best" or "fastest", no star counts.

Dead links, archived repositories, duplicates, and anything that hides what it does are removed.

## Write a guide, recipe or breakdown

- **Handbook** and **Internals**: link a source for each factual claim. Mark opinion as opinion.
- **Recipes**: must run from a clean checkout and include a test that needs no API key.
- Say what your work does not cover.

## Check your change

```sh
pip install pyyaml
python3 scripts/ea.py validate
python3 scripts/ea.py pages
python3 -m unittest discover -s tests
```

Contributed text is licensed under CC BY 4.0 and code under MIT.

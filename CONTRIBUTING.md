# Add something

1. Edit `README.md` and add one line to the section that fits, in alphabetical order:

   ```
   - [name](https://github.com/owner/name) - What it does, in one plain sentence.
   ```

2. If you have run it, end the line with `**Used it.**` and say in the pull request what you did and what happened.
3. Open a pull request. No GitHub skills? Open a "Suggest an entry" issue instead.

## What gets in

- It is about AI agents, and someone else can use it today.
- The repository is public, not archived, and has a README that explains setup.
- The description is neutral. No "best", "fastest" or star counts.
- Your own project is welcome. Say that it is yours.

## What gets removed

- Dead links, archived repositories and duplicates.
- Anything that hides what it does, steals data or ships malware.

## Check your change

`python3 scripts/check.py` checks format, order and duplicates. Add `--online` to also check that each GitHub repository exists and is not archived.

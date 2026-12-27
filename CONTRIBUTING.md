# Contributing

Thanks for helping. A few rules keep this kit useful:

1. **Every skill has a tool.** Numbers come from code in `rstools/`, not from the model. The `SKILL.md` explains when to use it and how to read the output.
2. **Every tool has a test** in `tests/`, run against the sample data.
3. **Sample data is made up.** No real companies, people or deals. Change `scripts/make_sample.py` rather than editing the CSV by hand.
4. **Standard library only** for the tools, so they run anywhere Python 3.10+ runs.
5. **Plain language** in skills and reports. A founder should understand every line.

Before opening a pull request:

```bash
python -m pytest
python -m rstools catalog        # rebuilds catalog.json and the README table
python -m rstools catalog --check
```

A skill folder name must match the `name` in its `SKILL.md`. Put the job, title and command under `metadata`.

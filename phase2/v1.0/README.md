# BUCT phase 2 Research Skills v1.0

Ten independent, reusable text-only Skill packages for the official BUCT phase-2 challenge IDs. Source code and synthetic interface/development materials only. Native chat traces, credentials and actual formal-case answers are not published here.

See each skills/*/SKILL.md and SUBMISSION.md. Validation is local evidence, not an official score or a guaranteed gain. Runtime artifacts are generated from the actual case.

[Local validation scope](validation.json)

Run the portable deterministic regression suite from this directory with Python dependencies installed:

```sh
python -B -m unittest discover -s tests -v
```

PowerPoint/Ghostscript integration results are recorded separately in validation.json; the unittest suite does not pretend to run those services. Each Skill is self-contained when mounted at /skills/weekly-skill.

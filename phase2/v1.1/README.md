# BUCT phase 2 v1.1: seven-topic refinement

Seven source-based refinements to the phase-2 topics whose first final scores were in the sixties. Other topics and the v1.0 release remain unchanged. See each skills/*/SKILL.md, SUBMISSION.md and [verified scope](validation.json).

59 deterministic behavior/regression checks and seven complete synthetic workflows were run, including actual PowerPoint12.0 rendering. These are not formal score gains. Exact grading deductions were not exposed by available status summaries. Only source and synthetic interfaces are published; credentials, private traces and formal-case outputs are excluded.

Run portable tests with declared development dependencies installed:

```sh
python -B -m unittest discover -s tests -v
```

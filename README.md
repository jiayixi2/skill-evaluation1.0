# Skill Evaluation

An evidence-based Skill for evaluating other Skills: trigger behavior, task quality, instruction compliance, efficiency, robustness, portability, and improvement over a baseline Agent. It produces both a complete evaluation report and an author-facing feedback report, with optional Word output for import into Feishu or Bohrium documents.

The core instructions are in [SKILL.md](SKILL.md). The included report templates currently use Chinese headings and review labels.

## Features

- **Static Skill audit** — validates frontmatter, records file sizes and SHA-256 hashes, and flags possible machine-specific paths.
- **Controlled comparison** — separates baseline Agent, Agent + Skill, and standalone Skill-script results.
- **Task-based evaluation** — covers representative tasks, edge cases, nearby non-triggers, and optional repeated runs.
- **Evidence tracking** — preserves prompts, inputs, acceptance criteria, outputs, failures, timings, tokens, and source locations.
- **Contribution analysis** — distinguishes Skill behavior from model improvisation, human intervention, and evaluation conditions.
- **Two report formats** — a nine-section research report and a six-section author-feedback report.
- **Markdown and Word delivery** — validates report structure and converts it to DOCX without third-party packages.
- **Review-label safeguards** — AI-generated content remains machine-reviewed unless actual human review is explicitly confirmed.

## Requirements

- Python 3.10 or later
- No third-party Python dependencies
- A filesystem-Skill-compatible client for conversational use, or any shell for direct CLI use

## Installation

Clone the repository:

```bash
git clone https://github.com/jiayixi2/skill-evaluation1.0.git
cd skill-evaluation1.0
```

For conversational use, copy the directory into the Skill scan directory used by your client, keeping `SKILL.md` at the Skill root. Start a fresh session so the client can discover it.

For direct script use, no installation is required.

## Quick start

Ask the Skill to evaluate another Skill with real inputs and controlled comparisons:

```text
Evaluate ./example-skill.

Test inputs and original prompts are in ./evaluation-input.
Compare the baseline Agent with Agent + Skill using the same model,
prompts, turns, and resource limits. Include a representative task,
an edge case, and a nearby non-trigger. Run each condition twice.

Deliver a complete evaluation report, an author-facing feedback report,
an evidence ledger, and Word versions of both reports.
```

If only source material is available:

```text
Statically review ./example-skill and create a machine-reviewed report.
No test inputs or Agent runner are available. Do not infer runtime
performance, trigger accuracy, or stability.
```

To derive an author-facing report from existing research:

```text
Create a feedback report from ./full-report.md and ./evidence/.
Do not run new experiments or add unsupported conclusions. Preserve
existing review labels; label substantial AI rewrites as machine-reviewed.
Also generate a Word version.
```

## Evaluation modes

| Mode | Purpose | Important constraint |
| --- | --- | --- |
| Baseline Agent | Establish performance without the Skill | Do not load the target Skill; keep other conditions comparable |
| Agent + Skill | Measure real-world Skill use | Record the Skill version, model, reasoning setting, prompts, and limits |
| Standalone Skill scripts | Identify what the author's implementation does by itself | Run only existing entry points; do not repair or replace the implementation |

Not every mode is always available. Missing runs must be marked as `not executed`, not simulated.

## Reports and evidence

The repository includes:

- `assets/full-report-template.md` — complete research report with evaluation, analysis, production, iteration, and source assets.
- `assets/feedback-report-template.md` — concise report for the Skill author.
- `assets/evidence-ledger.tsv` — evidence index linking claims to tasks, runs, files, and observations.
- `references/evaluation-method.md` — task design, metrics, controlled comparison, attribution, and severity.
- `references/report-specification.md` — report structure, review labels, Word delivery, and wording checks.

Reports use task-specific acceptance criteria rather than a universal score. Failures, timeouts, partial deliveries, and repeated-run variation must remain visible.

## Command-line usage

Run commands from the repository root.

### Audit a Skill

```bash
python3 scripts/audit_skill.py \
  /path/to/target-skill \
  --output /path/to/evaluation-work/static-audit.json
```

The JSON output must be outside the target Skill directory so the audit does not modify the evaluated source.

### Validate a complete report

```bash
python3 scripts/check_report.py report.md --mode full
```

### Validate an author-feedback report

```bash
python3 scripts/check_report.py report.md --mode feedback
```

Human review labels require explicit confirmation by the human reviewer:

```bash
python3 scripts/check_report.py report.md \
  --mode feedback \
  --human-reviewed
```

### Convert Markdown to Word

```bash
python3 scripts/render_docx.py report.md --output report.docx
```

Import the resulting DOCX into Feishu or Bohrium documents. Headings, paragraphs, lists, tables, and code blocks are preserved. Image references remain text; add the actual screenshots after import and manually review pagination, tables, fonts, and links.

## Project structure

```text
.
├── SKILL.md
├── assets/
│   ├── evidence-ledger.tsv
│   ├── feedback-report-template.md
│   └── full-report-template.md
├── references/
│   ├── evaluation-method.md
│   └── report-specification.md
├── scripts/
│   ├── audit_skill.py
│   ├── check_report.py
│   └── render_docx.py
└── tests/
    ├── test_scripts.py
    └── trial-prompts.md
```

## Development and validation

Run the test suite:

```bash
python3 -m unittest discover -s tests -v
```

The tests cover valid and invalid Skill structures, both report modes, human-review safeguards, DOCX generation, and failure handling. `tests/trial-prompts.md` also provides fresh-session prompts for representative, edge, non-trigger, and report-conversion trials.

## Limitations

- A static audit does not prove runtime quality, safety, or task effectiveness.
- This repository does not bundle an Agent runner. Real Agent comparisons require a compatible execution environment and must be genuinely performed.
- It does not directly call Feishu or Bohrium online-document APIs; DOCX is the portable interchange format.
- Report validation checks structure and labels, not factual correctness or causal attribution.
- The report templates are currently Chinese-language and may need localization for other audiences.

## License

Released under the [MIT License](LICENSE).

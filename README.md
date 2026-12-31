# agentic-programming-learning
Learn to work with agents

The goal of this project is to build a read-only synthetic configuration validation agent in 6 weeks. 
This will contain no client data or confidential data

## Validate sample configuration

On Python 3.11 or newer, call `validator.validate()` to validate
`sample-data/valid`, or pass another directory within `sample-data`.
It returns a list of `Finding` objects; an empty list means the inputs passed.
Each finding has `rule_id`, `severity`, `file`, and `message` fields. Rule IDs
and severities follow the capstone specification. `INPUT001` (high severity)
reports invalid input shapes, CSV syntax or row shapes, decoding errors, and
other input access errors not assigned a rule in the specification. Missing
columns in either CSV are reported as `RULE004`. Checks requiring an input are
skipped when that input could not be parsed.
For settings and mappings, `RULE003` also reports invalid JSON object structure,
such as a missing `allowed_asset_types` or `default_type`; `RULE008` reports an
invalid supplied `default_type`.
For XML assets, `RULE002` also reports a missing required `type` attribute;
`RULE007` reports unknown supplied asset types.

Install the test dependency and run the tests from the repository root:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Use the same Python environment for both commands.
In an interactive terminal, pytest asks whether to use the `valid` or `invalid`
sample folder. The selected-sample test fails when validation finds errors and
displays the rule, severity, file, and message. The synthetic rule tests run
independently of the selection.

For automation, choose a folder without prompting using
`python -m pytest -q --sample-data=valid` or
`python -m pytest -q --sample-data=invalid`. Without an interactive terminal
or an explicit option, pytest uses the valid sample. It also uses the valid
sample if terminal input ends before a choice is entered.
The validator reads input files only within `sample-data` and does not modify them.
# Contributing

Thanks for helping. A few things keep the project easy to use and easy to review.

## Principles
- **The user decides.** Scripts may propose (derive, extract) but never save brand facts without the skill asking first. Keep it that way.
- **Standard library first.** Core scripts use only the Python standard library. Optional dependencies (`jsonschema`, `Pillow`, `pypdf`, `python-pptx`, a browser) must degrade gracefully.
- **Data over code.** Coverage criteria and tiers live in `brand-system/rules/coverage.json`. Prefer changing data to changing the scorer.
- **Small SKILL.md.** Detail goes in `references/`, loaded only when needed.

## Before a pull request
Run the tests (standard library only, no install needed):
```bash
cd tests && python -m unittest
```
Then the example-brand checks:
```bash
cd brand-system
python scripts/validate_brand.py ../examples/vertigoat
python scripts/check_system.py ../examples/vertigoat        # expect 0 errors, 1 warning
python scripts/score_coverage.py ../examples/vertigoat -o /tmp/state.json   # expect Professional, 85%
python scripts/package_brand.py ../examples/vertigoat -o /tmp/dist
python scripts/check_file.py ../examples/off-brand-deck.pptx --brand ../examples/vertigoat   # expect 10 findings to fix
```
GitHub Actions runs both on every push and pull request, on Python 3.8 without optional dependencies and on current Python with them. If you fix a bug, add a test for it in `tests/test_regressions.py`. If you change behaviour, update `docs/spec.md` and, where it applies, a test case in `brand-system/evals/`.

## Test cases
`brand-system/evals/` uses the `claude plugin eval` layout. With Claude Code you can run them from `brand-system/`:
`claude plugin eval . --allow-tools Write,Edit,Bash --scaffold`. These are real model runs and cost tokens.

## Example brands
The PowerPoint files in `examples/` are built by `python examples/build_files.py` (needs python-pptx).

Only fictional brands in `examples/`. Never add a real company's logo, colours or guidelines.

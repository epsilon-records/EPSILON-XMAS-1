# EPSILON-XMAS-1 · revision B

[![Format, lint and static analysis](https://github.com/epsilon-records/EPSILON-XMAS-1/actions/workflows/lint.yml/badge.svg?branch=main)](https://github.com/epsilon-records/EPSILON-XMAS-1/actions/workflows/lint.yml)

8HP decorative Eurorack module. **Prototype candidate only. No powered or physical validation.** Build from [B](B/) using [engineering notes](B/Release.md), [fabrication instructions](B/Fabrication.md) and [assembly and test](B/Bench.md). The [panel drawing](B/Mechanical-B.svg) includes the aperture schedule.

Everything under legacy/ is superseded, including all CAM, archives and BOMs. Do not mix revisions.

## Checks

One command runs every formatter, linter, analyser (ruff, shellcheck, actionlint, zizmor) and unit test:

```sh
scripts/check          # check Python, shell and GitHub workflows
scripts/check --fix    # apply formatting first
```

Tool versions are pinned in [scripts/pyproject.toml](scripts/pyproject.toml) and [scripts/uv.lock](scripts/uv.lock); the CI workflow runs the same command. KiCad boards, symbols and CAM outputs are not reformatted.

Pull requests that delete more than 100 files or 10% of `main` are [blocked](docs/mass-deletion-check.md).

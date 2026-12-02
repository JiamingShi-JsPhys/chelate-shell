# Changelog

## [1.4.1] - 2026-12-02

### Changed

- No changes to this skill's code. The 1.4.1 release hardens the approval
  boundary and gate ordering around it. See the repository
  [CHANGELOG](../../CHANGELOG.md).

## [1.4.0] - 2026-11-18

### Changed

- No changes to this skill's code. The 1.4.0 release adds the publication
  broker, workspace memory, recipes, hooks and the MCP surface around it, and
  makes network use a declared manifest field. See the repository
  [CHANGELOG](../../CHANGELOG.md).

## [1.3.6] - 2026-11-18

### Changed

- No changes to this skill's code. The 1.3.6 release changes the shell around
  it: gates record the bytes they judged and expire when those bytes change,
  promotion is atomic, and the adapter is handed a content-addressed snapshot
  of its declared inputs instead of the live file. See the repository
  `CHANGELOG.md`.

## [1.3.5] - 2026-11-15

### Changed
- Version declaration bumped to 1.3.5 across the repository.
  No capability change to this skill.

## [1.3.4] - 2026-11-14

### Changed
- Version declaration bumped to 1.3.4 across the repository.
  No capability change to this skill.

## [1.3.3] - 2026-11-14

### Changed
- Version declaration bumped to 1.3.3 across the repository.
  No capability change to this skill.

## [1.3.2] - 2026-11-13

### Changed
- Version declaration bumped to 1.3.2 across the repository.
  No capability change to this skill.

## [1.3.1] - 2026-11-11

### Changed
- Version declaration bumped to 1.3.1 across the repository.
  No capability change to this skill.

## [1.3.0] - 2026-10-28

- Merged the standalone figure-generator skill into sci-visualizer: the
  figure engine (`scripts/engine.py`, formerly `skills/figure-generator/scripts/`)
  now ships under `scripts/` and is imported in-process by `run.py`.
- `manifest.json` gains `matplotlib` / `seaborn` / `pandas` as declared
  dependencies; missing libraries degrade the gate to `UNVERIFIED`,
  never a crash.
- `run.py` adds `--chart`, `--x`, `--y`, `--hue`, `--title` pass-through
  flags for tabular static input (the engine's full signature).
- `figure-generator` skill removed from the routing table; `sem-copilot`
  removed as well (extracted as an independent standalone plugin).

## [1.2.0] - 2026-10-24

- Initial scaffold as a thin generation-stage meta-skill; static charts
  delegated to figure-generator via subprocess; gif/animation frame-scan
  via optional Pillow.

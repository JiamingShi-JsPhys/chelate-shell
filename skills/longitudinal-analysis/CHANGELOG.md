# Changelog

All notable changes to this skill are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/), and this project adheres to
[Semantic Versioning](https://semver.org/).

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

- Re-joined the Chelate Shell routing table after the v1.3.0 20-skill
  restructuring. Version bumped to 1.3.0.
## [1.2.0] - 2026-10-25

### Changed
- Version declaration unified to 1.2.0 across the repository: the CHANGELOG
  now documents the current release alongside `manifest.json`, the `SKILL.md`
  frontmatter, and `src/__init__.py`. No capability change.

## [1.0.0] - 2026-10-15

First public release of longitudinal-analysis: a reproducible
longitudinal / panel-data analysis pipeline.

### Added

- Pipeline orchestration over a YAML config with per-step enable/disable.
- Five step types: descriptive, anova (manipulation check), lmm,
  mediation (lagged), and sensitivity (random-effects / covariance sweep).
- R-backed statistical steps via `Rscript` (lme4 + emmeans for LMM,
  lavaan bootstrap SEM for lagged mediation).
- Pure-Python descriptive / manipulation steps (pandas + statsmodels)
  that run with no R installation.
- Deterministic audit log: per-step input / output SHA-256 hashes,
  wall-clock timestamps, and fixed seed; two identical runs yield
  identical digests.
- Graceful degradation: R-backed steps are **skipped** (not crashed)
  when `Rscript` is absent, with the reason written to the audit log.
- CLI (`src/cli.py`): `run [--step]`, `validate`, `init`, `export`,
  `list-steps`.

### Not claimed

- The mediation bootstrap is user-configurable (default 5000); wall-clock
  cost scales with sample size.
- This skill does not install R or its packages; the user provides them.

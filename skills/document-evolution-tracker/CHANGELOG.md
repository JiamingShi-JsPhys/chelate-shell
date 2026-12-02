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
  The version contract test now compares against this skill's
  `manifest.json` instead of a hardcoded `"1.2.0"`, so a release
  bump cannot break it.

## [1.3.0] - 2026-10-28

### Added
- Version declaration unified to 1.3.0 across the repository (manifest,
  SKILL.md frontmatter, `__init__.py`, CITATION.cff, config/examples,
  package.json, plugin manifests, lib version strings). No capability
  change to this skill.
## [1.2.0] - 2026-10-25

### Changed
- Version declaration unified to 1.2.0 across the repository: the CHANGELOG
  now documents the current release alongside `manifest.json`, the `SKILL.md`
  frontmatter, and `src/__init__.py`. No capability change.

## [1.0.0] - 2026-10-15

First public release of document-evolution-tracker: a document
version-alignment and concept-lineage tracker.

### Added

- Version discovery over a directory family with two naming schemes:
  `sequential` (v1, v2, ...) and `timestamp` (ISO-ish stamps, mtime
  fallback).
- Structural block diffing at three granularities: `line`, `paragraph`
  (default), and `sentence`, using `difflib` (no external dependency).
- Concept lineage: tracks named phrases (or auto-detected Markdown
  headings) across versions and classifies each transition as
  introduced / retained / modified / dropped.
- Timeline report in Markdown (human-readable transition tables +
  concept-lineage matrix) and JSON (machine-readable).
- CLI (`src/cli.py`): `run [--concepts]`, `versions`, `validate`.

### Not claimed

- Diffing is structural (block alignment), not semantic; a concept is
  "present" only when its exact phrase (case-insensitive) appears in the
  version text.
- Naming schemes beyond `sequential` / `timestamp` are not supported.

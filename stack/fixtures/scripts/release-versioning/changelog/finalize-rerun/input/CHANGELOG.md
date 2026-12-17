# Changelog

## [Unreleased]

## [2.0.0] - 2026-12-01

### Added

- An `--all` flag for the export command.

### Changed

- **Breaking:** `export` writes CSV by default. Migration: pass `--format json`
  to keep the old output.

### Fixed

- The import count no longer skips the last row.

## [1.4.2] - 2026-10-01

### Fixed

- A crash on empty input.

[Unreleased]: https://example.com/tool/compare/v2.0.0...HEAD
[2.0.0]: https://example.com/tool/compare/v1.4.2...v2.0.0
[1.4.2]: https://example.com/tool/compare/v1.4.1...v1.4.2

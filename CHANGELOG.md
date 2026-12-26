# Changelog

## Unreleased

### Changed

- All actions and the reusable Pages workflow now pin Core `2026.14.0`. S3
  keeps all reports at publication time. Remove `reports-to-keep` from S3
  and schedule cleanup separately.

## 2026.13.1

### Added

- Publish reports directly to S3 with `/s3`, including history, retention,
  `latest/` and optional PR comments. Preview navigation for an existing
  archive with `/s3-index`. Set `publish: true` to apply changes.
- Use `/pages` or the original root action for GitHub Pages. The reusable
  workflow uses the Pages action from the same revision.
- Set `group-path` on Pages or S3 to separate histories and retention.
  Changing the path starts a new history without moving previous reports.
- Select an exact Allure 2.x CLI with `allure-version`. All actions and the
  reusable workflow also accept a trusted `core-image` override.

### Changed

- All actions default to Core `2026.13.0` with Allure CLI `2.46.2`. Set
  `allure-version: "2.42.0"` to keep the previous CLI. Different versions
  require Maven Central access. Invalid versions or failed downloads stop the job.
- Pages now launches Docker from a composite action. Use a Linux AMD64 runner
  with Docker and Bash. The existing root path, storage branch and outputs remain available.
- Repository CI checks Pages history and S3 publication before release.
  Same-repository PRs publish a report and update the PR comment after checks pass.
  Fork PRs run checks without publication.

### Fixed

- PR report links open the overview for runs without failed or broken tests.
- Re-running the Pages workflow uses a fresh artifact name per attempt.

## 2026.4.1 (2026-10-26)

### Changed

- Renamed the project to `allure-history-github` and aligned workflow names,
  report metadata, documentation, and issue links.
- Fetch the core from its public GitLab repository and pin `core-ref` to
  published release `2026.4.1` by default.
- Retain the existing PR comment marker so report comments update in place.

### Fixed

- Build the default Pages URL from standard GitHub repository variables.

### Migration

- Update caller workflow paths to `aleksandr-kotlyar/allure-history-github`.
  GitHub Actions does not redirect references to renamed repositories.

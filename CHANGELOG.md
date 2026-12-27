# Changelog

## Unreleased

### Added

- Publish an Allure results artifact through `allure-history-s3.yml`. The job
  uses the repository variable `ALLURE_HISTORY_S3_GROUP` or `allure-history-s3`
  by default. Give direct `/s3` jobs and cleanup jobs the same concurrency group
  for every branch and environment in the archive.

### Removed

- Removed the standalone `/s3-index` action. The `/s3` publisher updates
  navigation with each report. Remove separate navigation steps when upgrading.

## 2026.14.1

### Added

- Use `/pages` or the original root action for GitHub Pages. The reusable
  workflow uses the Pages action from the same revision.
- Publish to S3 with `/s3`, including history, `latest/` and optional PR
  comments. Use `/s3-index` to preview or publish navigation for an archive,
  a single path or a subtree.
- Set `group-path` for separate histories. Choose `job`, `datetime` or
  `datetime-hash` paths and pass the tested workflow's SHA, start time and
  executor details. Set `default-namespace` for project links.

### Changed

- All actions and the reusable workflow pin [Core 2026.14.0](https://gitlab.com/aleksandr-kotlyar/allure-history-core/-/releases/2026.14.0).
  Use `core-image` to supply a trusted compatible image.
- Allure CLI defaults to `2.46.2`. Set `allure-version: "2.42.0"` to keep
  the previous CLI. Other versions require Maven Central access.
- Pages now launches Docker from a composite action. Use a Linux AMD64 runner
  with Bash and Docker. Existing Pages branches and outputs remain available.
- Pages keeps the newest 30 reports per group by default. Set
  `reports-to-keep: 0` to keep all. S3 uses separate age-based cleanup.
- S3 publications serialize within a namespace and can run in parallel across namespaces.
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

# Allure History — GitHub Pages & S3

Publish static Allure reports with persistent history to GitHub Pages or S3.
Choose the action by its path:

| Destination | Action path |
| --- | --- |
| GitHub Pages | `aleksandr-kotlyar/allure-history-github/pages@2026.13.1` |
| S3 | `aleksandr-kotlyar/allure-history-github/s3@2026.13.1` |
| Navigation for existing S3 reports | `aleksandr-kotlyar/allure-history-github/s3-index@2026.13.1` |

The root action remains an alias for `/pages`. To upgrade from `2026.4.1`,
change the tag and keep the existing Pages branch. All three actions use
Core `2026.13.0` and require Docker on a Linux AMD64 runner. Use
`core-image` only with a trusted compatible image, preferably pinned by digest.
It runs with the credentials supplied to the action.

For S3, see [publish a report](#publish-a-report-to-s3) or
[preview navigation](#preview-navigation-for-existing-s3-reports).

Report generation, history, retention, and indexes come from
[Allure History Core](https://github.com/aleksandr-kotlyar/allure-history-core).
The Pages action runs a tested public GHCR image pinned by digest in `pages/action.yml`.
Consumers do not need registry credentials or a container build.

## Fork the example

1. Fork this public repository and enable GitHub Actions in your fork.
2. In **Settings → Pages**, choose **GitHub Actions** as the source.
3. Run **CI** from the Actions tab, or push to `master`/`main`.

The CI tests this checkout's Pages action, then calls the local reusable workflow.
That workflow references its own action using `$/pages`, so edits in your fork are
used at the same commit. The Core image remains the tested upstream image.
The workflow creates `gh-pages` in your repository and deploys your report:

```text
https://<owner>.github.io/<repository>/dev/<branch-slug>/latest/
```

Repository names and report URLs are derived from the caller's GitHub context.
Pull requests run tests and isolated action checks. After those checks pass,
PRs from branches in this repository also publish their report and create or
update one Allure comment on the PR. PRs from forks only run the checks because
their token cannot publish reports or write comments.

In **Settings → Environments → github-pages**, allow `refs/pull/*/merge` as a
deployment branch rule alongside `master`/`main` to enable PR publication.
Pushes to `master`/`main` and manual runs permitted by the environment continue
to deploy Pages.

This publisher owns the repository's entire Pages site. Use a dedicated report
repository if an existing Pages site must be preserved.

## Add the Pages action to an existing job

For pytest, include `allure-pytest` in your test requirements to produce `allure-results`.

```yaml
name: Test And Publish

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: write
  pages: write
  id-token: write

jobs:
  test-and-publish:
    runs-on: ubuntu-24.04
    environment:
      name: github-pages
      url: ${{ steps.deploy.outputs.page_url }}
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt
      - run: pytest --alluredir=allure-results

      - uses: aleksandr-kotlyar/allure-history-github/pages@2026.13.1
        id: report
        with:
          results-dir: allure-results
          environment: dev
          reports-to-keep: 30

      - uses: actions/configure-pages@v6
      - uses: actions/upload-pages-artifact@v5
        with:
          path: ${{ steps.report.outputs.public-dir }}
      - uses: actions/deploy-pages@v5
        id: deploy
```

The action restores history, creates an immutable report, updates `latest/`,
commits the retained `public/` tree to `gh-pages`, and returns its paths. The
following Pages steps upload and deploy that same tree.

## Use the complete reusable workflow

If tests run in a separate job, upload an artifact named `allure-results` with
`actions/upload-artifact@v7`, then call the reusable workflow:

```yaml
jobs:
  publish-allure-history:
    needs: tests
    permissions:
      contents: write
      pages: write
      id-token: write
    uses: aleksandr-kotlyar/allure-history-github/.github/workflows/allure-history.yml@2026.13.1
    with:
      environment: dev
      reports-to-keep: 30
```

Enable Pages with the `GitHub Actions` source and allow the publishing branch in
the `github-pages` environment. GitHub.com self repository references (`$/pages`)
ensure that the workflow uses the action from the selected workflow version.

## Publish a report to S3

Run this step after tests produce `allure-results/`. Configure AWS credentials
on the runner, for example via workload identity. For compatible storage set
`AWS_ENDPOINT_URL_S3` to its API endpoint. Use a dedicated prefix below the
bucket root and set `public-url` to the corresponding report URL.
No Pages deployment or Git push token is needed.

```yaml
- uses: aleksandr-kotlyar/allure-history-github/s3@2026.13.1
  id: report
  with:
    s3-uri: s3://reports/team/project
    public-url: https://reports.example.test/team/project
    group-path: dev/${{ github.event.repository.name }}/${{ github.ref_name }}
    reports-to-keep: '30'
- run: echo "$REPORT_URL"
  env:
    REPORT_URL: ${{ steps.report.outputs.report-url }}
```

The publisher shares the Pages generation and PR comment inputs below.
`pages-branch` and `pages-base-url` apply only to Pages. S3 also accepts
`public-title` (default `allure-history`) and `show-intro` (default `false`).
It restores group history and updates navigation incrementally. The local
`public-dir` contains a partial tree. For a CI artifact, retain
`allure-history-output.json` and the generated `job_<id>/` directory.

Use a clean workspace and unique numeric job IDs per group. The released
action shown above keeps the 30 highest IDs by default. Use one prefix and lock scope across publishers, avoid overlapping
prefixes and ensure the endpoint supports conditional writes and deletes.
See the [Core S3 contract](https://gitlab.com/aleksandr-kotlyar/allure-history-core/-/blob/2026.13.0/README.md#publishing-reports-to-s3).

On the development branch, the S3 action requires a matching `core-image`.
It passes `--report-name-format` even for `job` so the older pinned runtime
stops before it can delete reports. Remove `reports-to-keep` from the S3
step. Schedule cleanup separately for each namespace. Publications to the
same namespace serialize while different namespaces can run in parallel.

## Preview navigation for existing S3 reports

Use the same AWS setup. This action works without test results and leaves
reports in place. Review `public-dir` and `plan-path` before enabling
`publish: true`. Keep the entire navigation directory for recovery.

```yaml
- uses: aleksandr-kotlyar/allure-history-github/s3-index@2026.13.1
  with:
    s3-uri: s3://reports/team/project
    public-url: https://reports.example.test/team/project
    publish: 'false'
- uses: actions/upload-artifact@v7
  if: always()
  with:
    name: allure-navigation-${{ github.run_attempt }}
    path: allure-navigation/
    include-hidden-files: true
    retention-days: 30
```

On the development branch, use a matching `core-image` and set `index-path`
to a project or namespace to refresh that level alone. Use `/` for the root.
Add `recursive: 'true'` to include descendants. Omit both inputs to keep
the full-archive preview. `default-namespace` can change the selected
project's primary link. Only `publish: 'true'` applies changes.

To roll back navigation, stop writers, restore the publishing run's artifact
under `allure-navigation/` and run `allure-history-s3 rollback --plan allure-navigation/plan.json`
with the same Core image and AWS configuration. This cannot recover expired reports.

## Development inputs for Pages and S3

Use the development action or workflow with a matching `core-image`.
Core `2026.13.0` predates these settings. Keep all writers and maintenance
jobs on the same Core generation for a shared prefix.

| Input | Default | Purpose |
| --- | --- | --- |
| `default-namespace` | `master` | Target for the project's permanent `latest/` link. |
| `report-name-format` | `job` | `job_123`, `datetime` (UTC generation time) or `datetime-hash` (time plus the supplied SHA). |
| `upstream-sha` | empty | Full or short hexadecimal SHA, passed unchanged. If missing, `datetime-hash` falls back to `datetime` with a warning. |
| `upstream-created-at` | current UTC | ISO 8601 start time of the tested workflow for sorting. |
| `build-url`, `build-name` | current run | Executor link and label for the upstream test run. |

For a report such as `dev/app/main/2026-03-01_10-00-00-abc1234/`, use
these settings with the publisher.

```yaml
with:
  group-path: dev/app/main
  default-namespace: main
  report-name-format: datetime-hash
  upstream-sha: abc1234
```

Use a distinct job ID for each run. Retrying the same ID in a group
reuses its URL even after a format change. Use the `report-url` output
for links and `snapshot_dir` in `allure-history-output.json` for artifacts.

## Pages inputs and outputs

| Action input | Default | Purpose |
| --- | --- | --- |
| `core-image` | Tested Core digest | Override the runtime for this job only. |
| `results-dir` | `allure-results` | Results directory in the caller workspace. |
| `environment` | `dev` | Report environment folder. |
| `allure-version` | empty | Allure CLI version for Pages or S3, e.g. `2.42.0`. |
| `group-path` | empty | Custom relative report group; otherwise `environment/branch-slug`. |
| `pages-branch` | `gh-pages` | Persistent report/history storage branch. |
| `reports-to-keep` | `30` | Snapshots retained per group. |
| `job-id` | artifact or run ID | Optional snapshot ID; otherwise uses `.artifacts/jobid/jobid` or `GITHUB_RUN_ID`. |
| `pages-base-url` | inferred | Explicit base URL for a custom Pages domain. |
| `github-token` | `github.token` | Token with `contents: write` for storage pushes. |
| `comment-pr` | `false` | Enable a PR report comment; also requires `pull-requests: write`. |
| `pull-request-number` | empty | PR number to comment on. |

For Pages and S3 report generation, leave `allure-version` empty to use
the bundled CLI `2.46.2`. An exact `2.x.y` version different from the installed one
requires access to Maven Central. Core verifies the download and uses it
only for this report. Invalid versions and failed downloads stop publication.
Core `2026.13.0` requires at least one report. Pages keeps the newest reports
by time. With the development Core, `reports-to-keep: 0` keeps all reports.

The reusable workflow accepts the shared publishing inputs above, except
`results-dir`, `job-id`, and `github-token`. Instead, it downloads
`allure-results-artifact` (default `allure-results`) and optional
`job-id-artifact` (default `jobid`), and uses the caller's `GITHUB_TOKEN`.

| Action output | Purpose |
| --- | --- |
| `report-url` | Immutable URL of this run's report. |
| `public-dir` | Generated directory passed to `actions/upload-pages-artifact`. |

## Pages storage

```text
public/
  index.html
  <environment>/
    <branch-slug>/
      index.html
      latest/
      history/
      job_<id>/
```

Each run restores the branch's history, creates a new snapshot, refreshes the
`latest/` redirect, and applies retention. The persistent `gh-pages` branch is
created on the first run. Push access to that branch is required.

## Custom report groups

The action and reusable workflow accept `group-path`. Build it with GitHub
expressions; for example, in a browser matrix:

```yaml
with:
  group-path: ${{ github.event.repository.name }}/${{ matrix.browser }}/${{ github.ref_name }}
```

Core automatically creates this tree and places each `job_<id>/` inside its
group, alongside `history/` and `latest/`. Each exact path has independent history
and retention. Include the branch and project when they need separate histories.
Snapshot IDs must be unique in a group; publishing the same ID replaces that
snapshot. `$VARIABLE` strings are not expanded by the action; use expressions.

Omitting the input keeps `environment/branch-slug`. Changing it starts a new
group without moving existing reports. The path must be relative, with no
empty, `.` or `..` segments, backslashes, or reserved report/service names.
Spaces and Unicode are preserved and URL-encoded. See the
[Core group contract](https://github.com/aleksandr-kotlyar/allure-history-core#custom-report-groups)
for reserved names.

## Development

```bash
python3 -m pip install -r requirements.txt
pytest -m "not demo"
```

CI runs `./pages` against an isolated bare Git repository, then runs the workflow's
`$/pages` reference to verify a second report restores history.
It checks both immutable snapshots, Allure trends, persistent storage, and
returned outputs. The S3 smoke check publishes twice to Moto, verifies the
downloaded CLI in stored HTML, checks both snapshots, history and `latest/`, then
previews navigation. Successful runs on the allowed publishing branch also
deploy the demo.

The root `action.yml` mirrors `pages/action.yml` for the GitHub Marketplace
listing. Tests check that both files stay identical.

### Action versions

Use `YYYY.CORE.N` for new tags. The first two numbers identify the published
Core image `YYYY.CORE.0`. The Action counter starts at 1 for each Core version
and advances independently of the GitLab component. For example, Action
`2026.13.2` and component `2026.13.7` both use Core `2026.13.0`.

Before tagging, update `CHANGELOG.md` and prepare `release-notes/<tag>.md`.
Pin the Core digest in every action and the reusable Pages workflow.
The tag workflow runs tests and both smoke checks, verifies the GHCR
digest against the published Core version and adds `github-YYYY.CORE.N` to
the same manifest. Grant this repository Actions write access to the Core
package in GHCR. The release and job summary include the Core link and digest.
Existing tags keep their original meaning.

Core owns the runtime image and its registry publication. Releases of this
repository pin a tested Core digest; forks can use that image unchanged.

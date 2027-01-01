import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
S3_CONCURRENCY = """    concurrency:
      group: ${{ vars.ALLURE_HISTORY_S3_GROUP || 'allure-history-s3' }}
      queue: max"""


def test_pages_action_runs_pinned_public_core_image():
    action = (PROJECT_ROOT / "pages/action.yml").read_text(encoding="utf-8")

    # Marketplace requires root metadata; keep its contract and runtime identical.
    assert action == (PROJECT_ROOT / "action.yml").read_text(encoding="utf-8")

    assert "using: composite" in action
    assert "docker run --rm" in action
    assert "ALLURE_HISTORY_CORE_IMAGE: ${{ inputs.core-image }}" in action
    assert '"$ALLURE_HISTORY_CORE_IMAGE" /usr/local/bin/allure-history-github publish-job' in action
    assert re.search(
        r"default: ghcr\.io/aleksandr-kotlyar/allure-history-core"
        r"(?::\d{4}\.\d+\.\d+)?@sha256:[0-9a-f]{64}",
        action,
    )
    assert "/usr/local/bin/allure-history-github" in action
    assert "value: ${{ steps.report.outputs.report-url }}" in action
    assert "value: ${{ steps.report.outputs.public-dir }}" in action
    assert "GITHUB_TOKEN: ${{ inputs.github-token }}" in action
    assert "  allure-version:\n" in action
    assert "    ALLURE_HISTORY_CLI_VERSION: ${{ inputs.allure-version }}" in action
    assert "  group-path:\n" in action
    assert "    ALLURE_HISTORY_GROUP_PATH: ${{ inputs.group-path }}" in action
    assert "report-url:" in action
    assert "public-dir:" in action


def test_s3_readme_example_omits_pages_retention():
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    example = readme.split("- uses: aleksandr-kotlyar/allure-history-github/s3@", 1)[1].split("```", 1)[0]
    tag = example.splitlines()[0]
    assert (PROJECT_ROOT / "release-notes" / f"{tag}.md").is_file()
    assert "reports-to-keep:" not in example


def test_reusable_workflow_composes_its_own_action_and_pages():
    workflow = (PROJECT_ROOT / ".github/workflows/allure-history.yml").read_text(
        encoding="utf-8"
    )

    config, job = workflow.split("jobs:\n  publish-allure-history:\n")
    assert "id: report\n        uses: $/pages" in job
    assert "report-url: ${{ steps.report.outputs.report-url }}" in job
    assert "    outputs:\n      report-url:\n" in config
    assert "value: ${{ jobs.publish-allure-history.outputs.report-url }}" in config
    assert "          core-image: ${{ inputs.core-image }}" in workflow
    assert "      allure-version:\n" in workflow
    assert "          allure-version: ${{ inputs.allure-version }}" in workflow
    assert "      group-path:\n" in workflow
    assert "          group-path: ${{ inputs.group-path }}" in workflow
    assert "uses: actions/download-artifact@v8" in workflow
    assert "uses: actions/configure-pages@v6" in workflow
    assert "uses: actions/upload-pages-artifact@v5" in workflow
    assert "uses: actions/deploy-pages@v5" in workflow
    assert "name: github-pages-${{ github.run_attempt }}" in workflow
    assert "artifact_name: github-pages-${{ github.run_attempt }}" in workflow
    assert "path: ${{ steps.report.outputs.public-dir }}" in workflow
    assert "core-ref:" not in workflow
    assert "git clone" not in workflow
    assert "actions/setup-python" not in workflow
    assert "actions/setup-java" not in workflow
    assert "actions/setup-node" not in workflow


def test_project_ci_dogfoods_local_action_and_reusable_workflow():
    workflow = (PROJECT_ROOT / ".github/workflows/ci.yml").read_text(
        encoding="utf-8"
    )

    assert "uses: ./pages\n" in workflow
    assert "uses: $/pages\n" in workflow
    assert "uses: ./.github/workflows/allure-history.yml" in workflow
    assert "uses: ./s3\n" in workflow
    assert "needs: [test_gate, action_smoke, s3_smoke]" in workflow.split("  release_action:", 1)[1]
    assert "github.event_name != 'pull_request' ||" in workflow
    assert "github.event.pull_request.head.repo.full_name == github.repository" in workflow
    assert "comment-pr: ${{ github.event_name == 'pull_request' }}" in workflow
    assert "pull-request-number: ${{ github.event.pull_request.number || '' }}" in workflow
    assert "name: allure-results" in workflow
    assert "name: jobid" in workflow


def test_publishers_and_workflow_forward_the_same_namespace_and_run_metadata():
    workflow = (PROJECT_ROOT / ".github/workflows/allure-history.yml").read_text()
    s3_workflow = (PROJECT_ROOT / ".github/workflows/allure-history-s3.yml").read_text()
    pages = (PROJECT_ROOT / "pages/action.yml").read_text()
    s3 = (PROJECT_ROOT / "s3/action.yml").read_text()
    for name, env in (("default-namespace", "ALLURE_DEFAULT_NS"), ("report-name-format", "ALLURE_REPORT_NAME_FORMAT"),
                      ("upstream-sha", "ALLURE_UPSTREAM_SHA"), ("upstream-created-at", "ALLURE_UPSTREAM_CREATED_AT"),
                      ("build-name", "ALLURE_HISTORY_BUILD_NAME"), ("build-url", "ALLURE_HISTORY_BUILD_URL")):
        value = "${{ inputs." + name + " }}"
        for publisher in (workflow, s3_workflow):
            assert publisher.count(f"      {name}:\n") == 1
            assert publisher.count(f"          {name}:") == 1
            assert f"          {name}: {value}" in publisher
        for action in (pages, s3):
            assert f"  {name}:\n" in action and f"{env}: {value}" in action
        if not env.startswith("ALLURE_HISTORY_"):
            assert f"|{env}|" in pages


def test_s3_smoke_uses_action_defaults_for_both_reports():
    workflow = (PROJECT_ROOT / ".github/workflows/ci.yml").read_text()
    job = workflow.split("\n  s3_smoke:")[1].split("\n  publish_allure_history:")[0]
    assert job.count("uses: ./s3\n") == 1
    assert job.count("uses: $/s3\n") == 1
    assert S3_CONCURRENCY in job
    assert "cancel-in-progress: true" not in job
    assert "core-image:" not in job
    assert "docker build" not in job


def test_s3_workflow_queues_the_whole_archive_and_scopes_credentials_to_publish():
    workflow = (PROJECT_ROOT / ".github/workflows/allure-history-s3.yml").read_text()
    config, job = workflow.split("jobs:\n  publish:\n")
    assert S3_CONCURRENCY.replace("vars.", "inputs.concurrency-group || vars.") in job
    assert "cancel-in-progress: true" not in workflow
    before, publish = job.split("uses: $/s3\n")
    assert "uses: actions/download-artifact@v8" in before
    assert "name: ${{ inputs.allure-results-artifact }}" in before
    assert "path: allure-results" in before
    assert "secrets." not in before
    for secret in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        assert f"      {secret}:\n" in config.split("    secrets:\n")[1]
        assert secret + ": ${{ secrets." + secret + " }}" in publish
    for name in ("s3-uri", "public-url", "environment", "group-path", "job-id", "allure-version"):
        assert name + ": ${{ inputs." + name + " }}" in publish
    assert "report-url: ${{ steps.report.outputs.report-url }}" in job
    assert "value: ${{ jobs.publish.outputs.report-url }}" in config


def test_s3_examples_share_one_queue_for_publish_and_cleanup():
    readme = (PROJECT_ROOT / "README.md").read_text()
    direct = readme.split("### Direct S3 action and cleanup")[1].split("## Shared inputs")[0]
    publish, cleanup = direct.split("  cleanup:\n")
    for example in (publish, cleanup):
        assert S3_CONCURRENCY in example
    assert "allure-history-s3 cleanup" in cleanup and "--apply" in cleanup

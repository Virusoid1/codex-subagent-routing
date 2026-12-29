"""Structural checks for the routing skill package and its installation manifest."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from html.parser import HTMLParser
from typing import Any
from urllib.parse import unquote, urlparse

import pytest

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as tomllib


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "skills" / "codex-subagent-routing"
MANIFEST = ROOT / "scripts" / "install-manifest.json"

MINIMAL_FILES = {
    "SKILL.md",
    "LICENSE",
    "profiles/codex-personal.toml",
    "references/host-contracts.md",
    "references/profiles.md",
    "references/extensions.md",
}

EVALUATOR_TARGETS = {
    "scripts/evaluation/subagent_usage.py",
    "scripts/evaluation/index_snapshot.py",
    "scripts/evaluation/usage_data.py",
    "scripts/evaluation/usage_html.py",
    "scripts/evaluation/assets/usage-report.html",
    "scripts/evaluation/assets/usage-chart.js",
}

SKILL_FILE = PACKAGE / "SKILL.md"
PROFILES_REFERENCE = PACKAGE / "references" / "profiles.md"
CODEX_ROLE = PACKAGE / "assets" / "agents" / "codex" / "routing-contract-worker.toml"
CLAUDE_ROLE = PACKAGE / "assets" / "agents" / "claude-code" / "routing-contract-worker.md"
TASK_OUTCOME = PACKAGE / "assets" / "task-outcome.example.json"

FAMILY_NAMES = ("Luna", "Terra", "Sol", "Astra", "M4", "GLM")
OBJECTIVES = ("quality", "balanced", "efficiency")

README_H2_PAIRS = (
    ("Default routing", "默认路由策略"),
    ("What is included", "项目包含什么"),
    ("Automatic routing with AGENTS.md", "通过 AGENTS.md 自动使用路由"),
    ("Quick start", "快速开始"),
    ("Choose an objective", "选择目标"),
    ("Customize routing", "自定义路由"),
    ("Bundled model policy", "内置模型策略"),
    ("Evaluate routing", "评估路由"),
    ("Before you use it", "使用前须知"),
    ("Documentation", "文档导航"),
    ("License", "许可证"),
)


def markdown_without_fenced_code(text: str) -> str:
    lines: list[str] = []
    fence_char = ""
    fence_length = 0
    for line in text.splitlines():
        if not fence_char:
            opening = re.match(r" {0,3}(`{3,}|~{3,})", line)
            if opening:
                fence = opening.group(1)
                fence_char = fence[0]
                fence_length = len(fence)
                lines.append("")
                continue
            lines.append(line)
            continue

        lines.append("")
        closing = re.match(r" {0,3}(`{3,}|~{3,})[ \t]*$", line)
        if closing and closing.group(1)[0] == fence_char and len(closing.group(1)) >= fence_length:
            fence_char = ""
            fence_length = 0
    return "\n".join(lines)


def markdown_link_targets_text(text: str) -> list[tuple[str, str]]:
    text = markdown_without_fenced_code(text)
    targets: list[tuple[str, str]] = []
    for match in re.finditer(r"!?\[[^\]\n]*\]\(([^)\n]+)\)", text):
        raw = match.group(1).strip()
        if raw.startswith("<") and ">" in raw:
            raw = raw[1 : raw.index(">")]
        else:
            raw = raw.split(maxsplit=1)[0]
        parsed = urlparse(raw)
        if parsed.scheme or parsed.netloc:
            continue
        path = unquote(parsed.path)
        fragment = unquote(parsed.fragment)
        if path or fragment:
            targets.append((path, fragment))
    return targets


def package_files() -> set[str]:
    return {path.relative_to(PACKAGE).as_posix() for path in PACKAGE.rglob("*") if path.is_file()}


def manifest_entries() -> list[dict[str, str]]:
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert payload["version"] == 1
    return payload["files"]


def local_markdown_links_text(text: str) -> list[str]:
    return [path for path, _ in markdown_link_targets_text(text) if path]


def local_markdown_links(path: Path) -> list[str]:
    return local_markdown_links_text(path.read_text(encoding="utf-8"))


def _heading_slug(title: str) -> str:
    title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title)
    title = re.sub(r"`([^`]*)`", r"\1", title)
    title = re.sub(r"<[^>]+>", "", title)
    title = html.unescape(title).lower()
    title = re.sub(r"[^\w -]", "", title, flags=re.UNICODE).replace("_", "")
    return title.strip().replace(" ", "-")


class _HTMLAnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if value is not None and (name == "id" or (tag == "a" and name == "name")):
                self.anchors.add(value)


# Match repository ATX headings and single-line quoted HTML IDs, not general Markdown.
def markdown_anchor_ids(text: str) -> set[str]:
    visible_text = markdown_without_fenced_code(text)
    html_parser = _HTMLAnchorParser()
    html_parser.feed(visible_text)
    html_parser.close()
    anchors = html_parser.anchors
    used_heading_ids: set[str] = set()
    for line in visible_text.splitlines():
        heading = re.match(r" {0,3}#{1,6}[ \t]+(.+?)[ \t]*$", line)
        if not heading:
            continue
        title = re.sub(r"[ \t]+#+[ \t]*$", "", heading.group(1)).strip()
        slug = _heading_slug(title)
        if not slug:
            continue

        anchor = slug
        suffix = 0
        while anchor in used_heading_ids:
            suffix += 1
            anchor = f"{slug}-{suffix}"
        used_heading_ids.add(anchor)
        anchors.add(anchor)
    return anchors


def assert_markdown_links_resolve(doc: Path) -> None:
    for target_path, fragment in markdown_link_targets_text(doc.read_text(encoding="utf-8")):
        resolved = (doc.parent / target_path).resolve() if target_path else doc.resolve()
        assert resolved.is_file(), f"{doc}: {target_path}"
        if fragment and resolved.suffix.lower() in {".md", ".html", ".htm"}:
            anchors = markdown_anchor_ids(resolved.read_text(encoding="utf-8"))
            assert fragment in anchors, f"{doc}: missing anchor #{fragment} in {resolved}"


def markdown_h2s_text(text: str) -> list[str]:
    headings = []
    for line in markdown_without_fenced_code(text).splitlines():
        match = re.match(r" {0,3}##[ \t]+(.+?)[ \t]*$", line)
        if match:
            heading = re.sub(r"[ \t]+#+[ \t]*$", "", match.group(1)).strip()
            headings.append(heading)
    return headings


def assert_readme_h2_pairs(english: str, chinese: str) -> None:
    english_headings = markdown_h2s_text(english)
    chinese_headings = markdown_h2s_text(chinese)
    expected_english = [pair[0] for pair in README_H2_PAIRS]
    expected_chinese = [pair[1] for pair in README_H2_PAIRS]
    assert len(english_headings) == len(chinese_headings) == len(README_H2_PAIRS)
    assert english_headings == expected_english
    assert chinese_headings == expected_chinese


def frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "---"
    end = lines.index("---", 1)
    values: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


def test_skill_frontmatter_has_required_fields() -> None:
    metadata = frontmatter(PACKAGE / "SKILL.md")
    description = metadata["description"]

    assert metadata["name"] == "codex-subagent-routing"
    assert description
    assert len(description) <= 1024
    assert "<" not in description and ">" not in description
    assert "Codex" in description and "Claude Code" in description
    assert "delegation authorization" in description
    # Keep the plain scalar safe; quick_validate.py remains the full YAML check.
    assert ": " not in description
    assert " #" not in description


def test_manifest_covers_package_files_and_modes() -> None:
    entries = manifest_entries()
    targets = [entry["target"] for entry in entries]

    assert len(targets) == len(set(targets))
    assert set(targets) == package_files() | EVALUATOR_TARGETS
    assert {entry["target"] for entry in entries if entry["mode"] == "minimal"} == MINIMAL_FILES
    assert {
        entry["target"] for entry in entries if entry["mode"] == "full"
    } == set(targets) - MINIMAL_FILES
    for entry in entries:
        assert (ROOT / entry["source"]).is_file(), entry["source"]


def test_minimal_local_links_stay_in_minimal_package() -> None:
    pending = [PACKAGE / "SKILL.md"]
    seen: set[str] = set()
    linked_files: set[str] = set()

    while pending:
        path = pending.pop()
        relative = path.relative_to(PACKAGE).as_posix()
        if relative in seen:
            continue
        seen.add(relative)
        for target in local_markdown_links(path):
            resolved = (path.parent / target).resolve()
            assert resolved.is_relative_to(PACKAGE.resolve()), target
            assert resolved.is_file(), target
            linked = resolved.relative_to(PACKAGE).as_posix()
            assert linked in MINIMAL_FILES, linked
            linked_files.add(linked)
            if resolved.suffix == ".md":
                pending.append(resolved)

    assert seen | linked_files == {
        "SKILL.md",
        "profiles/codex-personal.toml",
        "references/host-contracts.md",
        "references/profiles.md",
        "references/extensions.md",
    }


def test_personal_policy_matches_documented_pool() -> None:
    policy = tomllib.loads(
        (PACKAGE / "profiles" / "codex-personal.toml").read_text(encoding="utf-8")
    )
    models = {model["id"]: model["efforts"] for model in policy["models"]}
    callers = {caller["id"]: caller["workers"] for caller in policy["callers"]}

    assert policy["schema_version"] == 1
    assert policy["id"] == "codex-personal"
    assert policy["host"] == "codex"
    assert policy["default_objective"] == "efficiency"
    assert models == {
        "gpt-6-luna": ["max"],
        "gpt-6.1-terra": ["medium", "high", "xhigh", "max"],
        "gpt-6.1-sol": ["max"],
        "gpt-6.2-sol": ["high", "xhigh"],
        "gpt-6.3-astra": ["medium", "high", "xhigh"],
        "ccs-minimax/MiniMax-M4": ["max"],
        "ccs-zhipu/glm-5.4": ["max"],
    }
    assert "gpt-6-sol" not in models
    assert callers == {
        "gpt-6-luna": ["gpt-6-luna"],
        "gpt-6.1-terra": ["gpt-6-luna", "gpt-6.1-terra"],
        "gpt-6.2-sol": ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.1-sol", "gpt-6.2-sol"],
        "gpt-6.2-astra": ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.1-sol", "gpt-6.2-sol"],
        "gpt-6.3-astra": [
            "gpt-6-luna", "gpt-6.1-terra", "gpt-6.1-sol", "gpt-6.2-sol", "gpt-6.3-astra",
            "ccs-minimax/MiniMax-M4", "ccs-zhipu/glm-5.4",
        ],
        "gpt-6.1-sol": ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.1-sol"],
        "gpt-6-astra": ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.1-sol"],
    }
    assert all("ultra" not in efforts for efforts in models.values() for effort in efforts)
    assert all(worker in models for workers in callers.values() for worker in workers)


def test_example_policy_is_inert_with_caller_only_terra_and_astra() -> None:
    example = tomllib.loads(
        (PACKAGE / "profiles" / "codex-custom.example.toml").read_text(encoding="utf-8")
    )
    models = {model["id"]: model["efforts"] for model in example["models"]}
    callers = {caller["id"]: caller["workers"] for caller in example["callers"]}

    assert example["schema_version"] == 1
    assert example["id"] != "codex-personal"
    assert example["host"] == "codex"
    assert example["default_objective"] == "balanced"
    assert models == {
        "gpt-6-luna": ["max"],
        "gpt-6.2-sol": ["high", "xhigh"],
    }
    assert callers == {
        "gpt-6-luna": ["gpt-6-luna"],
        "gpt-6.1-terra": ["gpt-6-luna"],
        "gpt-6.2-sol": ["gpt-6-luna", "gpt-6.2-sol"],
        "gpt-6.2-astra": ["gpt-6-luna", "gpt-6.2-sol"],
        "gpt-6.3-astra": ["gpt-6-luna", "gpt-6.2-sol"],
    }
    assert "gpt-6.1-terra" not in models
    assert not {"gpt-6.2-astra", "gpt-6.3-astra"} & models.keys()
    assert all("ultra" not in efforts for efforts in models.values() for effort in efforts)
    assert all(worker in models for workers in callers.values() for worker in workers)


def test_readmes_show_policy_ids_and_aligned_structure() -> None:
    readmes = [ROOT / "README.md", ROOT / "README.zh-CN.md"]
    texts = [path.read_text(encoding="utf-8") for path in readmes]

    policy = personal_policy()
    for model_id in policy_callers(policy).keys() | policy_models(policy).keys():
        assert all(model_id in text for text in texts)
    assert all("efficiency" in text for text in texts)
    assert all("ultra" in text for text in texts)
    assert_readme_h2_pairs(texts[0], texts[1])
    # The first link is the language switch; the remaining local targets align.
    assert local_markdown_links_text(texts[0])[1:] == local_markdown_links_text(texts[1])[1:]


@pytest.mark.parametrize("change", ["substitute", "reorder"])
def test_readme_h2_check_rejects_equal_count_changes(change: str) -> None:
    english = [pair[0] for pair in README_H2_PAIRS]
    chinese = [pair[1] for pair in README_H2_PAIRS]
    if change == "substitute":
        english[0] = "Unexpected section"
    else:
        english[0], english[1] = english[1], english[0]

    assert len(english) == len(chinese) == len(README_H2_PAIRS)
    with pytest.raises(AssertionError):
        assert_readme_h2_pairs(
            "\n".join(f"## {heading}" for heading in english),
            "\n".join(f"## {heading}" for heading in chinese),
        )


def test_markdown_link_targets_keep_paths_fragments_and_decode_percent_escapes() -> None:
    text = """
[same page](#quick%20start)
[other page](guide%20notes.md#custom%20id)
[path only](plain.md)
[external](https://example.com/page#ignored)
[mail](mailto:team@example.com#ignored)
"""

    assert markdown_link_targets_text(text) == [
        ("", "quick start"),
        ("guide notes.md", "custom id"),
        ("plain.md", ""),
    ]


def test_markdown_anchor_ids_ignore_fenced_examples_and_number_duplicate_headings() -> None:
    text = """
```markdown
# Not a target
<a id="also-not-a-target"></a>
```
# Real Heading
## Repeat
## Repeat
<a id="custom id"></a>
"""

    assert markdown_anchor_ids(text) == {
        "real-heading",
        "repeat",
        "repeat-1",
        "custom id",
    }


def test_heading_slug_uses_github_case_and_whitespace_rules() -> None:
    assert _heading_slug("Two  spaces") == "two--spaces"
    assert _heading_slug("Two\tspaces") == "twospaces"
    assert _heading_slug("Straße") == "straße"


def test_markdown_link_validator_rejects_missing_same_document_anchor(tmp_path: Path) -> None:
    doc = tmp_path / "same.md"
    doc.write_text("# Existing\n[missing](#not-here)\n", encoding="utf-8")

    with pytest.raises(AssertionError, match="not-here"):
        assert_markdown_links_resolve(doc)


def test_markdown_link_validator_rejects_missing_cross_document_anchor(tmp_path: Path) -> None:
    source = tmp_path / "source.md"
    target = tmp_path / "target.md"
    source.write_text("[missing](target.md#not-here)\n", encoding="utf-8")
    target.write_text("# Present\n", encoding="utf-8")

    with pytest.raises(AssertionError, match="not-here"):
        assert_markdown_links_resolve(source)


def test_markdown_link_validator_rejects_data_id_as_an_anchor(tmp_path: Path) -> None:
    doc = tmp_path / "data-id.md"
    doc.write_text('<span data-id="not-an-anchor"></span>\n[bad](#not-an-anchor)\n', encoding="utf-8")

    with pytest.raises(AssertionError, match="not-an-anchor"):
        assert_markdown_links_resolve(doc)


def test_markdown_link_validator_accepts_double_space_heading_anchor(tmp_path: Path) -> None:
    doc = tmp_path / "double-space.md"
    doc.write_text("## Two  spaces\n[correct](#two--spaces)\n", encoding="utf-8")

    assert_markdown_links_resolve(doc)


def test_markdown_link_validator_accepts_supported_local_targets(tmp_path: Path) -> None:
    source = tmp_path / "source.md"
    guide = tmp_path / "guide notes.md"
    source.write_text(
        """# Quick Start
## Repeated
## Repeated
<a id="custom id"></a>
[same](#quick-start)
[duplicate](#repeated-1)
[explicit](#custom%20id)
[cross](guide%20notes.md#details-1)
[path only](guide%20notes.md)
[external](https://example.com/missing#ignored)
""",
        encoding="utf-8",
    )
    guide.write_text("# Details\n## Details\n", encoding="utf-8")

    assert_markdown_links_resolve(source)


def test_public_markdown_local_links_resolve() -> None:
    docs = [
        ROOT / "README.md",
        ROOT / "README.zh-CN.md",
        ROOT / "README_Agents.md",
        ROOT / "CONTRIBUTING.md",
        ROOT / "SECURITY.md",
        ROOT / "AGENTS.md",
        ROOT / "eval" / "README.md",
        ROOT / "eval" / "docs" / "reports.md",
        *sorted((ROOT / "eval" / "docs" / "routing-evaluation-v1").glob("*.md")),
        *sorted(PACKAGE.rglob("*.md")),
    ]

    for doc in docs:
        assert_markdown_links_resolve(doc)


def skill_text() -> str:
    return SKILL_FILE.read_text(encoding="utf-8")


def profiles_reference_text() -> str:
    return PROFILES_REFERENCE.read_text(encoding="utf-8")


def personal_policy() -> dict[str, Any]:
    return tomllib.loads(
        (PACKAGE / "profiles" / "codex-personal.toml").read_text(encoding="utf-8")
    )


def custom_example_policy() -> dict[str, Any]:
    return tomllib.loads(
        (PACKAGE / "profiles" / "codex-custom.example.toml").read_text(encoding="utf-8")
    )


def policy_models(policy: dict[str, Any]) -> dict[str, list[str]]:
    return {model["id"]: model["efforts"] for model in policy["models"]}


def policy_callers(policy: dict[str, Any]) -> dict[str, list[str]]:
    return {caller["id"]: caller["workers"] for caller in policy["callers"]}


def documented_family_mapping(text: str) -> dict[str, str]:
    """Read the compact family/ID rows without depending on surrounding prose."""
    rows = re.findall(
        r"^\|\s*(Luna|Terra|Sol|Astra|M4|GLM)\s*\|\s*`([^`]+)`\s*\|\s*$",
        markdown_without_fenced_code(text),
        re.MULTILINE,
    )
    assert len(rows) == len(dict(rows)), "duplicate family mapping"
    return dict(rows)


def test_documented_family_names_map_to_pool_models() -> None:
    mapping = documented_family_mapping(profiles_reference_text())
    assert mapping == {
        "Luna": "gpt-6-luna",
        "Terra": "gpt-6.1-terra",
        "Sol": "gpt-6.2-sol",
        "Astra": "gpt-6.3-astra",
        "M4": "ccs-minimax/MiniMax-M4",
        "GLM": "ccs-zhipu/glm-5.4",
    }
    assert set(mapping.values()) | {"gpt-6.1-sol"} == set(policy_models(personal_policy()))
    assert "gpt-6.1-sol" in profiles_reference_text()


def test_family_mapping_rejects_duplicate_rows() -> None:
    with pytest.raises(AssertionError, match="duplicate"):
        documented_family_mapping("| Luna | `gpt-6-luna` |\n| Luna | `other` |")


def assert_no_nested_ceiling_escalation(policy: dict[str, Any]) -> None:
    models = policy_models(policy)
    callers = policy_callers(policy)
    assert all("ultra" not in efforts for efforts in models.values())
    for caller, workers in callers.items():
        for worker in workers:
            if worker in callers:
                assert set(callers[worker]) <= set(workers), (caller, worker)


def test_personal_callers_do_not_expand_ceilings_by_nesting() -> None:
    policy = personal_policy()
    assert_no_nested_ceiling_escalation(policy)
    callers = policy_callers(policy)
    for legacy in ("gpt-6.1-sol", "gpt-6-astra"):
        assert not {"gpt-6.2-sol", "gpt-6.2-astra"} & set(callers[legacy])
    assert {c for c, workers in callers.items() if "gpt-6.3-astra" in workers} == {"gpt-6.3-astra"}
    assert all("gpt-6.2-astra" not in workers for workers in callers.values())
    assert_no_nested_ceiling_escalation(custom_example_policy())


@pytest.mark.parametrize("mutation", ["nested", "ultra"])
def test_ceiling_checks_reject_escalation(mutation: str) -> None:
    policy = personal_policy()
    if mutation == "nested":
        next(c for c in policy["callers"] if c["id"] == "gpt-6.1-sol")["workers"].remove("gpt-6-luna")
    else:
        policy["models"][0]["efforts"].append("ultra")
    with pytest.raises(AssertionError):
        assert_no_nested_ceiling_escalation(policy)


def test_skill_routes_stay_inside_the_bundled_policy() -> None:
    text = skill_text()
    mapping = documented_family_mapping(profiles_reference_text())
    models = policy_models(personal_policy())

    families = set(re.findall(rf"\b({'|'.join(FAMILY_NAMES)})\b", text))
    assert families
    for family in families:
        assert family in mapping, f"{family} is not a documented pool family"
        assert mapping[family] in models, f"{family} is not in the bundled pool"

    pairs: set[tuple[str, str]] = set()
    for family, first, second in re.findall(
        r"\b(Luna|Terra|Sol|Astra|M4|GLM)/([a-z]+) or ([a-z]+)\b", text
    ):
        pairs.add((family, first))
        pairs.add((family, second))
    for family, effort in re.findall(r"\b(Luna|Terra|Sol|Astra|M4|GLM)/([a-z]+)\b", text):
        pairs.add((family, effort))

    assert pairs
    for family, effort in pairs:
        model_id = mapping[family]
        assert effort in models[model_id], f"{family}/{effort} is outside the policy"


def objective_routes(column: str) -> list[tuple[str, ...]]:
    text = profiles_reference_text()
    header = f"| {column} | `efficiency` | `balanced` | `quality` |"
    assert text.count(header) == 1
    table = text.split(header)[1].split("\n\n", 1)[0].strip().splitlines()
    routes = []
    for line in table[1:]:
        task, *choices = [cell.strip() for cell in line.strip("|").split("|")]
        assert task and len(choices) == len(OBJECTIVES)
        routes.append(tuple(choices))
    assert routes
    return routes


def test_personal_objective_matrix_covers_distinct_choices_within_the_pool() -> None:
    mapping = documented_family_mapping(profiles_reference_text())
    models = policy_models(personal_policy())
    routes = objective_routes("Decision")
    for choices in routes:
        for choice in choices:
            family, effort = choice.split("/")
            assert mapping[family].startswith("gpt-")
            assert effort in models[mapping[family]]
    # Same acceptance standard for exact work and costly, coupled decisions.
    assert ("Luna/max",) * 3 in routes
    assert ("Astra/xhigh",) * 3 in routes
    assert ("Terra/high", "Astra/medium", "Astra/high") in routes
    assert ("Astra/medium", "Astra/high", "Astra/high") in routes


def test_aggregate_routes_are_leaf_workers_with_a_native_fallback() -> None:
    policy = personal_policy()
    models, callers = policy_models(policy), policy_callers(policy)
    external = {"ccs-minimax/MiniMax-M4", "ccs-zhipu/glm-5.4"}
    assert external.isdisjoint(callers)
    assert {c for c, ws in callers.items() if external.intersection(ws)} == {"gpt-6.3-astra"}
    assert external.isdisjoint(policy_models(custom_example_policy()))

    mapping = documented_family_mapping(profiles_reference_text())
    assert all(models[model] == ["max"] for model in external)
    pairs = re.findall(r"\b(M4|GLM)/([a-z]+)\b", profiles_reference_text())
    assert {(mapping[family], effort) for family, effort in pairs} == {
        (model, "max") for model in external
    }

    # Fallback must still cover all three objectives with both providers absent.
    native = set(callers["gpt-6.3-astra"]) - external
    for choices in objective_routes("Decision"):
        assert all(mapping[pair.split("/")[0]] in native for pair in choices)
    assert "(references/profiles.md#external-model-fallback)" in skill_text()


def assert_standalone_objectives(text: str) -> None:
    clause = re.search(r"\bstandalone\b([^.;\n]+)", text)
    assert clause, "missing standalone objective invocation"
    # Stop at the next invocation syntax, while allowing commas between values.
    values = re.findall(r"`([^`]+)`", clause.group(1).split("`objective=", 1)[0])
    assert len(values) == len(OBJECTIVES)
    assert set(values) == set(OBJECTIVES)


@pytest.mark.parametrize(
    "clause",
    [
        "standalone `quality` or `balanced` after the skill name, `objective=<name>`.",
        "standalone `quality`, `balanced` or `efficent` after the skill name.",
    ],
)
def test_standalone_objectives_reject_missing_or_mistyped_values(clause: str) -> None:
    with pytest.raises(AssertionError):
        assert_standalone_objectives(clause)


def test_objective_vocabulary_is_consistent() -> None:
    objective_rows = re.findall(
        r"^\|\s*`(quality|balanced|efficiency)`\s*\|", skill_text(), re.MULTILINE
    )
    assert len(objective_rows) == len(OBJECTIVES)
    assert set(objective_rows) == set(OBJECTIVES)

    assert "`objective=<name>`" in skill_text()
    assert_standalone_objectives(skill_text())

    rows = [
        line
        for line in profiles_reference_text().splitlines()
        if line.startswith("| `default_objective`")
    ]
    assert len(rows) == 1
    documented = {
        token for token in re.findall(r"`([^`]+)`", rows[0]) if token != "default_objective"
    }
    assert documented == set(OBJECTIVES)

    for policy in (personal_policy(), custom_example_policy()):
        assert policy["default_objective"] in OBJECTIVES


def test_bundled_default_objective_is_documented() -> None:
    assert personal_policy()["default_objective"] == "efficiency"
    text = skill_text()
    assert re.search(r"`codex-personal`[^.]*default[^.]*`efficiency`", text)
    assert "../profiles/codex-personal.toml" in local_markdown_links_text(
        profiles_reference_text()
    )


def test_role_templates_stay_model_and_effort_unpinned() -> None:
    role = tomllib.loads(CODEX_ROLE.read_text(encoding="utf-8"))
    assert set(role) == {"name", "description", "developer_instructions"}
    assert "model" not in role
    assert "model_reasoning_effort" not in role

    metadata = frontmatter(CLAUDE_ROLE)
    assert set(metadata) == {"name", "description"}
    assert "model" not in metadata
    assert "effort" not in metadata


def test_task_outcome_example_uses_documented_assignment_kinds() -> None:
    record = json.loads(TASK_OUTCOME.read_text(encoding="utf-8"))

    assert record["schema_version"] == 1
    assignment = record["assignment"]
    assert set(assignment) == {"kind", "related_task_id", "evidence_ref"}
    # Documented kinds: references/evaluation.md.
    assert assignment["kind"] in {"initial", "new-work-package"}


def test_documented_collector_commands_avoid_bytecode_caches() -> None:
    """Running the collector must not add files to the installed skill tree."""
    installed_guide = (PACKAGE / "references" / "evaluation.md").read_text(
        encoding="utf-8"
    )
    commands = [
        line.strip()
        for line in installed_guide.splitlines()
        if line.strip().startswith("python ") and "subagent_usage.py" in line
    ]
    assert commands, "the installed guide must show how to run the collector"
    for command in commands:
        assert command.startswith("python -B "), command

    source_guide = (ROOT / "eval" / "README.md").read_text(encoding="utf-8")
    assert "`python -B`" in source_guide


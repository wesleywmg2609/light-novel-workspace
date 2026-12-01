import json
import shutil
import subprocess

import pytest

from scripts.cli import main
from scripts.config import ROOT
from scripts.importer import list_novels
from scripts.knowledge.templates import WORKFLOWS, instructions


def test_offline_cli_first_novel(workspace, tmp_path, capsys):
    path = tmp_path / "input.txt"
    path.write_text("Chapter 1\n放課後に約束した。\n", encoding="utf-8")
    assert main(["add", "--novel", "new-novel", "--title", "紙の星"]) == 0
    assert main(["import", "--novel", "new-novel", "--source", str(path)]) == 0
    assert main(["progress", "--novel", "new-novel", "--completed", "1"]) == 0
    assert main(["index", "--novel", "new-novel", "--rebuild"]) == 0
    capsys.readouterr()
    assert main(["search", "--novel", "new-novel", "--query", "約束"]) == 0
    hit = json.loads(capsys.readouterr().out)[0]
    assert hit["text"] == "放課後に約束した。"
    assert main(["validate", "--novel", "new-novel"]) == 0


@pytest.mark.parametrize("code, name, heading", [
    ("eng", "English", "Character Profile"),
    ("zh-cn", "Simplified Chinese", "角色档案"),
    ("zh-TW", "Traditional Chinese", "角色檔案"),
])
def test_analysis_guide_output_language(tmp_path, capsys, code, name, heading):
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    config["language"].update(preferred=code, fallback="eng")
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    assert main(["--config", str(path), "analysis-guide", "--workflow", "character"]) == 0
    output = capsys.readouterr().out
    assert f"Response language: {name}. Fallback: English." in output
    assert f"# {heading}\n" in output
    for workflow in WORKFLOWS:
        instructions(code, workflow)


def test_example_is_excluded_from_library(workspace):
    novel, _ = workspace
    example = novel.parent / ".example"
    example.mkdir()
    shutil.copyfile(novel / "metadata.json", example / "metadata.json")
    assert list_novels() == [novel.name]


def test_gitignore_private_content(tmp_path):
    git = shutil.which("git")
    if not git:
        pytest.skip("Git executable unavailable")
    shutil.copyfile(ROOT / ".gitignore", tmp_path / ".gitignore")
    subprocess.run([git, "init", "-q", str(tmp_path)], check=True)
    files = ["novels/sample/original/txt/1/source.txt", "novels/sample/processed/chapter.txt",
             "novels/sample/conversations/history.json", "novels/sample/reading-progress.json",
             "novels/.example/original/txt/1/source.txt", "novels/.example/metadata.json",
             "logs/app.log", ".env", "COOKIE", "test.db", "test.epub", ".venv/pyvenv.cfg"]
    result = subprocess.run([git, "-C", str(tmp_path), "check-ignore", "--", *files],
                            capture_output=True, text=True, check=True)
    assert result.stdout.splitlines() == files
    safe = ["novels/.gitkeep", "novels/.example/original/txt/1/.gitkeep",
            "novels/.example/exports/epub/.gitkeep", "logs/.gitkeep", ".env.example", "scripts/cli.py"]
    result = subprocess.run([git, "-C", str(tmp_path), "check-ignore", "--", *safe],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert not result.stdout

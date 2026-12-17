import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mausbox


def run(box, *argv):
    return mausbox.main(["--box", str(box), *argv])


def test_init_add_list_run(tmp_path, capsys):
    box = tmp_path / "box"
    assert run(box, "init") == 0
    assert (box / "box.json").exists()

    assert run(box, "add", "hello", "--type", "tool",
               "--cmd", f"{sys.executable} -c \"print('hi from box')\"",
               "--desc", "demo tool") == 0
    assert run(box, "add", "yuanyuan", "--type", "cat",
               "--cmd", f"{sys.executable} -c \"print('meow')\"") == 0

    assert run(box, "list") == 0
    out = capsys.readouterr().out
    assert "hello" in out and "yuanyuan" in out and "[cat]" in out

    assert run(box, "run", "hello") == 0
    assert "hi from box" in capsys.readouterr().out

    data = json.loads((box / "box.json").read_text(encoding="utf-8"))
    assert data["items"]["hello"]["runs"] == 1
    assert data["items"]["hello"]["last_exit_code"] == 0


def test_duplicate_and_missing(tmp_path):
    box = tmp_path / "box"
    run(box, "init")
    assert run(box, "add", "a", "--cmd", "echo 1") == 0
    assert run(box, "add", "a", "--cmd", "echo 2") == 1
    assert run(box, "add", "a", "--cmd", "echo 2", "--force") == 0
    assert run(box, "run", "nope") == 1
    assert run(box, "remove", "a") == 0
    assert run(box, "remove", "a") == 1


def test_types_filter(tmp_path, capsys):
    box = tmp_path / "box"
    run(box, "init")
    run(box, "add", "agent1", "--type", "agent", "--cmd", "echo a")
    run(box, "add", "tool1", "--type", "tool", "--cmd", "echo t")
    assert run(box, "list", "--type", "agent") == 0
    out = capsys.readouterr().out
    assert "agent1" in out and "tool1" not in out
    assert run(box, "types") == 0
    out = capsys.readouterr().out
    assert "agent: 1" in out and "tool: 1" in out

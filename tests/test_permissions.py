from scripts.agent.tool_executor import execute
from scripts.agent.tool_registry import Tool


def test_write_permissions_and_schema(workspace):
    _, cfg = workspace
    actions = []
    tool = Tool("write", "write a note", {"id": str}, ("id",), lambda id: actions.append(id), "write")
    assert "error" in execute(tool, {"id": "a"}, cfg, lambda *_: False)
    assert execute(tool, {"id": "a", "arbitrary": True}, cfg, lambda *_: True) == {"error": "Invalid tool arguments"}
    assert "error" in execute(tool, {"id": 12}, cfg, lambda *_: True)
    assert not actions
    execute(tool, {"id": "a"}, cfg, lambda *_: True)
    assert actions == ["a"]


def test_unknown_permission_is_denied(workspace):
    _, cfg = workspace
    tool = Tool("unsafe", "restricted", {}, (), lambda: None, "restricted")
    assert "error" in execute(tool, {}, cfg, lambda *_: True)


def test_enabled_network_tool_still_requires_confirm(workspace):
    _, cfg = workspace
    cfg["download"]["enabled"] = True
    actions = []
    tool = Tool("download", "cache a volume", {}, (), lambda: actions.append("cached"), "network")
    assert "error" in execute(tool, {}, cfg, lambda *_: False)
    assert not actions
    execute(tool, {}, cfg, lambda *_: True)
    assert actions == ["cached"]

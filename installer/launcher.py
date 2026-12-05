"""Windows packaged entry point for the MCP server and client registration."""

import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import NamedTemporaryFile

import tomlkit

from install import NAME, desktop_config_path


def client_configs():
    home = Path.home()
    codex_home = Path(os.environ.get("CODEX_HOME") or home / ".codex")
    return (
        ("Claude Desktop", desktop_config_path(), "mcpServers"),
        ("Claude Code", home / ".claude.json", "mcpServers"),
        ("Codex Desktop / CLI", codex_home / "config.toml", "mcp_servers"),
        ("Gemini CLI", home / ".gemini" / "settings.json", "mcpServers"),
        ("Google Antigravity Desktop / CLI", home / ".gemini" / "config" / "mcp_config.json", "mcpServers"),
    )


def update_config(path, section, entry, remove):
    is_toml = section == "mcp_servers"
    exists = path.exists()
    if remove and not exists:
        return False

    original = path.read_text(encoding="utf-8-sig") if exists else ""
    if is_toml:
        config = tomlkit.parse(original)
    else:
        config = json.loads(original) if original.strip() else {}
    if not isinstance(config, dict):
        raise ValueError("Expected a settings object")

    servers = config.get(section, {})
    if not isinstance(servers, dict):
        raise ValueError(f"Expected {section} to be a settings object")
    previous = servers.get(NAME)
    if remove:
        if previous != entry:
            return False
        del servers[NAME]
    else:
        if previous == entry:
            return False
        if section not in config:
            config[section] = tomlkit.table() if is_toml else {}
        config[section][NAME] = entry

    contents = tomlkit.dumps(config) if is_toml else json.dumps(config, ensure_ascii=False, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if exists:
        shutil.copy2(path, path.with_name(path.name + ".bimon-vworld.bak"))
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        pending = Path(handle.name)
        try:
            handle.write(contents)
            handle.close()
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)
    return True


def register_clients(executable, remove=False, *, args=None, report_dir=None):
    entry = {"command": str(executable), "args": args or []}
    lines = []
    failed = False
    for label, path, section in client_configs():
        try:
            changed = update_config(path, section, entry, remove)
            status = ("Removed" if remove else "Registered") if changed else "Unchanged"
        except (OSError, ValueError, TypeError) as exc:
            failed = True
            status = f"Failed ({type(exc).__name__})"
        lines.append(f"{label}: {status} [{path}]")

    report = "\n".join(lines) + "\n"
    (report_dir or executable.parent).joinpath("registration.log").write_text(report, encoding="utf-8")
    return int(failed)


def run_stdio():
    from server import mcp

    original_stdin, original_stdout = sys.stdin, sys.stdout
    # FastMCP re-wraps these buffers; keep PyInstaller's original streams open.
    with (os.fdopen(os.dup(original_stdin.fileno()), "r", encoding="utf-8") as stdin,
          os.fdopen(os.dup(original_stdout.fileno()), "w", encoding="utf-8") as stdout):
        sys.stdin, sys.stdout = stdin, stdout
        try:
            mcp.run()
        finally:
            sys.stdin, sys.stdout = original_stdin, original_stdout


if __name__ == "__main__":
    if sys.argv[1:] in (["--register"], ["--unregister"]):
        raise SystemExit(register_clients(Path(sys.executable).resolve(), sys.argv[1] == "--unregister"))

    run_stdio()

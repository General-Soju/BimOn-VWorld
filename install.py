"""BimOn-VWorld MCP 설치기 — Claude Desktop, Claude Code, Codex CLI, Gemini CLI 자동 등록.

제작: JungGeun Park (소주장군) · https://github.com/General-Soju · BimOn AI 제품군
연락: sojunbeer119@gmail.com · YouTube https://www.youtube.com/@GeneralSoju

하는 일:
  1) Claude Desktop 설정(claude_desktop_config.json)의 mcpServers 에 'BimOn-VWorld' 등록(병합·백업)
  2) Claude Code(CLI)에 등록 — `claude mcp add BimOn-VWorld -s user` 시도, 실패 시 ~/.claude.json 병합
  3) Codex CLI와 Gemini CLI의 사용자 범위에 등록
  4) config.json 이 없으면 예시에서 생성(API 키는 비움) → 사용자가 키 입력
서버 명령은 '현재 파이썬 실행파일 + server.py 절대경로'로 구성한다(PATH 의존 없음).

사용:
  python install.py            # 설치(등록)
  python install.py --dry-run  # 변경 없이 무엇을 할지 출력
  python install.py --uninstall

API 키는 이 스크립트/저장소 어디에도 포함하지 않는다. 설치 후 config.json 에 직접 입력.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

NAME = "BimOn-VWorld"
AUTHOR = "JungGeun Park (소주장군)"
AUTHOR_CONTACT = "github.com/General-Soju · youtube.com/@GeneralSoju · sojunbeer119@gmail.com"
PRODUCT = "BimOn AI 제품군"
REPO = Path(__file__).resolve().parent
SERVER = REPO / "server.py"
CONFIG = REPO / "config.json"
CONFIG_EXAMPLE = REPO / "config.example.json"
PYTHON = sys.executable
CLAUDE_JSON = Path.home() / ".claude.json"   # Claude Code user 설정


def desktop_config_path() -> Path:
    """OS별 Claude Desktop 설정 파일 경로."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", str(Path.home() / "AppData/Roaming")))
        return base / "Claude" / "claude_desktop_config.json"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Claude/claude_desktop_config.json"
    return Path.home() / ".config/Claude/claude_desktop_config.json"


def server_entry() -> dict:
    return {"command": PYTHON, "args": [str(SERVER)]}


def _load_json(path: Path) -> dict | None:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _write_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))  # 백업
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def merge_mcp(path: Path, dry: bool) -> str:
    """JSON 설정 파일의 mcpServers.<NAME> 을 server_entry로 병합."""
    data = _load_json(path)
    if data is None:
        return f"건너뜀(JSON 파싱 실패, 수동 확인 필요): {path}"
    if dry:
        exists = NAME in data.get("mcpServers", {})
        return f"[dry-run] {path}\n              mcpServers.{NAME} {'갱신' if exists else '추가'} 예정"
    data.setdefault("mcpServers", {})[NAME] = server_entry()
    _write_json(path, data)
    return f"등록 완료: {path}"


def remove_mcp(path: Path, dry: bool = False) -> str:
    data = _load_json(path)
    if not data or NAME not in data.get("mcpServers", {}):
        return f"미등록(변경 없음): {path}"
    if dry:
        return f"[dry-run] 제거 예정: {path}"
    del data["mcpServers"][NAME]
    _write_json(path, data)
    return f"제거 완료: {path}"


def _claude_cli() -> str | None:
    return shutil.which("claude") or shutil.which("claude.cmd")


def register_cli(dry: bool) -> str:
    """Claude Code(CLI) 등록 — claude mcp add 우선, 실패 시 ~/.claude.json 병합."""
    claude = _claude_cli()
    if claude:
        if dry:
            return (f"[dry-run] claude mcp add {NAME} -s user -- "
                    f"\"{PYTHON}\" \"{SERVER}\"")
        subprocess.run([claude, "mcp", "remove", NAME, "-s", "user"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")  # 멱등성
        r = subprocess.run([claude, "mcp", "add", NAME, "-s", "user", "--",
                            PYTHON, str(SERVER)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return "등록 완료(CLI): claude mcp add -s user"
        err = (r.stderr or r.stdout or "").strip().splitlines()
        hint = err[-1][:120] if err else "원인 불명"
        return f"claude mcp add 실패({hint}) → JSON 폴백: {merge_mcp(CLAUDE_JSON, dry)}"
    return merge_mcp(CLAUDE_JSON, dry)


def unregister_cli(dry: bool = False) -> str:
    claude = _claude_cli()
    if claude:
        if dry:
            return f"[dry-run] claude mcp remove {NAME} -s user"
        r = subprocess.run([claude, "mcp", "remove", NAME, "-s", "user"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return "제거 완료(CLI): claude mcp remove -s user"
    return remove_mcp(CLAUDE_JSON, dry)


def manage_cli(client: str, arguments: list[str], dry: bool) -> str:
    """설치된 CLI로 사용자 MCP 설정을 갱신한다."""
    executable = shutil.which(client) or shutil.which(f"{client}.cmd")
    if not executable:
        return f"건너뜀: {client} 명령을 찾을 수 없음"
    command = [executable, "mcp", *arguments]
    if dry:
        return f"[dry-run] {subprocess.list2cmdline(command)}"
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"실패: {exc}"
    output = (result.stderr if result.returncode else result.stdout).strip()
    if result.returncode:
        return f"실패(종료 코드 {result.returncode}): {output or result.stdout.strip()}"
    return output or ("등록 완료" if arguments[0] == "add" else "제거 완료")


def ensure_config() -> str:
    """config.json 이 없으면 예시에서 생성(키는 비움)."""
    if CONFIG.exists():
        return f"이미 존재(유지): {CONFIG}"
    if CONFIG_EXAMPLE.exists():
        shutil.copy2(CONFIG_EXAMPLE, CONFIG)
    else:
        CONFIG.write_text(json.dumps(
            {"vworld_key": "여기에_발급받은_VWorld_API_키를_붙여넣기"},
            ensure_ascii=False, indent=2), encoding="utf-8")
    return f"생성됨(키 비움): {CONFIG}"


def check_deps() -> list[str]:
    missing = []
    for mod in ("mcp", "requests", "pyproj", "shapely"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    return missing


def print_key_guide():
    print("\n" + "=" * 64)
    print("  설치 후 할 일 — V-World API 키 입력")
    print("=" * 64)
    print(f"  1) 다음 파일을 열어 키를 입력하세요:")
    print(f"       {CONFIG}")
    print(f'       → "vworld_key": "여기에_..."  부분을 발급받은 키로 교체')
    print(f"     (또는 환경변수 VWORLD_API_KEY 설정 — config.json 보다 우선)")
    print(f"  2) 키 발급: https://www.vworld.kr/dev/v4api.do")
    print(f"     ⚠️ Data API는 Referer가 필요합니다(클라이언트가 자동 첨부).")
    print(f"  3) 등록한 MCP 클라이언트를 재시작하면 'BimOn-VWorld' 도구가 보입니다.")
    print("=" * 64)


def main() -> int:
    dry = "--dry-run" in sys.argv
    uninstall = "--uninstall" in sys.argv

    print(f"BimOn-VWorld MCP {'제거' if uninstall else '설치'}{' (dry-run)' if dry else ''}  ·  {PRODUCT}")
    print(f"  제작   : {AUTHOR}")
    print(f"           {AUTHOR_CONTACT}")
    print(f"  server : {SERVER}")
    print(f"  python : {PYTHON}\n")

    if not SERVER.exists():
        print(f"[오류] server.py 를 찾을 수 없습니다: {SERVER}")
        return 1

    if uninstall:
        print("  Claude Desktop:", remove_mcp(desktop_config_path(), dry))
        print("  Claude Code   :", unregister_cli(dry))
        print("  Codex CLI     :", manage_cli("codex", ["remove", NAME], dry))
        print("  Gemini CLI    :", manage_cli("gemini", ["remove", "--scope", "user", NAME], dry))
        print("\nAPI 키 설정 파일(config.json) 보존")
        return 0

    missing = check_deps()
    if missing:
        print(f"[경고] 미설치 패키지: {', '.join(missing)}")
        print(f"       먼저 실행: \"{PYTHON}\" -m pip install -r requirements.txt\n")

    print("  Claude Desktop:", merge_mcp(desktop_config_path(), dry))
    print("  Claude Code   :", register_cli(dry))
    print("  Codex CLI     :", manage_cli("codex", ["add", NAME, "--", PYTHON, str(SERVER)], dry))
    print("  Gemini CLI    :", manage_cli("gemini", ["add", "--scope", "user", "--transport", "stdio",
                                                    NAME, PYTHON, str(SERVER)], dry))
    print("  Config        :", "(dry-run: 생략)" if dry else ensure_config())

    if not dry:
        print_key_guide()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

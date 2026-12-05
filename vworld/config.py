"""V-World API 설정. 환경변수가 config.json보다 우선한다."""
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

BASE_DIR = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
            else Path(__file__).resolve().parent.parent)
CONFIG_PATH = BASE_DIR / "config.json"
API_GUIDE_URL = "https://www.vworld.kr/dev/v4api.do"
ENV_VAR = "VWORLD_API_KEY"
REFERER_ENV_VAR = "VWORLD_REFERER"
DEFAULT_REFERER = "http://localhost"


class MissingApiKey(RuntimeError):
    """V-World API 키가 설정되지 않았다."""


class ConfigError(ValueError):
    """키를 노출하지 않는 사용자용 설정 오류."""


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _read_config() -> dict:
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        raise ConfigError("config.json을 읽을 수 없습니다. 파일과 JSON 형식을 확인하세요.") from None
    if not isinstance(data, dict):
        raise ConfigError("config.json은 JSON 객체여야 합니다.")
    return data


def _read_setting(*names: str) -> str:
    try:
        data = _read_config()
    except ConfigError:
        return ""
    for name in names:
        value = data.get(name)
        if isinstance(value, str) and value.strip() and not value.strip().startswith("여기에"):
            return value.strip()
    return ""


def get_api_key() -> str | None:
    return _env(ENV_VAR) or _read_setting("vworld_key", "apiKey", "key") or None


def api_key_source() -> str | None:
    if _env(ENV_VAR):
        return ENV_VAR
    if get_api_key():
        return "config.json"
    return None


def get_referer() -> str:
    return _env(REFERER_ENV_VAR) or _read_setting("referer", "domain") or DEFAULT_REFERER


def require_api_key() -> str:
    key = get_api_key()
    if not key:
        raise MissingApiKey("V-World API 키 미설정. BimOn-VWorld 연결 관리자 또는 "
                            f"{ENV_VAR}에서 설정하세요.")
    return key


def save_settings(*, key: str | None = None, referer: str | None = None) -> None:
    """None은 기존 값 유지, 빈 Referer는 로컬 설정 삭제. 다른 설정은 그대로 둔다."""
    data = _read_config()
    if key is not None:
        key = key.strip()
        if not key or key.startswith("여기에") or any(c.isspace() or ord(c) < 32 for c in key):
            raise ConfigError("공백 없는 실제 발급 키를 입력하세요.")
        data["vworld_key"] = key
        data.pop("apiKey", None)
        data.pop("key", None)
    if referer is not None:
        referer = referer.strip()
        if referer:
            try:
                parts = urlsplit(referer)
                _ = parts.port
                if (parts.scheme not in ("http", "https") or not parts.hostname
                        or parts.username is not None or parts.path not in ("", "/")
                        or "?" in referer or "#" in referer
                        or any(c.isspace() or not 32 <= ord(c) < 127 for c in referer)):
                    raise ValueError
            except ValueError:
                raise ConfigError("등록된 도메인을 https://example.com 형태로 입력하세요.") from None
            data["referer"] = referer.rstrip("/")
        else:
            data.pop("referer", None)
        data.pop("domain", None)
    if key is None and referer is None:
        return

    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=CONFIG_PATH.parent,
                                         prefix="config.json.", suffix=".tmp", delete=False) as handle:
            tmp = Path(handle.name)
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        tmp.replace(CONFIG_PATH)
    except OSError:
        raise ConfigError("설정 파일을 저장하지 못했습니다. 폴더의 쓰기 권한을 확인하세요.") from None
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)

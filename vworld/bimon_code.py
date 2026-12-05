"""BimOn-Code(Kor_Law) 법규 엔진 브리지.

마스터플랜상 BimOn-Code는 별도 MCP지만, Phase 1 E2E 검증을 위해 법규 계산 로직
(`calculate_maximum_far`의 핵심 `_far_result`)을 직접 재사용한다(로직 중복 방지).

Kor_Law 소스 경로는 환경변수 KOR_LAW_SRC로 덮어쓸 수 있고, 기본값은 형제 폴더
../Kor_Law/src 다.
"""
import os
import sys
from pathlib import Path

_DEFAULT_SRC = Path(__file__).resolve().parent.parent.parent / "Kor_Law" / "src"
KOR_LAW_SRC = Path(os.environ.get("KOR_LAW_SRC", str(_DEFAULT_SRC)))

_mcp_server = None


class BimOnCodeUnavailable(RuntimeError):
    pass


def _load():
    global _mcp_server
    if _mcp_server is not None:
        return _mcp_server
    if not KOR_LAW_SRC.exists():
        raise BimOnCodeUnavailable(
            f"BimOn-Code 소스를 찾지 못했습니다: {KOR_LAW_SRC}\n"
            f"  환경변수 KOR_LAW_SRC 로 Kor_Law/src 경로를 지정하세요."
        )
    if str(KOR_LAW_SRC) not in sys.path:
        sys.path.insert(0, str(KOR_LAW_SRC))
    try:
        import mcp_server  # noqa: 임포트 시 zoning 데이터 로드(부수효과 허용)
    except Exception as exc:  # noqa
        raise BimOnCodeUnavailable(f"BimOn-Code 로드 실패: {exc}") from exc
    _mcp_server = mcp_server
    return _mcp_server


def far_envelope(land_area: float, zone_type: str,
                 region: str = "서울특별시", downtown: bool = False) -> dict:
    """대지면적·용도지역 → 건폐율·용적률 봉투 면적(근거 조문 포함).

    Kor_Law의 `_far_result`를 그대로 호출한다.
    """
    m = _load()
    return m._far_result(land_area, zone_type, region, downtown)

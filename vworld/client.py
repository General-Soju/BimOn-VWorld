"""V-World 오픈API 저수준 HTTP 클라이언트.

엔드포인트 공통: https://api.vworld.kr/req/<service>
  - address : Geocoder API (주소→좌표)
  - data    : Data API (GetFeature/GetFeatureInfo, GeoJSON)
  - search  : Search API

저장금지 원칙: 응답은 메모리로만 반환하며 디스크에 캐싱하지 않는다.
"""
import requests

from . import config

BASE_URL = "https://api.vworld.kr/req"
DEFAULT_TIMEOUT = 20  # 초


class VWorldError(RuntimeError):
    """V-World 요청/응답 처리 실패."""


def request(service: str, params: dict, timeout: int = DEFAULT_TIMEOUT) -> dict:
    """V-World 오픈API를 호출하고 JSON(dict)을 반환한다.

    service: "address" | "data" | "search" 등 엔드포인트 경로.
    params : 서비스별 요청 파라미터. key/format은 여기서 주입한다.
    """
    query = {"key": config.require_api_key(), "format": "json"}
    query.update(params)
    url = f"{BASE_URL}/{service}"
    # Data API는 Referer가 없으면 INCORRECT_KEY로 거부 → 모든 요청에 Referer를 보낸다.
    headers = {"Referer": config.get_referer()}
    try:
        resp = requests.get(url, params=query, headers=headers, timeout=timeout)
    except requests.RequestException as exc:
        raise VWorldError(f"V-World 요청 실패({service}): {exc}") from exc

    if resp.status_code != 200:
        raise VWorldError(f"V-World HTTP {resp.status_code}({service}): {resp.text[:300]}")

    try:
        return resp.json()
    except ValueError as exc:
        raise VWorldError(
            f"V-World 응답 JSON 파싱 실패({service}): {resp.text[:300]}"
        ) from exc

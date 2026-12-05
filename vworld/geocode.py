"""V-World Geocoder API 2.0 — 주소 → 좌표.

엔드포인트: https://api.vworld.kr/req/address
요청: service=address, request=getCoord, version=2.0, type=PARCEL|ROAD, address, crs, key
응답: response.result.point.{x, y} (요청 crs 기준), response.refined.text(정제 주소)
"""
from . import client, crs


def geocode(address: str, addr_type: str = "PARCEL",
            out_crs: str = crs.WGS84) -> dict:
    """주소를 좌표로 변환한다(파이프라인 진입점).

    address  : 지번주소(PARCEL) 또는 도로명주소(ROAD) 문자열
    addr_type: "PARCEL"(지번) | "ROAD"(도로명)
    out_crs  : 응답 좌표계(기본 WGS84 경위도)

    반환(성공): {ok: True, x, y, crs, x_5186, y_5186, matched_address, raw}
    반환(실패): {ok: False, status, error, ...}
    """
    addr_type = (addr_type or "PARCEL").upper()
    if addr_type not in ("PARCEL", "ROAD"):
        raise ValueError("addr_type 은 'PARCEL' 또는 'ROAD' 여야 합니다.")

    data = client.request("address", {
        "service": "address",
        "request": "getCoord",
        "version": "2.0",
        "crs": out_crs,
        "type": addr_type,
        "address": address,
        "refine": "true",
        "simple": "false",
    })

    resp = data.get("response", {})
    status = resp.get("status")
    if status != "OK":
        return {
            "ok": False, "address": address, "type": addr_type,
            "status": status,
            "error": resp.get("error") or f"지오코딩 실패(status={status})",
            "raw": resp,
        }

    point = resp.get("result", {}).get("point", {})
    try:
        x = float(point["x"])
        y = float(point["y"])
    except (KeyError, TypeError, ValueError) as exc:
        return {"ok": False, "address": address, "type": addr_type,
                "status": status, "error": f"좌표 파싱 실패: {exc}", "raw": resp}

    # 내부 표준 TM(EPSG:5186) 좌표를 함께 제공 — 기하 계산은 미터 평면에서.
    x5186, y5186 = crs.to_internal(x, y, src=out_crs)

    refined = resp.get("refined") or {}
    matched = refined.get("text") if isinstance(refined, dict) else None

    return {
        "ok": True, "address": address, "type": addr_type, "status": status,
        "x": x, "y": y, "crs": out_crs,
        "x_5186": x5186, "y_5186": y5186,
        "matched_address": matched,
        "raw": resp,
    }

"""대지 통합 조회 — 주소 한 건 → 용도지역·대지경계·면적 → 법규 봉투 면적.

마스터플랜 Phase 1의 산출물: 대지 → 봉투 면적(건폐율·용적률).
저장금지 원칙에 따라 모든 조회는 실시간이며 결과는 호출자에게 반환만 한다.
"""
from . import dataapi, geocode


def site_summary(address: str, addr_type: str = "ROAD") -> dict:
    """주소 → 좌표 → 용도지역·대지경계·면적을 한 번에 조회한다(법규 계산 전 단계)."""
    g = geocode.geocode(address, addr_type=addr_type)
    if not g.get("ok"):
        return {"ok": False, "stage": "geocode", "error": g.get("error"), "detail": g}

    lon, lat = g["x"], g["y"]
    parcel = dataapi.parcel_at(lon, lat)
    zone = dataapi.usezone_at(lon, lat)

    return {
        "ok": True,
        "address": address,
        "matched_address": g.get("matched_address"),
        "point_wgs84": {"lon": lon, "lat": lat},
        "point_5186": {"x": g["x_5186"], "y": g["y_5186"]},
        "용도지역": zone.get("용도지역"),
        "용도지역_대분류": zone.get("대분류"),
        "sido": zone.get("sido"),
        "sigg": zone.get("sigg"),
        "대지면적_㎡": parcel.get("area_m2"),
        "pnu": parcel.get("pnu"),
        "jibun": parcel.get("jibun"),
        "boundary_geojson": parcel.get("geometry"),  # WGS84 MultiPolygon
        "_parcel_ok": parcel.get("ok"),
        "_zone_ok": zone.get("ok"),
    }


def site_envelope(address: str, addr_type: str = "ROAD",
                  downtown: bool = False) -> dict:
    """주소 → 용도지역·면적 → BimOn-Code 봉투 면적(건폐율·용적률)까지 E2E.

    마스터플랜 Phase 1 종착점. region은 대지의 sido를 사용한다.
    """
    summary = site_summary(address, addr_type=addr_type)
    if not summary.get("ok"):
        return summary

    zone_type = summary.get("용도지역")
    area = summary.get("대지면적_㎡")
    region = summary.get("sido") or "서울특별시"

    if not zone_type:
        return {**summary, "ok": False, "stage": "usezone",
                "error": "용도지역을 확인하지 못해 봉투 면적을 계산할 수 없습니다."}
    if not area:
        return {**summary, "ok": False, "stage": "parcel",
                "error": "대지면적을 확인하지 못해 봉투 면적을 계산할 수 없습니다."}

    # 법규 엔진(Kor_Law) 결합은 이 경로에서만 지연 임포트 — 순수 데이터 경로(site_summary)는 무결합.
    from . import bimon_code
    far = bimon_code.far_envelope(area, zone_type, region=region, downtown=downtown)
    return {**summary, "법규봉투": far}

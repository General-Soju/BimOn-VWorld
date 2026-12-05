"""V-World Data API 2.0 — GetFeature(GeoJSON 형태).

엔드포인트: https://api.vworld.kr/req/data
요청: service=data, request=GetFeature, data=<레이어>, geomFilter(WKT), crs, size, key
응답: response.result.featureCollection.features[].{geometry, properties}

레이어 코드:
  - LP_PA_CBND_BUBUN : 연속지적도(필지) — 대지경계·지번·면적
  - LT_C_UQ111/112/113/114 : 용도지역(도시/관리/농림/자연환경보전) 대분류
  - LT_C_UQ121/123/124/125/128/129, LT_C_UD801 : 지역지구 오버레이(경관·고도·방화 등)
  - LT_C_BLDGINFO : 건물통합정보(층수·높이·건축면적·용도) — 라이브 검증
"""
import math

from . import client, crs, geometry

# 레이어 코드 상수
LAYER_CADASTRE = "LP_PA_CBND_BUBUN"          # 연속지적도(필지)
LAYER_USE_ZONE = {                            # 용도지역 대분류
    "도시지역": "LT_C_UQ111",
    "관리지역": "LT_C_UQ112",
    "농림지역": "LT_C_UQ113",
    "자연환경보전지역": "LT_C_UQ114",
}
LAYER_DISTRICTS = {                           # 지역지구 오버레이(uname 동일 스키마)
    "경관지구": "LT_C_UQ121",
    "고도지구": "LT_C_UQ123",
    "방화지구": "LT_C_UQ124",
    "방재지구": "LT_C_UQ125",
    "취락지구": "LT_C_UQ128",
    "개발진흥지구": "LT_C_UQ129",
    "개발제한구역": "LT_C_UD801",
}
LAYER_BLDGINFO = "LT_C_BLDGINFO"              # 건물통합정보
FLOOR_HEIGHT_M = 3.3                          # height 결측 시 층수→높이 추정 가정 층고


def _to_int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def _to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def point_wkt(lon: float, lat: float) -> str:
    """POINT WKT 생성. crs=EPSG:4326이면 (경도 위도) 순서."""
    return f"POINT({lon} {lat})"


def get_feature(data_layer: str, geom_filter: str,
                crs_code: str = crs.WGS84, size: int = 10,
                attr_filter: str | None = None,
                columns: str | None = None,
                geometry: bool = True) -> dict:
    """Data API GetFeature 원응답(dict)을 반환한다.

    data_layer : 레이어 코드(예: LP_PA_CBND_BUBUN)
    geom_filter: 공간 필터 WKT(예: POINT(lon lat), BOX(...)). crs_code 기준 좌표.
    crs_code   : geomFilter·출력 좌표계(기본 WGS84)
    """
    params = {
        "service": "data",
        "request": "GetFeature",
        "version": "2.0",
        "data": data_layer,
        "geomFilter": geom_filter,
        "crs": crs_code,
        "size": str(size),
        "geometry": "true" if geometry else "false",
    }
    if attr_filter:
        params["attrFilter"] = attr_filter
    if columns:
        params["columns"] = columns
    return client.request("data", params)


def features(resp: dict) -> tuple[str | None, list[dict]]:
    """원응답에서 (status, features 리스트)를 추출한다."""
    r = resp.get("response", {})
    status = r.get("status")
    if status != "OK":
        return status, []
    fc = r.get("result", {}).get("featureCollection", {}) or {}
    return status, fc.get("features", []) or []


def parcel_at(lon: float, lat: float, src_crs: str = crs.WGS84) -> dict:
    """좌표가 속한 필지(대지)를 연속지적도에서 조회한다.

    반환(성공): {ok, pnu, jibun, addr, jiga, area_m2, geometry(GeoJSON), src_crs}
    면적은 지오메트리에서 내부 CRS(5186) 평면 면적으로 계산한다.
    """
    resp = get_feature(LAYER_CADASTRE, point_wkt(lon, lat), crs_code=src_crs, size=1)
    status, feats = features(resp)
    if not feats:
        return {"ok": False, "status": status, "error": "해당 좌표의 필지를 찾지 못했습니다."}
    f = feats[0]
    geom = f.get("geometry")
    props = f.get("properties", {})
    try:
        area = round(geometry.area_m2(geom, src=src_crs), 2)
    except Exception as exc:  # 지오메트리 이상 시에도 속성은 반환
        area = None
        props = {**props, "_area_error": str(exc)}
    return {
        "ok": True,
        "pnu": props.get("pnu"),
        "jibun": props.get("jibun"),
        "addr": props.get("addr"),
        "jiga": props.get("jiga"),
        "area_m2": area,
        "geometry": geom,
        "src_crs": src_crs,
    }


def usezone_at(lon: float, lat: float, src_crs: str = crs.WGS84) -> dict:
    """좌표의 용도지역을 조회한다(도시→관리→농림→자연환경보전 순으로 탐색).

    반환(성공): {ok, 용도지역(uname), 대분류, sido, sigg, layer}
    'uname'이 상세 용도지역(예: 제2종일반주거지역)이며 calculate_maximum_far 입력이다.
    """
    wkt = point_wkt(lon, lat)
    for major, layer in LAYER_USE_ZONE.items():
        resp = get_feature(layer, wkt, crs_code=src_crs, size=1)
        _, feats = features(resp)
        if feats:
            p = feats[0].get("properties", {})
            return {
                "ok": True,
                "용도지역": p.get("uname"),
                "대분류": major,
                "sido": p.get("sido_name"),
                "sigg": p.get("sigg_name"),
                "layer": layer,
            }
    return {"ok": False, "error": "용도지역을 찾지 못했습니다(도시/관리/농림/자연환경보전 미해당)."}


def districts_at(lon: float, lat: float, src_crs: str = crs.WGS84) -> dict:
    """좌표에 걸린 용도지역 + 지역지구 오버레이를 조회한다(POINT 필터 — 정확히 그 지점만).

    반환: {ok, 용도지역, 용도지역_대분류, 고도지구(있으면 명칭), 지역지구:[{종류, 명칭}...]}
    고도지구는 높이 하드제약, 방화·경관·취락 등은 일조 사선 완화·제외 판정 입력이다.
    """
    zone = usezone_at(lon, lat, src_crs)
    wkt = point_wkt(lon, lat)
    overlays = []
    height_district = None
    for kind, layer in LAYER_DISTRICTS.items():
        resp = get_feature(layer, wkt, crs_code=src_crs, size=1)
        _, feats = features(resp)
        if feats:
            name = feats[0].get("properties", {}).get("uname")
            overlays.append({"종류": kind, "명칭": name})
            if kind == "고도지구":
                height_district = name
    return {
        "ok": True,
        "용도지역": zone.get("용도지역") if zone.get("ok") else None,
        "용도지역_대분류": zone.get("대분류") if zone.get("ok") else None,
        "고도지구": height_district,
        "지역지구": overlays,
    }


def buildings_near(lon: float, lat: float, radius_m: float = 100,
                   src_crs: str = crs.WGS84, limit: int = 30) -> dict:
    """좌표 반경 내 건물(건물통합정보)을 조회한다 — 층수·높이·용도·건축면적·footprint.

    ⚠️ 원천 데이터 품질 주의(라이브 검증):
      - height 가 0(결측)인 경우가 잦다 → height_est_m(층수×가정층고)을 함께 제공.
      - bld_nm 이 비어있을 수 있고 usability 는 코드값이다.
      - 층수·높이·면적이 모두 0인 결함 행은 제외한다.
    radius_m 는 경위도 근사 BOX로 환산한다(소반경 가정).
    """
    dlat = radius_m / 111320.0
    dlon = radius_m / (111320.0 * max(math.cos(math.radians(lat)), 1e-6))
    box = f"BOX({lon - dlon},{lat - dlat},{lon + dlon},{lat + dlat})"
    resp = get_feature(LAYER_BLDGINFO, box, crs_code=src_crs, size=limit)
    _, feats = features(resp)

    out = []
    for f in feats:
        p = f.get("properties", {})
        gf = _to_int(p.get("grnd_flr"))
        uf = _to_int(p.get("ugrnd_flr"))
        h = _to_float(p.get("height"))
        aa = _to_float(p.get("archarea"))
        # 결함 행(전부 0/결측) 제외
        if not gf and not (h and h > 0) and not (aa and aa > 0):
            continue
        height_m = h if (h and h > 0) else None
        height_est = height_m if height_m else (round(gf * FLOOR_HEIGHT_M, 1) if gf else None)
        out.append({
            "name": p.get("bld_nm") or None,
            "ground_floors": gf,
            "underground_floors": uf,
            "height_m": height_m,            # 결측이면 None
            "height_est_m": height_est,      # 결측 시 층수×가정층고 추정
            "arch_area_m2": aa,
            "usability_code": p.get("usability") or None,
            "geometry": f.get("geometry"),   # WGS84 footprint
        })
    return {"ok": True, "count": len(out), "radius_m": radius_m, "buildings": out}

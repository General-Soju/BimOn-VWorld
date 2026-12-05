"""BimOn-VWorld MCP 서버 — 국내 공간데이터(V-World) 조회 도구.

순수 V-World 데이터 계층(지오코딩·필지·용도지역·대지정보). 법규 계산(건폐율·용적률)은
별도 BimOn-Code MCP가 담당하며, Claude가 두 MCP를 손에서 손으로 오케스트레이션한다:
    BimOn-VWorld.get_site_info(주소) → BimOn-Code.calculate_maximum_far(용도지역, 대지면적)

실행(stdio): python server.py
저장금지 원칙: 모든 조회는 실시간이며 응답을 디스크에 캐싱하지 않는다.

제작: JungGeun Park (소주장군) · https://github.com/General-Soju · BimOn AI 제품군
연락: sojunbeer119@gmail.com · YouTube https://www.youtube.com/@GeneralSoju
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # vworld 패키지 경로 보장

from mcp.server.fastmcp import FastMCP  # noqa: E402

from vworld import config, dataapi, geocode, site  # noqa: E402
from vworld.client import VWorldError  # noqa: E402

mcp = FastMCP("BimOn-VWorld")


def _no_key() -> dict | None:
    if config.get_api_key() is None:
        return {"ok": False,
                "error": "V-World API 키 미설정. config.json('vworld_key') 또는 "
                         "환경변수 VWORLD_API_KEY 를 설정하세요."}
    return None


def _geocode_point(address: str, addr_type: str):
    """주소 → (lon, lat) + 지오코딩 결과. 실패 시 (None, 에러dict)."""
    r = geocode.geocode(address, addr_type=addr_type)
    if not r.get("ok"):
        return None, {"ok": False, "stage": "geocode",
                      "error": r.get("error"), "status": r.get("status")}
    return (r["x"], r["y"]), r


@mcp.tool()
def geocode_address(address: str, addr_type: str = "ROAD") -> dict:
    """주소를 좌표로 변환한다(V-World Geocoder API).

    addr_type: "ROAD"(도로명) 또는 "PARCEL"(지번).
    반환: WGS84 경위도 + 내부표준 EPSG:5186(m) 좌표.
    """
    if (e := _no_key()):
        return e
    try:
        pt, r = _geocode_point(address, addr_type)
    except VWorldError as exc:
        return {"ok": False, "error": str(exc)}
    if pt is None:
        return r
    return {
        "ok": True, "address": address, "type": r["type"],
        "matched_address": r.get("matched_address"),
        "wgs84": {"lon": r["x"], "lat": r["y"]},
        "epsg5186": {"x": r["x_5186"], "y": r["y_5186"]},
    }


@mcp.tool()
def get_parcel(address: str, addr_type: str = "ROAD") -> dict:
    """주소가 속한 필지(대지)를 연속지적도(LP_PA_CBND_BUBUN)에서 조회한다.

    반환: pnu, jibun, addr, jiga(개별공시지가), 대지면적_㎡(지오메트리 계산),
          대지경계_geojson(WGS84 MultiPolygon).
    """
    if (e := _no_key()):
        return e
    try:
        pt, r = _geocode_point(address, addr_type)
        if pt is None:
            return r
        p = dataapi.parcel_at(*pt)
    except VWorldError as exc:
        return {"ok": False, "error": str(exc)}
    if not p.get("ok"):
        return {"ok": False, "stage": "parcel", "error": p.get("error")}
    return {
        "ok": True, "pnu": p["pnu"], "jibun": p["jibun"], "addr": p["addr"],
        "jiga": p["jiga"], "대지면적_㎡": p["area_m2"],
        "대지경계_geojson": p["geometry"],
    }


@mcp.tool()
def get_use_zone(address: str, addr_type: str = "ROAD") -> dict:
    """주소의 용도지역을 조회한다(도시→관리→농림→자연환경보전 순 탐색).

    반환: 용도지역(예: 제2종일반주거지역), 대분류, sido, sigg.
    '용도지역' 값이 BimOn-Code calculate_maximum_far 의 zone_type 입력이다.
    """
    if (e := _no_key()):
        return e
    try:
        pt, r = _geocode_point(address, addr_type)
        if pt is None:
            return r
        z = dataapi.usezone_at(*pt)
    except VWorldError as exc:
        return {"ok": False, "error": str(exc)}
    if not z.get("ok"):
        return {"ok": False, "stage": "usezone", "error": z.get("error")}
    return {"ok": True, "용도지역": z["용도지역"], "대분류": z["대분류"],
            "sido": z["sido"], "sigg": z["sigg"]}


@mcp.tool()
def get_site_info(address: str, addr_type: str = "ROAD",
                  include_boundary: bool = True) -> dict:
    """주소 → 용도지역·대지면적·대지경계·좌표를 한 번에 조회한다(순수 데이터, 법규계산 제외).

    BimOn-Code 로 넘길 입력(용도지역·대지면적)을 한 호출로 모은다.
    include_boundary=False 면 대지경계 GeoJSON을 생략한다(응답 경량화).
    """
    if (e := _no_key()):
        return e
    try:
        s = site.site_summary(address, addr_type=addr_type)
    except VWorldError as exc:
        return {"ok": False, "error": str(exc)}
    if not s.get("ok"):
        return {"ok": False, "stage": s.get("stage"), "error": s.get("error")}
    out = {
        "ok": True, "address": s["address"], "matched_address": s["matched_address"],
        "wgs84": s["point_wgs84"], "epsg5186": s["point_5186"],
        "용도지역": s["용도지역"], "용도지역_대분류": s["용도지역_대분류"],
        "sido": s["sido"], "sigg": s["sigg"],
        "대지면적_㎡": s["대지면적_㎡"], "pnu": s["pnu"], "jibun": s["jibun"],
    }
    if include_boundary:
        out["대지경계_geojson"] = s["boundary_geojson"]
    return out


@mcp.tool()
def get_zoning_districts(address: str, addr_type: str = "ROAD") -> dict:
    """주소의 용도지역 + 지역지구 오버레이(고도·방화·경관·방재·취락·개발진흥·개발제한)를 조회한다.

    고도지구는 높이 하드제약, 방화·경관·지구단위 등은 일조 정북 사선의 완화·제외 판정에 쓰인다.
    대지에 실제로 걸린 지구만 반환한다(POINT 필터). 반환: 용도지역, 고도지구, 지역지구[{종류,명칭}].
    """
    if (e := _no_key()):
        return e
    try:
        pt, r = _geocode_point(address, addr_type)
        if pt is None:
            return r
        return dataapi.districts_at(*pt)
    except VWorldError as exc:
        return {"ok": False, "error": str(exc)}


@mcp.tool()
def get_nearby_buildings(address: str, addr_type: str = "ROAD",
                         radius_m: float = 100,
                         include_footprint: bool = False) -> dict:
    """주소 반경 내 건물(건물통합정보)을 조회한다 — 층수·높이·용도·건축면적.

    ⚠️ 원천 데이터 품질 주의: height 가 0(결측)인 경우가 잦아 height_est_m(층수×3.3m 추정)을
    함께 제공한다. 이름(name)은 비어있을 수 있고 usability_code 는 코드값이다(전부-0 결함 행은 제외).
    include_footprint=True 면 각 건물 footprint(GeoJSON)를 포함한다(응답이 커짐).
    """
    if (e := _no_key()):
        return e
    try:
        pt, r = _geocode_point(address, addr_type)
        if pt is None:
            return r
        res = dataapi.buildings_near(*pt, radius_m=radius_m)
    except VWorldError as exc:
        return {"ok": False, "error": str(exc)}
    if not include_footprint:
        for b in res.get("buildings", []):
            b.pop("geometry", None)
    return res


@mcp.tool()
def get_parcel_at_point(lon: float, lat: float) -> dict:
    """WGS84 경위도 좌표가 속한 필지를 조회한다(Forma 등 좌표 입력용).

    반환: pnu, jibun, addr, jiga, 대지면적_㎡, 대지경계_geojson.
    """
    if (e := _no_key()):
        return e
    try:
        p = dataapi.parcel_at(lon, lat)
    except VWorldError as exc:
        return {"ok": False, "error": str(exc)}
    if not p.get("ok"):
        return {"ok": False, "error": p.get("error")}
    return {
        "ok": True, "pnu": p["pnu"], "jibun": p["jibun"], "addr": p["addr"],
        "jiga": p["jiga"], "대지면적_㎡": p["area_m2"],
        "대지경계_geojson": p["geometry"],
    }


@mcp.tool()
def get_use_zone_at_point(lon: float, lat: float) -> dict:
    """WGS84 경위도 좌표의 용도지역을 조회한다(Forma 등 좌표 입력용)."""
    if (e := _no_key()):
        return e
    try:
        z = dataapi.usezone_at(lon, lat)
    except VWorldError as exc:
        return {"ok": False, "error": str(exc)}
    if not z.get("ok"):
        return {"ok": False, "error": z.get("error")}
    return {"ok": True, "용도지역": z["용도지역"], "대분류": z["대분류"],
            "sido": z["sido"], "sigg": z["sigg"]}


if __name__ == "__main__":
    mcp.run()

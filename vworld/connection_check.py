"""Connection checks used by the local settings window."""
from . import config, dataapi, geocode
from .client import VWorldError

CHECK_ADDRESS = "서울특별시 중구 세종대로 110"


def check_connection(report):
    """Report a two-stage connection check without recording request URLs or keys."""
    if not config.get_api_key():
        report("[미설정] API 키를 입력하세요.")
        return 2

    stage = "주소 변환"
    try:
        point = geocode.geocode(CHECK_ADDRESS, addr_type="ROAD")
        if not point["ok"]:
            report("[확인 필요] 주소 변환 결과가 없습니다. 키와 Geocoder 권한을 확인하세요.")
            return 1
        report("[통과] 주소 변환 (Geocoder API)")

        stage = "필지 조회"
        parcel = dataapi.parcel_at(point["x"], point["y"])
        if not parcel["ok"] or not parcel.get("pnu") or not parcel.get("area_m2"):
            report("[확인 필요] 필지 정보를 확인할 수 없습니다. Data API 권한과 Referer를 확인하세요.")
            return 1
        report("[통과] 필지 조회 (Data API)")
    except config.MissingApiKey:
        report("[미설정] API 키를 확인하세요.")
        return 2
    except VWorldError:
        report(f"[요청 실패] {stage} 중 오류가 발생했습니다. 네트워크와 API 설정을 확인하세요.")
        return 1
    return 0

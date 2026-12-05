"""좌표계 정규화 — V-World(경위도 EPSG:4326) ↔ 한국 TM(EPSG:5186/5179).

내부 표준 CRS는 EPSG:5186(GRS80 중부원점 TM, 미터). 면적·이격·일조 사선 등
기하 계산은 모두 미터 단위 평면좌표(내부 CRS)에서 수행한다.
Forma 등 WGS84 소비측에는 to_wgs84로 변환해 전달한다.
"""
from pyproj import Transformer

WGS84 = "EPSG:4326"          # 경위도 (lon, lat)
KOREA_TM_5186 = "EPSG:5186"  # GRS80 중부원점 TM (m) — 내부 표준
KOREA_TM_5179 = "EPSG:5179"  # UTM-K (m)

DEFAULT_INTERNAL = KOREA_TM_5186

_TRANSFORMERS: dict = {}


def _transformer(src: str, dst: str) -> Transformer:
    key = (src, dst)
    if key not in _TRANSFORMERS:
        # always_xy=True → 입출력 좌표 순서를 (x=경도/동거, y=위도/북거)로 통일
        _TRANSFORMERS[key] = Transformer.from_crs(src, dst, always_xy=True)
    return _TRANSFORMERS[key]


def transform(x: float, y: float, src: str, dst: str) -> tuple[float, float]:
    """단일 좌표 변환. src==dst면 그대로 반환."""
    if src == dst:
        return (x, y)
    return _transformer(src, dst).transform(x, y)


def to_internal(lon: float, lat: float, src: str = WGS84,
                internal: str = DEFAULT_INTERNAL) -> tuple[float, float]:
    """경위도(또는 src CRS) → 내부 TM(m)."""
    return transform(lon, lat, src, internal)


def to_wgs84(x: float, y: float, src: str = DEFAULT_INTERNAL) -> tuple[float, float]:
    """내부 TM(m) → 경위도(lon, lat)."""
    return transform(x, y, src, WGS84)


def transform_ring(coords, src: str, dst: str) -> list[list[float]]:
    """폴리곤 좌표열 [[x,y], ...] 일괄 변환(z 등 추가 성분은 버림)."""
    if src == dst:
        return [list(c[:2]) for c in coords]
    t = _transformer(src, dst)
    return [list(t.transform(c[0], c[1])) for c in coords]

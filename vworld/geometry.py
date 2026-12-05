"""GeoJSON 지오메트리 유틸 — 면적(㎡) 계산·좌표 변환.

연속지적도(LP_PA_CBND_BUBUN)는 면적 속성을 주지 않으므로 대지면적은 지오메트리에서
직접 계산한다. 평면 면적은 반드시 내부 CRS(EPSG:5186, 미터)로 변환한 뒤 구한다.
"""
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform as shp_transform

from . import crs as crsmod

_GEOM_TRANSFORMERS: dict = {}


def _geom_transformer(src: str, dst: str) -> Transformer:
    key = (src, dst)
    if key not in _GEOM_TRANSFORMERS:
        _GEOM_TRANSFORMERS[key] = Transformer.from_crs(src, dst, always_xy=True)
    return _GEOM_TRANSFORMERS[key]


def to_crs_geom(geom: dict, src: str, dst: str):
    """GeoJSON geometry(dict) → 목표 CRS shapely 지오메트리."""
    g = shape(geom)
    if src == dst:
        return g
    return shp_transform(_geom_transformer(src, dst).transform, g)


def area_m2(geom: dict, src: str = crsmod.WGS84) -> float:
    """GeoJSON geometry의 평면 면적(㎡). 내부 CRS(5186)로 변환 후 계산."""
    return float(to_crs_geom(geom, src, crsmod.DEFAULT_INTERNAL).area)


def to_internal_rings(geom: dict, src: str = crsmod.WGS84) -> list[list[list[float]]]:
    """폴리곤/멀티폴리곤 외곽 링들을 내부 CRS(5186) 좌표열로 반환(구멍 제외).

    반환: [[[x,y], ...], ...]  (폴리곤별 외곽 링)
    """
    g = to_crs_geom(geom, src, crsmod.DEFAULT_INTERNAL)
    rings: list[list[list[float]]] = []
    if g.geom_type == "Polygon":
        polys = [g]
    elif g.geom_type == "MultiPolygon":
        polys = list(g.geoms)
    else:
        return rings
    for p in polys:
        rings.append([[x, y] for x, y in p.exterior.coords])
    return rings

"""VWorld — 국내 공간데이터(V-World) 클라이언트.

마스터플랜('특정 대지 최적 개념 설계 제안 시스템') Phase 1 — 데이터 계층.
대지 단위로 V-World 오픈API를 실시간 조회해 용도지역·대지경계·지형 등을 가져오고,
좌표계를 내부 표준(EPSG:5186)으로 정규화한 뒤 BimOn-Code 법규 엔진에 넘긴다.

설계 원칙(마스터플랜 §9):
  - 저장금지: V-World 응답은 실시간 사용만. raw 데이터를 디스크/DB에 영구 캐싱하지 않는다.
  - 국외반출: 권위 데이터는 로컬에서 처리. 해외 클라우드(Forma)에는 일반화한 매스만 전달.
"""

__version__ = "0.1.0"
__author__ = "JungGeun Park (소주장군)"
__email__ = "sojunbeer119@gmail.com"
__repo__ = "https://github.com/General-Soju/VWorld_MCP"
__youtube__ = "https://www.youtube.com/@GeneralSoju"
__product__ = "BimOn AI 제품군"

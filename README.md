# BimOn-VWorld

BimOn-VWorld는 V-World OpenAPI의 주소와 공간데이터를 조회하는 로컬 MCP 서버입니다. MCP 클라이언트에서 주소를 좌표로 변환하고, 필지·용도지역·지역지구·주변 건물을 조회할 수 있습니다.

## Windows 설치

1. GitHub **Releases**의 **v1.1.3**에서 `BimOn-VWorld-Setup-1.1.3-x64.exe`를 내려받아 실행합니다. Windows x64용이며 Python 런타임이 포함되어 있습니다.
2. 시작 메뉴에서 **BimOn-VWorld**를 열고 **API 키 설정**에 발급받은 키를 입력합니다. 도메인 제한 키라면 발급 시 등록한 도메인에 맞춰 Referer도 입력합니다. 키는 [V-World 개발자 페이지](https://www.vworld.kr/dev/v4api.do)에서 발급받을 수 있습니다.
3. **연결 상태**에서 주소 변환과 필지 조회를 검사한 뒤, 사용 중인 MCP 클라이언트를 다시 시작합니다.

설치기는 Claude Desktop, Claude Code, Codex 데스크톱·CLI, Gemini CLI, Google Antigravity 데스크톱·CLI의 사용자 설정에 `BimOn-VWorld`를 등록합니다. 시작 메뉴의 **AI 클라이언트** 화면에서 등록을 다시 실행할 수 있습니다. 데스크톱에서 Gemini 모델을 사용하려면 Google Antigravity의 로컬 MCP 기능을 사용하세요.

기존 폴더에 재설치하면 API 키가 들어 있는 `config.json`을 보존합니다. v1.1.3은 빈 Antigravity 설정 파일을 자동으로 초기화합니다. 등록 결과는 설치 폴더의 `registration.log`에 기록됩니다.

## MCP 도구

| 도구 | 조회 |
| --- | --- |
| `geocode_address` | 주소를 WGS84 및 EPSG:5186 좌표로 변환 |
| `get_parcel`, `get_parcel_at_point` | 주소 또는 좌표의 필지 정보와 경계 |
| `get_use_zone`, `get_use_zone_at_point` | 주소 또는 좌표의 용도지역 |
| `get_site_info` | 주소의 좌표, 면적, 용도지역 통합 조회 |
| `get_zoning_districts` | 용도지역과 지역지구 조회 |
| `get_nearby_buildings` | 주변 건물 조회 |

예시 요청: “서울특별시 중구 세종대로 110의 필지 면적과 용도지역을 조회해 줘.”

## 소스에서 실행

Python 3.10 이상 환경에서 다음을 실행합니다.

```powershell
python -m pip install -r requirements.txt
python run_desktop.py
```

MCP 클라이언트에 직접 연결할 때는 설치에 사용한 Python 실행 파일과 `server.py`의 절대 경로를 stdio 서버 명령으로 지정합니다. 로컬 키는 `config.example.json`을 복사한 `config.json`에 저장하거나 환경변수 `VWORLD_API_KEY`로 지정합니다. 환경변수가 우선합니다. 도메인 제한 키는 `config.json`의 `referer` 또는 환경변수 `VWORLD_REFERER`를 함께 설정합니다.

Windows 설치본을 다시 만들려면 같은 x64 Python 환경에 PyInstaller를 설치하고 Inno Setup 6을 준비한 뒤 `installer/build.ps1`을 실행합니다. 결과물은 `installer/dist`에 생성됩니다.

제작자: Jung-Geun Park

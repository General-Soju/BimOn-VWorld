@echo off
chcp 65001 >nul
REM BimOn-VWorld MCP 원클릭 설치 — 의존성 설치 + Claude Desktop·Claude Code·Codex CLI·Gemini CLI 자동 등록
REM 제작: JungGeun Park (소주장군) · github.com/General-Soju · BimOn AI 제품군
setlocal
cd /d "%~dp0"

echo ================================================================
echo   BimOn-VWorld MCP 설치  ·  BimOn AI 제품군
echo   제작: JungGeun Park (소주장군)
echo         github.com/General-Soju · youtube.com/@GeneralSoju
echo ================================================================
echo.

echo [1/2] 의존성 설치 (requirements.txt)
python -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (
  echo [오류] 의존성 설치 실패. Python/pip 설치 상태를 확인하세요.
  pause
  exit /b 1
)

echo.
echo [2/2] MCP 자동 등록 (Claude Desktop, Claude Code, Codex CLI, Gemini CLI)
python "%~dp0install.py" %*

echo.
pause
endlocal

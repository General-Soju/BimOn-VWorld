"""BimOn-VWorld graphical desktop application. The MCP server remains separate."""
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from threading import Thread
import tkinter as tk
from tkinter import ttk
import webbrowser

from . import config
from .connection_check import check_connection

AUTHOR = "Jung-Geun Park"
AUTHOR_EMAIL = "sojunbeer119@gmail.com"
ISSUE_GUIDE = """1. V-World 개발자 페이지에 로그인합니다.
2. 오픈API 인증키를 신청합니다. 주소 변환과 공간데이터 조회 권한을 확인하세요.
3. 발급 키를 API 키 설정에 저장합니다. 도메인 제한 키는 등록한 Referer도 입력하세요.
4. 연결 상태에서 주소 변환과 필지 조회를 검사합니다."""

ACCENT = "#1457a5"
NAVY = "#111e32"
INK = "#172c43"
MUTED = "#4c637c"
LINE = "#c8d5e4"
BG = "#eef3f8"
PANEL = "#ffffff"
ACTIVE = "#e3eef9"
AMBER = "#8d4a0c"


class Desktop:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.busy = False
        self.registering = False
        self.mailbox: Queue = Queue()
        self.log: list[str] = []
        self.connection = "검사 전"
        self.settings_note = ""
        self.registration_note = ""
        self.screen = "dashboard"
        root.title("BimOn-VWorld")
        if os.name == "nt":
            icon = (Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
                    / "installer" / "BimOn-VWorld.ico")
            if icon.is_file():
                root.iconbitmap(default=str(icon))
        root.geometry("720x460")
        root.minsize(640, 400)
        root.configure(bg=BG)
        self.font = "맑은 고딕" if os.name == "nt" else "Noto Sans CJK KR"
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TButton", font=(self.font, 10), padding=(10, 5),
                        background=PANEL, foreground=INK, bordercolor=LINE)
        style.configure("Primary.TButton", background=ACCENT, foreground=PANEL, bordercolor=ACCENT)
        style.map("Primary.TButton", background=[("disabled", PANEL), ("active", "#104784")],
                  foreground=[("disabled", MUTED)])
        style.map("TButton", background=[("active", ACTIVE)], foreground=[("active", INK)])
        style.configure("TEntry", font=(self.font, 11), padding=6, fieldbackground=PANEL, foreground=INK, insertcolor=INK, bordercolor=LINE)
        header = tk.Frame(root, bg=NAVY, padx=16, pady=8)
        header.pack(fill="x")
        self.label(header, "BimOn-VWorld", 16, PANEL, NAVY, bold=True).pack(anchor="w")
        self.label(header, "V-World 연결 관리자", 10,
                   "#bfd4ee", NAVY).pack(anchor="w", pady=(3, 0))
        footer = tk.Frame(root, bg=PANEL, padx=16, pady=6)
        footer.pack(fill="x", side="bottom")
        self.label(footer, f"제작자 : {AUTHOR}    |    Email : {AUTHOR_EMAIL}", 9, MUTED, PANEL).pack(anchor="w")
        area = tk.Frame(root, bg=BG)
        area.pack(fill="both", expand=True)
        self.nav = tk.Frame(area, bg=PANEL, padx=8, pady=8, width=130)
        self.nav.pack(side="left", fill="y")
        self.nav.pack_propagate(False)
        self.body = tk.Frame(area, bg=BG, padx=16, pady=8)
        self.body.pack(side="right", fill="both", expand=True)
        self.buttons = {}
        for name, title in (("dashboard", "연결 상태"), ("settings", "API 키 설정"),
                            ("help", "키 발급 안내"), ("mcp", "AI 클라이언트")):
            button = ttk.Button(self.nav, text=title, command=lambda page=name: self.show(page))
            button.pack(fill="x", pady=(0, 5))
            self.buttons[name] = button
        self.show("dashboard")
        root.after(80, self.poll)

    def label(self, parent, text, size=11, fg=INK, bg=BG, bold=False, **kwargs):
        return tk.Label(parent, text=text, font=(self.font, size, "bold" if bold else "normal"),
                        fg=fg, bg=bg, anchor="w", justify="left", **kwargs)

    def title(self, name, subtitle):
        self.label(self.body, name, 15, bold=True).pack(fill="x")
        self.label(self.body, subtitle, 10, MUTED).pack(fill="x", pady=(3, 9))

    def show(self, page):
        self.screen = page
        for child in self.body.winfo_children():
            child.destroy()
        for name, button in self.buttons.items():
            button.configure(style="Primary.TButton" if name == page else "TButton")
        getattr(self, page)()

    def card(self, parent, title, value, color):
        box = tk.Frame(parent, bg=PANEL, padx=10, pady=6,
                       highlightbackground=LINE, highlightthickness=1)
        box.pack(side="left", expand=True, fill="both", padx=(0, 8))
        self.label(box, title, 10, MUTED, PANEL).pack(anchor="w")
        result = self.label(box, value, 13, color, PANEL, bold=True)
        result.pack(anchor="w", pady=(2, 0))
        return result

    def dashboard(self):
        self.title("연결 상태", "주소 변환과 필지 조회가 모두 성공해야 연결 정상으로 표시됩니다.")
        cards = tk.Frame(self.body, bg=BG)
        cards.pack(fill="x")
        key = config.api_key_source()
        self.card(cards, "API 키", "설정됨" if key else "미설정", ACCENT if key else AMBER)
        color = AMBER if self.connection.startswith(("실패", "API 키")) else ACCENT
        self.connection_label = self.card(cards, "V-World 연결", self.connection, color)
        actions = tk.Frame(self.body, bg=BG)
        actions.pack(fill="x", pady=8)
        self.check_button = ttk.Button(actions, text="V-World 연결 검사", style="Primary.TButton",
                                       command=self.start_check, state="disabled" if self.busy or not key else "normal")
        self.check_button.pack(side="left")
        ttk.Button(actions, text="API 키 설정", command=lambda: self.show("settings")).pack(side="left", padx=8)
        self.progress = ttk.Progressbar(actions, mode="indeterminate", length=105)
        if self.busy:
            self.progress.pack(side="left", padx=6)
            self.progress.start(12)
        self.label(self.body, "검사 기록", 10, MUTED, bold=True).pack(fill="x", pady=(0, 4))
        self.report = self.text_panel(height=4)
        for line in self.log or ["API 키를 설정한 뒤 연결 검사를 실행하세요." if not key else "아직 실행한 검사가 없습니다."]:
            self.append(line)

    def text_panel(self, height=10):
        frame = tk.Frame(self.body, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        frame.pack(fill="both", expand=True)
        scroll = ttk.Scrollbar(frame)
        scroll.pack(side="right", fill="y")
        text = tk.Text(frame, height=height, font=(self.font, 10), bg=PANEL, fg=INK,
                       wrap="word", padx=12, pady=9, relief="flat", yscrollcommand=scroll.set)
        text.pack(fill="both", expand=True)
        scroll.configure(command=text.yview)
        text.configure(state="disabled")
        return text

    def append(self, line):
        self.report.configure(state="normal")
        tag = "success" if line.startswith("[통과]") else "error" if line.startswith("[") else None
        self.report.tag_configure("success", foreground=ACCENT)
        self.report.tag_configure("error", foreground=AMBER)
        self.report.insert("end", line + "\n", tag or ())
        self.report.see("end")
        self.report.configure(state="disabled")

    def settings(self):
        self.title("API 키 설정", "API 키 입력은 숨겨집니다. 빈 칸은 기존 값을 유지합니다.")
        for title, attr, mask in (("새 V-World API 키", "key_entry", "*"),
                                  ("Referer (기본값으로 되돌리려면 - 입력)", "ref_entry", "")):
            self.label(self.body, title, 10, MUTED).pack(fill="x", pady=(4, 4))
            entry = ttk.Entry(self.body, show=mask, font=(self.font, 11))
            entry.pack(fill="x", pady=(0, 5))
            setattr(self, attr, entry)
        self.label(self.body, "환경변수 VWORLD_API_KEY와 VWORLD_REFERER는 저장값보다 우선합니다.",
                   9, MUTED, wraplength=450).pack(fill="x", pady=(3, 8))
        self.save_button = ttk.Button(self.body, text="설정 저장", style="Primary.TButton",
                                      command=self.save, state="disabled" if self.busy else "normal")
        self.save_button.pack(anchor="w")
        self.note = self.label(self.body, self.settings_note, 10, MUTED, wraplength=450)
        self.note.pack(fill="x", pady=(10, 0))

    def save(self):
        key = self.key_entry.get().strip()
        ref = self.ref_entry.get().strip()
        try:
            if not key and not ref:
                raise config.ConfigError("변경할 값을 입력하세요.")
            config.save_settings(key=key or None, referer="" if ref == "-" else ref or None)
        except config.ConfigError as error:
            self.settings_note = str(error)
        else:
            self.key_entry.delete(0, "end")
            self.ref_entry.delete(0, "end")
            self.connection = "다시 검사 필요"
            self.log.clear()
            self.settings_note = "저장했습니다. 연결 상태 화면에서 다시 검사하세요."
        self.note.configure(text=self.settings_note)

    def help(self):
        self.title("V-World API 키 발급", "공식 개발자 페이지에서 발급한 키를 이 앱에 설정합니다.")
        ttk.Button(self.body, text="V-World 개발자 페이지 열기", style="Primary.TButton",
                   command=lambda: webbrowser.open(config.API_GUIDE_URL)).pack(anchor="w", pady=(0, 10))
        self.report = self.text_panel()
        self.append(ISSUE_GUIDE)

    def mcp(self):
        self.title("AI 클라이언트", "MCP를 등록한 뒤 사용 중인 클라이언트를 다시 시작하세요.")
        self.register_button = ttk.Button(self.body, text="MCP 등록", style="Primary.TButton",
                                          command=self.start_register,
                                          state="disabled" if self.registering else "normal")
        self.register_button.pack(anchor="w", pady=(0, 8))
        self.note = self.label(self.body, self.registration_note, 10, MUTED, wraplength=450)
        self.note.pack(fill="x", pady=(0, 6))
        self.report = self.text_panel(height=4)
        self.append("Claude Desktop · Claude Code\nCodex 데스크톱 · CLI\nGemini CLI · Google Antigravity")

    def start_check(self):
        self.busy = True
        self.connection = "검사 중…"
        self.log.clear()
        self.show("dashboard")

        def run():
            try:
                code = check_connection(lambda line: self.mailbox.put(("line", line)))
            except Exception:
                self.mailbox.put(("line", "검사를 완료하지 못했습니다. 네트워크와 API 설정을 확인하세요."))
                code = 1
            self.mailbox.put(("checked", code))
        Thread(target=run, daemon=True).start()

    def start_register(self):
        self.registering = True
        self.register_button.configure(state="disabled")
        self.note.configure(text="등록 중…")

        def run():
            try:
                folder = config.CONFIG_PATH.parent
                if getattr(sys, "frozen", False):
                    completed = subprocess.run(
                        [str(folder / "BimOn-VWorld.exe"), "--register"],
                        creationflags=subprocess.CREATE_NO_WINDOW, timeout=30,
                    )
                    status = completed.returncode
                else:
                    from installer.launcher import register_clients
                    status = register_clients(Path(sys.executable), args=[str(folder / "server.py")],
                                              report_dir=folder)
                result = ("일부 등록에 실패했습니다. registration.log를 확인하세요." if status
                          else "등록을 완료했습니다. 클라이언트를 다시 시작하세요.")
            except (OSError, ValueError, subprocess.SubprocessError):
                result = "등록하지 못했습니다. 설정 폴더의 쓰기 권한을 확인하세요."
            self.mailbox.put(("registered", result))
        Thread(target=run, daemon=True).start()

    def poll(self):
        while True:
            try:
                kind, value = self.mailbox.get_nowait()
            except Empty:
                break
            if kind == "line":
                self.log.append(value)
                if self.screen == "dashboard":
                    self.append(value)
            elif kind == "checked":
                self.busy = False
                self.connection = {0: "정상 · 두 API 통과", 1: "실패 · 검사 기록 확인",
                                   2: "API 키 미설정"}[value]
                if self.screen == "dashboard":
                    self.show("dashboard")
                elif self.screen == "settings":
                    self.save_button.configure(state="normal")
            elif kind == "registered":
                self.registering = False
                self.registration_note = value
                if self.screen == "mcp":
                    self.note.configure(text=value)
                    self.register_button.configure(state="normal")
        self.root.after(80, self.poll)


def main():
    root = tk.Tk()
    if "--self-test" in sys.argv[1:]:
        root.withdraw()
    app = Desktop(root)
    if "--self-test" in sys.argv[1:]:
        for page in ("settings", "help", "mcp", "dashboard"):
            app.show(page)
            root.update()
        root.destroy()
    else:
        root.mainloop()

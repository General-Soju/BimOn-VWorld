from pathlib import Path

installer = Path(SPECPATH)
project = installer.parent
icon = str(installer / "BimOn-VWorld.ico")

server = Analysis([str(installer / "launcher.py")], pathex=[str(project)])
desktop = Analysis(
    [str(project / "run_desktop.py")],
    pathex=[str(project)],
    datas=[(icon, "installer")],
)

server_exe = EXE(
    PYZ(server.pure), server.scripts, [],
    name="BimOn-VWorld", console=True, exclude_binaries=True, icon=icon,
)
desktop_exe = EXE(
    PYZ(desktop.pure), desktop.scripts, [],
    name="BimOn-VWorld-Manager", console=False, exclude_binaries=True, icon=icon,
)
package = COLLECT(
    server_exe, desktop_exe, server.binaries, server.datas, desktop.binaries, desktop.datas,
    name="BimOn-VWorld",
)

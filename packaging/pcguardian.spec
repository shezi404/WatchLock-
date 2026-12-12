# PyInstaller spec - build with:  pyinstaller packaging/pcguardian.spec --noconfirm
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

hidden = collect_submodules("pcguardian")
datas = collect_data_files("customtkinter")

a = Analysis(
    ["entry.py"],
    pathex=["../src"],
    datas=datas,
    hiddenimports=hidden,
    excludes=["matplotlib", "scipy", "pandas", "IPython", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="PCGuardian",
    console=False,
    icon="../assets/icon.ico",
)
coll = COLLECT(exe, a.binaries, a.datas, name="PCGuardian")

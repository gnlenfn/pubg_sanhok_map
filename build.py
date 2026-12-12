import os
from pathlib import Path
from tempfile import TemporaryDirectory
import tomllib

import PyInstaller.__main__


ROOT = Path(__file__).resolve().parent
NAME = "PUBG_Map_Overlay"


def windows_version(version):
    parts = tuple(map(int, version.split(".")))
    if len(parts) != 3 or not all(0 <= part <= 65535 for part in parts):
        raise ValueError(f"Invalid version {version}")
    numbers = (*parts, 0)
    return f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, fileType=1),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('ProductName', '{NAME}'),
    StringStruct('FileVersion', '{version}'),
    StringStruct('ProductVersion', '{version}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])])
"""


def build():
    assets = ROOT / "assets"
    icon = assets / "icon.ico"
    files = (icon, assets / "overlay_circle.png")
    for file in files:
        if not file.is_file():
            raise FileNotFoundError(file)
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    print(f"Building {NAME} {version}")
    args = [
        str(ROOT / "main.py"), f"--name={NAME}", "--onefile", "--windowed", "--clean",
        f"--icon={icon}", "--exclude-module=numpy", "--exclude-module=cv2",
        *(f"--add-data={file}{os.pathsep}assets" for file in files),
    ]
    with TemporaryDirectory() as temp:
        if os.name == "nt":
            info = Path(temp) / "version.txt"
            info.write_text(windows_version(version), encoding="utf-8")
            args.append(f"--version-file={info}")
        PyInstaller.__main__.run(args)


if __name__ == "__main__":
    build()

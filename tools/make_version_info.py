"""Write the Windows 'Details' tab info (name, version, description) that PyInstaller embeds in the exe.

A program with a proper name and description looks less suspicious to Windows and to antivirus tools.
Usage: python tools/make_version_info.py version_info.txt
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from holdpaste import config  # noqa: E402


def build() -> str:
    parts = [int(x) for x in (config.VERSION.split(".") + ["0", "0", "0"])[:4]]
    tup = tuple(parts)
    dotted = ".".join(str(x) for x in tup)
    return f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={tup}, prodvers={tup}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'ahoracapzy'),
      StringStruct('FileDescription', 'HoldPaste - hold-a-key snippet notepad'),
      StringStruct('FileVersion', '{dotted}'),
      StringStruct('InternalName', 'HoldPaste'),
      StringStruct('LegalCopyright', 'MIT License - github.com/ahoracapzy/HoldPaste'),
      StringStruct('OriginalFilename', 'HoldPaste.exe'),
      StringStruct('ProductName', 'HoldPaste'),
      StringStruct('ProductVersion', '{dotted}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


if __name__ == "__main__":
    Path(sys.argv[1] if len(sys.argv) > 1 else "version_info.txt").write_text(build(), encoding="utf-8")

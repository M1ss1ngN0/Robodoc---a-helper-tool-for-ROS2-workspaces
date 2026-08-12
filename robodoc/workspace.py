"""Discovers a ROS 2 workspace and enumerates its packages."""

from pathlib import Path
from typing import Optional

from .models import Workspace
from .package_parser import parse_package_xml

URDF_SUFFIXES = (".urdf", ".xacro", ".urdf.xacro")
LAUNCH_SUFFIXES = (".launch.py", ".launch.xml", ".launch.yaml")


def find_workspace_root(start: Path) -> Optional[Path]:
    """Walk upward from `start` looking for a directory that contains src/."""
    current = start.resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "src").is_dir():
            return candidate
    return None


def _is_urdf(path: Path) -> bool:
    name = path.name.lower()
    return name.endswith(URDF_SUFFIXES)


def _is_launch(path: Path) -> bool:
    name = path.name.lower()
    return name.endswith(LAUNCH_SUFFIXES)


def scan_workspace(start: Path = None) -> Optional[Workspace]:
    start = start or Path.cwd()
    root = find_workspace_root(start)
    if root is None:
        return None

    src = root / "src"
    ws = Workspace(root=root, src=src)

    for package_xml in sorted(src.rglob("package.xml")):
        pkg_dir = package_xml.parent
        pkg = parse_package_xml(package_xml)
        if pkg is None:
            continue

        for f in pkg_dir.rglob("*"):
            if not f.is_file():
                continue
            if _is_urdf(f):
                pkg.urdf_files.append(f)
            elif _is_launch(f):
                pkg.launch_files.append(f)

        ws.packages.append(pkg)

    return ws

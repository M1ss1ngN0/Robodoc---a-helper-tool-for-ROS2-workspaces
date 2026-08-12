"""Static (non-executing) analysis of ROS 2 launch files.

We deliberately do NOT import/execute .launch.py files — that would mean
running arbitrary code from the workspace. Instead we scan the source text
for package-name references and cross-check them against packages that
actually exist in the workspace or are installed in the sourced ROS distro.
"""

import os
import re
from pathlib import Path
from typing import List

from .models import Issue, Severity

# Matches: get_package_share_directory('pkg'), FindPackageShare('pkg'),
# package='pkg', package="pkg"
_PATTERNS = [
    re.compile(r"get_package_share_directory\(\s*['\"]([\w\-]+)['\"]"),
    re.compile(r"FindPackageShare\(\s*['\"]([\w\-]+)['\"]"),
    re.compile(r"\bpackage\s*=\s*['\"]([\w\-]+)['\"]"),
]


def _installed_ros_packages() -> set:
    """Best-effort lookup of packages available in the sourced ROS distro,
    via AMENT_PREFIX_PATH share directories. Returns empty set if no ROS
    environment is sourced."""
    names = set()
    prefix_path = os.environ.get("AMENT_PREFIX_PATH", "")
    for prefix in prefix_path.split(os.pathsep):
        share = Path(prefix) / "share"
        if share.is_dir():
            for child in share.iterdir():
                if child.is_dir():
                    names.add(child.name)
    return names


def analyze_launch_files(launch_files: List[Path], known_packages: set) -> List[Issue]:
    issues: List[Issue] = []
    installed = _installed_ros_packages()
    ros_sourced = bool(installed)

    for path in launch_files:
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue

        referenced = set()
        for pattern in _PATTERNS:
            referenced.update(pattern.findall(text))

        for pkg_name in sorted(referenced):
            if pkg_name in known_packages:
                continue
            if ros_sourced and pkg_name in installed:
                continue
            note = "" if ros_sourced else " (ROS environment not sourced — could not check system packages)"
            issues.append(Issue(
                severity=Severity.WARNING if ros_sourced else Severity.INFO,
                category="LAUNCH",
                message=f'Launch file references package "{pkg_name}", which was not found in this '
                         f'workspace{note}.',
                suggestion="Check for a typo, or that the referenced package actually exists "
                           "(e.g. 'my_robot' vs 'my_robot_description').",
                location=str(path),
            ))

    return issues

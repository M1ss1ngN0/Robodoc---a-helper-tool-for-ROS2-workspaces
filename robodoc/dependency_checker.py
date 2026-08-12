"""Cross-checks declared package.xml dependencies against what's actually
available: other workspace packages, or packages installed in the sourced
ROS distro."""

import os
from pathlib import Path
from typing import List

from .models import Issue, RosPackage, Severity

# Dependencies that are compilers/build tools, not ROS packages — skip these,
# they'd otherwise show up as false positives constantly.
_IGNORE = {
    "ament_cmake", "ament_cmake_python", "rosidl_default_generators",
    "rosidl_default_runtime", "ament_lint_auto", "ament_lint_common",
    "python3-pytest", "cmake",
}


def _installed_ros_packages() -> set:
    names = set()
    prefix_path = os.environ.get("AMENT_PREFIX_PATH", "")
    for prefix in prefix_path.split(os.pathsep):
        share = Path(prefix) / "share"
        if share.is_dir():
            for child in share.iterdir():
                if child.is_dir():
                    names.add(child.name)
    return names


def check_dependencies(packages: List[RosPackage]) -> List[Issue]:
    issues: List[Issue] = []
    workspace_pkg_names = {p.name for p in packages}
    installed = _installed_ros_packages()
    ros_sourced = bool(installed)

    for pkg in packages:
        for dep in pkg.dependencies:
            if dep in _IGNORE:
                continue
            if dep in workspace_pkg_names:
                continue
            if ros_sourced:
                if dep in installed:
                    continue
                issues.append(Issue(
                    severity=Severity.WARNING,
                    category="DEPENDENCY",
                    message=f'Package "{pkg.name}" declares dependency "{dep}", which is not in this '
                             f'workspace and not installed in the sourced ROS distro.',
                    suggestion=f"Install it, e.g.: sudo apt install ros-$ROS_DISTRO-{dep.replace('_', '-')}",
                    location=str(pkg.path / "package.xml"),
                ))
            # If ROS isn't sourced at all, we simply can't verify system deps —
            # stay quiet rather than produce noisy false positives.

    if not ros_sourced:
        issues.append(Issue(
            severity=Severity.INFO,
            category="DEPENDENCY",
            message="No ROS environment detected (AMENT_PREFIX_PATH is empty) — "
                     "system-level dependencies were not verified.",
            suggestion="Run `source /opt/ros/<distro>/setup.bash` before `robodoc diagnose` "
                       "for full dependency checking.",
        ))

    return issues

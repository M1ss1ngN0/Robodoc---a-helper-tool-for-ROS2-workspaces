"""Runs every analyzer over a scanned workspace and aggregates the results."""

from typing import List

from .dependency_checker import check_dependencies
from .launch_analyzer import analyze_launch_files
from .models import Issue, Severity, Workspace
from .urdf_analyzer import analyze_robot_model


def run_diagnostics(ws: Workspace):
    """Returns (issues: list[Issue], robot_model_or_None)."""
    issues: List[Issue] = []

    for pkg in ws.packages:
        if pkg.parse_error:
            issues.append(Issue(
                severity=Severity.CRITICAL,
                category="PACKAGE",
                message=f'Failed to parse package.xml for "{pkg.name}": {pkg.parse_error}',
                suggestion="Fix the XML syntax error in package.xml.",
                location=str(pkg.path / "package.xml"),
            ))

    issues.extend(check_dependencies(ws.packages))

    known_packages = {p.name for p in ws.packages}
    all_launch_files = [f for p in ws.packages for f in p.launch_files]
    issues.extend(analyze_launch_files(all_launch_files, known_packages))

    all_urdf_files = [f for p in ws.packages for f in p.urdf_files]
    robot_model = None
    if all_urdf_files:
        robot_model, urdf_issues = analyze_robot_model(all_urdf_files)
        issues.extend(urdf_issues)

    issues.sort(key=lambda i: (i.severity.rank, i.category))
    return issues, robot_model

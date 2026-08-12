"""Terminal (rich) and Markdown report rendering."""

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .models import Issue, RobotModel, Severity, Workspace

console = Console()

_SEVERITY_STYLE = {
    Severity.CRITICAL: "bold red",
    Severity.WARNING: "bold yellow",
    Severity.INFO: "cyan",
}
_SEVERITY_ICON = {
    Severity.CRITICAL: "\u274c",   # ❌
    Severity.WARNING: "\u26a0",    # ⚠
    Severity.INFO: "\u2139",       # ℹ
}


def print_banner():
    console.print(Panel.fit(
        "[bold cyan]RoboDoc[/bold cyan] — ROS 2 Workspace Assistant",
        border_style="cyan",
    ))


def print_inspect(ws: Workspace, robot_model: Optional[RobotModel]):
    console.print(Panel.fit(f"[bold]Workspace:[/bold] {ws.root}", border_style="cyan"))

    table = Table(title="Packages", show_lines=False)
    table.add_column("Name", style="bold")
    table.add_column("Version")
    table.add_column("Build Type")
    table.add_column("Deps", justify="right")
    table.add_column("URDF/Xacro", justify="right")
    table.add_column("Launch", justify="right")

    for pkg in ws.packages:
        table.add_row(
            pkg.name,
            pkg.version or "-",
            pkg.build_type or "-",
            str(len(pkg.dependencies)),
            str(len(pkg.urdf_files)),
            str(len(pkg.launch_files)),
        )
    console.print(table)

    total_launch = sum(len(p.launch_files) for p in ws.packages)
    total_urdf = sum(len(p.urdf_files) for p in ws.packages)

    summary = Table.grid(padding=(0, 2))
    summary.add_row("Packages", str(len(ws.packages)))
    summary.add_row("Launch files", str(total_launch))
    summary.add_row("URDF/Xacro files", str(total_urdf))
    console.print(Panel(summary, title="Summary", border_style="cyan"))

    if robot_model and (robot_model.links or robot_model.joints):
        rm = Table.grid(padding=(0, 2))
        rm.add_row("Links", str(len(robot_model.links)))
        rm.add_row("Joints", str(len(robot_model.joints)))
        child_links = {j.child for j in robot_model.joints.values() if j.child}
        roots = set(robot_model.links.keys()) - child_links
        rm.add_row("Root link(s)", ", ".join(sorted(roots)) if roots else "(none found)")
        console.print(Panel(rm, title="Robot Model", border_style="magenta"))


def _issue_block(issue: Issue) -> Panel:
    style = _SEVERITY_STYLE[issue.severity]
    icon = _SEVERITY_ICON[issue.severity]
    body = Text()
    body.append(f"[{issue.category}] ", style="bold")
    body.append(issue.message + "\n")
    if issue.suggestion:
        body.append("\nSuggested fix: ", style="italic")
        body.append(issue.suggestion, style="italic")
    if issue.location:
        body.append(f"\n\nLocation: {issue.location}", style="dim")
    return Panel(body, title=f"{icon} {issue.severity.value}", border_style=style.split()[-1])


def print_diagnose(issues: List[Issue]):
    if not issues:
        console.print(Panel.fit(
            "[bold green]No issues found. This workspace looks healthy.[/bold green]",
            border_style="green",
        ))
        return

    for issue in issues:
        console.print(_issue_block(issue))

    counts = {s: sum(1 for i in issues if i.severity == s) for s in Severity}
    console.print(Panel.fit(
        f"[bold red]{counts[Severity.CRITICAL]} critical[/bold red]  "
        f"[bold yellow]{counts[Severity.WARNING]} warning(s)[/bold yellow]  "
        f"[cyan]{counts[Severity.INFO]} info[/cyan]  "
        f"— {len(issues)} total",
        title="Diagnostic Summary",
        border_style="white",
    ))


def render_markdown_report(ws: Workspace, issues: List[Issue], robot_model: Optional[RobotModel]) -> str:
    lines = []
    lines.append("# RoboDoc Diagnostic Report")
    lines.append("")
    lines.append(f"- **Workspace:** `{ws.root}`")
    lines.append(f"- **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"- **Packages:** {len(ws.packages)}")
    lines.append("")

    lines.append("## Packages")
    lines.append("")
    lines.append("| Name | Version | Build Type | Deps | URDF/Xacro | Launch |")
    lines.append("|---|---|---|---|---|---|")
    for pkg in ws.packages:
        lines.append(
            f"| {pkg.name} | {pkg.version or '-'} | {pkg.build_type or '-'} | "
            f"{len(pkg.dependencies)} | {len(pkg.urdf_files)} | {len(pkg.launch_files)} |"
        )
    lines.append("")

    if robot_model and (robot_model.links or robot_model.joints):
        lines.append("## Robot Model")
        lines.append("")
        lines.append(f"- Links: {len(robot_model.links)}")
        lines.append(f"- Joints: {len(robot_model.joints)}")
        lines.append("")

    lines.append("## Diagnostics")
    lines.append("")
    if not issues:
        lines.append("No issues found. This workspace looks healthy.")
    else:
        counts = {s: sum(1 for i in issues if i.severity == s) for s in Severity}
        lines.append(
            f"**{counts[Severity.CRITICAL]} critical, {counts[Severity.WARNING]} warning(s), "
            f"{counts[Severity.INFO]} info — {len(issues)} total**"
        )
        lines.append("")
        for issue in issues:
            icon = _SEVERITY_ICON[issue.severity]
            lines.append(f"### {icon} {issue.severity.value} — [{issue.category}]")
            lines.append("")
            lines.append(issue.message)
            if issue.suggestion:
                lines.append("")
                lines.append(f"**Suggested fix:** {issue.suggestion}")
            if issue.location:
                lines.append("")
                lines.append(f"*Location: `{issue.location}`*")
            lines.append("")
            lines.append("---")
            lines.append("")

    return "\n".join(lines)


def write_markdown_report(ws: Workspace, issues: List[Issue], robot_model: Optional[RobotModel],
                           out_path: Path) -> Path:
    content = render_markdown_report(ws, issues, robot_model)
    out_path.write_text(content)
    return out_path

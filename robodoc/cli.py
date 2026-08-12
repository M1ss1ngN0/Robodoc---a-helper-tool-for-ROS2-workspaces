"""RoboDoc command-line interface."""

import argparse
import sys
from pathlib import Path

from . import __version__
from .diagnostics import run_diagnostics
from .reporter import console, print_banner, print_diagnose, print_inspect, write_markdown_report
from .workspace import scan_workspace

USAGE = """[bold cyan]RoboDoc[/bold cyan] - ROS 2 Workspace Assistant

Usage:
    robodoc inspect              Show a summary of the current workspace
    robodoc diagnose             Run all checks and print issues found
    robodoc report [-o FILE]     Write a Markdown diagnostic report to disk
    robodoc ask "<question>"     (coming soon — natural-language Q&A over your workspace)

Run any command inside a directory that contains a ROS 2 `src/` folder,
e.g.:

    cd ~/ros2_ws
    robodoc diagnose
"""


def _load_workspace_or_exit():
    ws = scan_workspace()
    if ws is None:
        console.print(
            "[bold red]No ROS 2 workspace found.[/bold red] "
            "RoboDoc looks for a `src/` directory in the current folder or any parent.\n"
            "Run this from inside your workspace, e.g. `cd ~/ros2_ws && robodoc diagnose`."
        )
        sys.exit(1)
    if not ws.packages:
        console.print(
            f"[yellow]Found workspace at {ws.root}, but no packages "
            "(package.xml files) were found under src/.[/yellow]"
        )
    return ws


def cmd_inspect(_args):
    ws = _load_workspace_or_exit()
    from .urdf_analyzer import analyze_robot_model
    all_urdf = [f for p in ws.packages for f in p.urdf_files]
    robot_model = None
    if all_urdf:
        robot_model, _ = analyze_robot_model(all_urdf)
    print_inspect(ws, robot_model)


def cmd_diagnose(_args):
    ws = _load_workspace_or_exit()
    issues, _robot_model = run_diagnostics(ws)
    print_diagnose(issues)
    # Non-zero exit code if there's a critical issue — useful in CI.
    if any(i.severity.value == "CRITICAL" for i in issues):
        sys.exit(2)


def cmd_report(args):
    ws = _load_workspace_or_exit()
    issues, robot_model = run_diagnostics(ws)
    out_path = Path(args.output) if args.output else ws.root / "robodoc_report.md"
    write_markdown_report(ws, issues, robot_model, out_path)
    console.print(f"[bold green]Report written to {out_path}[/bold green]")


def cmd_ask(args):
    console.print(
        "[yellow]`robodoc ask` is not implemented yet.[/yellow]\n"
        "RoboDoc currently does deterministic, rule-based analysis only — "
        "no AI/LLM involved. Natural-language Q&A on top of `robodoc diagnose` "
        "output is planned as a future enhancement.\n\n"
        f"Your question was: \"{args.question}\""
    )


def build_parser():
    parser = argparse.ArgumentParser(prog="robodoc", add_help=True)
    parser.add_argument("--version", action="version", version=f"robodoc {__version__}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("inspect", help="Show a summary of the current workspace").set_defaults(func=cmd_inspect)
    sub.add_parser("diagnose", help="Run all checks and print issues found").set_defaults(func=cmd_diagnose)

    report_p = sub.add_parser("report", help="Write a Markdown diagnostic report to disk")
    report_p.add_argument("-o", "--output", help="Output file path (default: robodoc_report.md)")
    report_p.set_defaults(func=cmd_report)

    ask_p = sub.add_parser("ask", help="(coming soon) Ask a natural-language question")
    ask_p.add_argument("question", nargs="?", default="")
    ask_p.set_defaults(func=cmd_ask)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        print_banner()
        console.print(USAGE)
        return

    args.func(args)


if __name__ == "__main__":
    main()

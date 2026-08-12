# RoboDoc

**RoboDoc turns an opaque ROS 2 workspace into a plain-English diagnostic report.**

It's a deterministic, rule-based CLI tool — no AI, no network calls, no telemetry.
It reads your `src/` folder (`package.xml`, URDF/Xacro, launch files) and tells you
what's there and what's likely broken, in the terminal, in seconds.

```
cd ~/ros2_ws
robodoc diagnose
```

```
❌ CRITICAL
[URDF] Joint "left_wheel_joint" references undefined child link "left_wheel".
Suggested fix: Define <link name="left_wheel"/> or correct the child reference.

⚠ WARNING
[ODOMETRY] Wheel radius mismatch: "wheel_left" = 0.050 m, "right_wheel" = 0.047 m (6.0% difference).
...
```

> AI/LLM-assisted `robodoc ask` is a **planned future enhancement**, not part of this
> build. Everything in this version is plain rule-based static analysis — that's the
> whole pitch: it's explainable, offline, and instant.

---

## What it actually checks today

| Area | Check |
|---|---|
| **Workspace** | Finds `src/`, enumerates every package with a `package.xml` |
| **package.xml** | Parses name/version/description/build type/dependencies; flags XML syntax errors |
| **Dependencies** | Cross-checks declared deps against other workspace packages and (if `ROS_DISTRO` is sourced) installed system packages |
| **URDF / Xacro** | Parses links & joints (incl. basic `xacro:property` substitution); flags joints pointing at undefined parent/child links, missing/duplicate root links, unconnected links |
| **Odometry** | Compares left/right wheel `<cylinder radius>` values and flags asymmetry that would bias dead-reckoning |
| **Launch files** | Static-scans `.launch.py` for `package='...'` / `get_package_share_directory(...)` references and flags ones that don't exist in the workspace (never executes the launch file) |

## Commands

```
robodoc                 # show usage
robodoc inspect          # workspace + robot model summary
robodoc diagnose         # run all checks, print issues (exit code 2 if any CRITICAL — CI-friendly)
robodoc report [-o FILE] # write the same diagnostics as a Markdown report (default: robodoc_report.md)
robodoc ask "<question>" # stub — explains that AI Q&A is a future enhancement
```

---

## Deployment

### Option A — Try it instantly against the included broken demo (no ROS install needed)

```bash
git clone <your-repo-url> robodoc
cd robodoc
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

cd examples/broken_robot
robodoc inspect
robodoc diagnose
```

This demo workspace (`examples/broken_robot/`) has three intentional bugs baked in —
a URDF link/joint name mismatch, an asymmetric wheel radius, and a launch file
pointing at a nonexistent package name — specifically so you always have something
to show in a demo.

### Option B — Install into your real ROS 2 workspace

```bash
pip install --user robodoc      # once it's published to PyPI, or:
pip install -e /path/to/robodoc # local editable install, works today

source /opt/ros/<distro>/setup.bash   # optional but recommended — enables full
                                       # system-dependency checking
cd ~/ros2_ws
robodoc diagnose
```

`pip install --user` puts the `robodoc` command on your `PATH` without touching
system Python. If it's not found afterward, make sure `~/.local/bin` is on `PATH`.

### Option C — pipx (isolated, recommended for a CLI tool like this)

```bash
pipx install /path/to/robodoc
robodoc --version
```

pipx gives RoboDoc its own virtual environment automatically, so it can't collide
with `rclpy`/`colcon`/other ROS Python packages on your system.

### Option D — Future: system package

Once the tool is stable, the natural next step is a `.deb`:

```bash
sudo apt install ros-jazzy-robodoc
```

That's **not** built yet — Option A/B/C are how you actually ship this today. Don't
let packaging become the project; a `pip`-installable CLI is already a complete,
demoable product.

### CI usage

`robodoc diagnose` exits with status code `2` if any `CRITICAL` issue is found, `0`
otherwise — so it can gate a build:

```yaml
- run: robodoc diagnose
```

---

## Project layout

```
robodoc/
├── robodoc/
│   ├── cli.py                # argparse entry point (robodoc inspect/diagnose/report/ask)
│   ├── workspace.py          # finds src/, enumerates packages
│   ├── package_parser.py     # package.xml → RosPackage
│   ├── urdf_analyzer.py      # URDF/Xacro → RobotModel + structural issues
│   ├── launch_analyzer.py    # static scan of .launch.py for bad package refs
│   ├── dependency_checker.py # package.xml deps vs workspace/system
│   ├── diagnostics.py        # runs every analyzer, aggregates Issues
│   ├── reporter.py           # rich terminal output + Markdown report
│   └── models.py             # shared dataclasses (Issue, RosPackage, RobotModel, ...)
├── tests/                    # pytest — run with `python -m pytest`
├── examples/broken_robot/    # deliberately-broken demo workspace
├── pyproject.toml
└── README.md
```

## Why URDF parsing isn't "full xacro"

`urdf_analyzer.py` handles plain URDF and Xacro files that use
`<xacro:property>` substitution (the common case for hobbyist/hackathon robots).
It does **not** expand `<xacro:macro>` calls — that requires a real xacro
interpreter. If RoboDoc finds a file with zero parsed links/joints, it tells you
that explicitly rather than guessing, and suggests running the file through the
real `xacro` tool first (`xacro robot.urdf.xacro > /tmp/robot.urdf`) and pointing
RoboDoc at the expanded output. That's a clearly-labeled Phase 2 improvement, not
a silent limitation.

## What's explicitly out of scope (for now)

Matches the project's own MVP philosophy — don't build these yet:
full TF-tree runtime introspection, controller_manager/YAML cross-checking,
`robodoc migrate` (Humble → Jazzy), `robodoc fix` (auto-editing files), and any
AI/LLM integration (`robodoc ask`). All are natural next phases once the
deterministic core (this repo) is solid.

## License

MIT — see `LICENSE`.

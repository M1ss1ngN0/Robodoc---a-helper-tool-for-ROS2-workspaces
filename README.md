# RoboDoc

> **A simple diagnostic tool for ROS 2 workspaces.**

Working with ROS 2 often means dealing with many interconnected files: packages, URDF/Xacro robot descriptions, launch files, and dependencies. A small mistake in one of them can lead to confusing errors that take far longer to track down than the mistake itself.

**RoboDoc helps make that process easier.**

It scans a ROS 2 workspace, looks for common structural and configuration problems, and presents the results as a clear diagnostic report.

```bash
cd ~/ros2_ws
robodoc diagnose
```

Example:

```text
❌ CRITICAL
[URDF] Joint "left_wheel_joint" references undefined child link "left_wheel".

Suggested fix:
Define <link name="left_wheel"/> or correct the child reference.


⚠ WARNING
[ODOMETRY] Wheel radius mismatch detected.

wheel_left  = 0.050 m
wheel_right = 0.047 m

Difference: 6.0%

This may introduce systematic odometry drift.
```

RoboDoc is a deterministic, rule-based CLI tool. It works locally and does not require internet access, cloud services, AI APIs, or telemetry.

---

## Features

### ROS 2 Workspace Inspection

RoboDoc locates the workspace `src/` directory and identifies ROS 2 packages through their `package.xml` files.

### Package Analysis

It reads package metadata such as:

- Package name
- Version
- Description
- Build type
- Declared dependencies

Invalid or malformed XML files are also reported.

### Dependency Checking

Declared dependencies are checked against:

- Other packages available in the workspace
- Installed ROS packages when `ROS_DISTRO` is available

### URDF and Xacro Analysis

RoboDoc examines robot description files and looks for common structural problems, including:

- Undefined parent or child links
- Missing or duplicate root links
- Unconnected links
- Basic `xacro:property` substitution

### Odometry Checks

For differential-drive robots, RoboDoc compares detected wheel radii and reports significant differences that could introduce systematic odometry drift.

### Launch File Analysis

Python launch files are statically scanned for package references, including:

```python
package='robot_package'
```

and:

```python
get_package_share_directory('robot_package')
```

References to unavailable workspace packages are reported without executing the launch file.

### Diagnostic Reports

Results can be viewed directly in the terminal or exported as a Markdown report.

### Offline by Design

RoboDoc performs its analysis locally. It does not send workspace files or diagnostic data to external services.

---

## Installation

### Install from Source

```bash
git clone https://github.com/M1ss1ngN0/Robodoc---a-helper-tool-for-ROS2-workspaces.git
cd Robodoc---a-helper-tool-for-ROS2-workspaces

python3 -m venv .venv
source .venv/bin/activate

pip install -e .
```

Verify the installation:

```bash
robodoc --version
```

---

## Usage

Run RoboDoc from the root of a ROS 2 workspace.

### Inspect a Workspace

```bash
cd ~/ros2_ws
robodoc inspect
```

This provides a summary of the workspace, including detected packages and robot description files.

### Run Diagnostics

```bash
robodoc diagnose
```

This runs all available checks and reports detected issues.

The command returns:

- `0` when no critical issues are found
- `2` when one or more critical issues are detected

This also makes RoboDoc suitable for automated validation and CI workflows.

### Generate a Report

```bash
robodoc report
```

By default, the report is saved as:

```text
robodoc_report.md
```

To choose a different output file:

```bash
robodoc report -o diagnostic_report.md
```

---

## Try the Included Demo

The repository includes a small ROS 2 workspace with intentional errors for demonstration and testing.

```bash
cd examples/broken_robot

robodoc inspect
robodoc diagnose
```

The example contains issues such as:

- An invalid URDF link reference
- Asymmetric wheel radii
- A launch file referencing a nonexistent package

This provides a quick way to see RoboDoc's diagnostics without modifying an existing project.

---

## How It Works

```text
ROS 2 Workspace
       │
       ▼
Workspace Scanner
       │
       ├──────────────┐
       ▼              ▼
Package Parser    Robot Parser
       │              │
       ▼              ▼
Dependency      URDF / Xacro
Analysis         Analysis
       │              │
       └──────┬───────┘
              │
              ▼
       Launch File Analysis
              │
              ▼
       Diagnostics Engine
              │
       ┌──────┴──────┐
       ▼             ▼
 Terminal Output   Markdown Report
```

RoboDoc does not execute launch files or modify the workspace. It only reads and analyzes relevant project files.

---

## Project Structure

```text
robodoc/
├── robodoc/
│   ├── cli.py
│   ├── workspace.py
│   ├── package_parser.py
│   ├── urdf_analyzer.py
│   ├── launch_analyzer.py
│   ├── dependency_checker.py
│   ├── diagnostics.py
│   ├── reporter.py
│   └── models.py
│
├── tests/
├── examples/
│   └── broken_robot/
│
├── pyproject.toml
├── README.md
└── LICENSE
```

---

## Current Scope

The current version focuses on static analysis of common ROS 2 workspace files.

Supported areas include:

- `package.xml`
- URDF
- Basic Xacro property substitution
- Python launch file package references
- Workspace dependency relationships

The goal is not to replace existing ROS 2 debugging tools, but to provide a quick first-pass diagnostic tool that can help developers understand what may be wrong before manually digging through an entire workspace.

---

## Limitations

Complex Xacro files containing macros are not fully expanded internally. RoboDoc currently supports basic `xacro:property` substitution and reports when a robot description cannot be fully analyzed.

Runtime diagnostics such as live TF tree inspection, controller validation, topic analysis, and ROS graph introspection are outside the scope of the current version.

---

## Future Development

Possible future additions include:

- Full Xacro macro support
- TF tree validation
- Controller and YAML configuration checks
- Runtime ROS graph diagnostics
- ROS distribution compatibility checks
- Interactive repair suggestions
- AI-assisted workspace queries

---

## CI Usage

RoboDoc can also be included in automated validation workflows:

```yaml
- name: Analyze ROS 2 Workspace
  run: robodoc diagnose
```

The command returns a non-zero exit code when critical issues are detected.

---

## Why RoboDoc?

ROS 2 gives developers a lot of flexibility, but that flexibility also means that a project can contain many interconnected components. When something breaks, the actual cause may be hidden behind a long terminal log or appear somewhere completely different from where the error originated.

RoboDoc brings some of those checks together in one place. It gives developers a quick overview of their workspace and points out common issues in a straightforward way.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

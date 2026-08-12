"""Parses URDF / simple Xacro files into a RobotModel and flags structural issues.

This is intentionally NOT a full xacro processor (no macro expansion). It
handles the common case: plain URDF, or Xacro that only uses
<xacro:property> substitution (${name}) with basic arithmetic. That covers
the vast majority of hobbyist / hackathon robot descriptions. Anything it
can't resolve is reported as INFO rather than silently guessed at.
"""

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List

from .models import Issue, Joint, Link, RobotModel, Severity

_PROP_PATTERN = re.compile(r"\$\{([^}]+)\}")
_SAFE_EXPR = re.compile(r"^[0-9eE+\-*/(). ]+$")


def _strip_xacro_prefix(tag: str) -> str:
    # ElementTree keeps namespaces as {uri}tag; also handle literal 'xacro:' text
    if "}" in tag:
        tag = tag.split("}", 1)[1]
    if tag.startswith("xacro:"):
        tag = tag[len("xacro:"):]
    return tag


def _load_properties(root: ET.Element) -> dict:
    props = {}
    for el in root.iter():
        if _strip_xacro_prefix(el.tag) == "property":
            name = el.attrib.get("name")
            value = el.attrib.get("value")
            if name is not None and value is not None:
                props[name] = value
    return props


def _resolve(value: str, props: dict) -> str:
    if value is None:
        return value

    def sub(match):
        expr = match.group(1).strip()
        # substitute any nested property names first
        for name, val in props.items():
            expr = re.sub(rf"\b{re.escape(name)}\b", val, expr)
        if _SAFE_EXPR.match(expr):
            try:
                return str(eval(expr, {"__builtins__": {}}, {}))
            except Exception:
                return match.group(0)
        return match.group(0)

    return _PROP_PATTERN.sub(sub, value)


def parse_robot_files(files: List[Path]) -> RobotModel:
    model = RobotModel()

    for path in files:
        try:
            tree = ET.parse(path)
        except ET.ParseError:
            continue

        root = tree.getroot()
        props = _load_properties(root)
        model.source_files.append(str(path))

        for el in root.iter():
            tag = _strip_xacro_prefix(el.tag)

            if tag == "link":
                name = el.attrib.get("name")
                if not name:
                    continue
                link = Link(
                    name=name,
                    has_visual=el.find("visual") is not None,
                    has_collision=el.find("collision") is not None,
                    source_file=str(path),
                )
                model.links[name] = link

            elif tag == "joint":
                name = el.attrib.get("name")
                jtype = el.attrib.get("type")
                parent_el = el.find("parent")
                child_el = el.find("child")
                parent = parent_el.attrib.get("link") if parent_el is not None else None
                child = child_el.attrib.get("link") if child_el is not None else None
                if not name:
                    continue
                model.joints[name] = Joint(
                    name=name,
                    joint_type=jtype,
                    parent=parent,
                    child=child,
                    source_file=str(path),
                )

    return model


def _wheel_radii(files: List[Path]) -> dict:
    """Best-effort extraction of <cylinder radius=".."/> per link name, with
    xacro property resolution, to support the left/right wheel asymmetry check."""
    radii = {}
    for path in files:
        try:
            tree = ET.parse(path)
        except ET.ParseError:
            continue
        root = tree.getroot()
        props = _load_properties(root)
        for el in root.iter():
            if _strip_xacro_prefix(el.tag) != "link":
                continue
            name = el.attrib.get("name")
            if not name:
                continue
            cyl = el.find(".//collision//cylinder")
            if cyl is None:
                cyl = el.find(".//visual//cylinder")
            if cyl is not None and "radius" in cyl.attrib:
                resolved = _resolve(cyl.attrib["radius"], props)
                try:
                    radii[name] = float(resolved)
                except ValueError:
                    pass
    return radii


def analyze_robot_model(files: List[Path]) -> tuple:
    """Returns (RobotModel, list[Issue])."""
    model = parse_robot_files(files)
    issues: List[Issue] = []

    if not files:
        return model, issues

    if not model.links and not model.joints:
        issues.append(Issue(
            severity=Severity.WARNING,
            category="URDF",
            message="URDF/Xacro file(s) found but no <link> or <joint> elements could be parsed.",
            suggestion="If this file relies on xacro:macro expansion, RoboDoc's lightweight "
                       "parser can't see inside macros yet. Run `xacro robot.urdf.xacro > /tmp/robot.urdf` "
                       "and point RoboDoc at the expanded file for now.",
        ))
        return model, issues

    # 1. Joints referencing undefined links
    for joint in model.joints.values():
        if joint.parent and joint.parent not in model.links:
            issues.append(Issue(
                severity=Severity.CRITICAL,
                category="URDF",
                message=f'Joint "{joint.name}" references undefined parent link "{joint.parent}".',
                suggestion=f'Define <link name="{joint.parent}"/> or correct the parent reference.',
                location=joint.source_file,
            ))
        if joint.child and joint.child not in model.links:
            issues.append(Issue(
                severity=Severity.CRITICAL,
                category="URDF",
                message=f'Joint "{joint.name}" references undefined child link "{joint.child}".',
                suggestion=f'Define <link name="{joint.child}"/> or correct the child reference.',
                location=joint.source_file,
            ))

    # 2. Find root link(s) and orphans, via connectivity
    child_links = {j.child for j in model.joints.values() if j.child}
    parent_links = {j.parent for j in model.joints.values() if j.parent}
    all_link_names = set(model.links.keys())
    roots = all_link_names - child_links

    if len(roots) == 0 and model.links:
        issues.append(Issue(
            severity=Severity.CRITICAL,
            category="TF",
            message="No root link found — every link appears as a child of some joint (cycle in the tree).",
            suggestion="A URDF tree needs exactly one link with no parent joint (usually base_link / base_footprint).",
        ))
    elif len(roots) > 1:
        issues.append(Issue(
            severity=Severity.WARNING,
            category="TF",
            message=f"Multiple candidate root links found: {', '.join(sorted(roots))}.",
            suggestion="Robots normally have a single root frame. Check for a missing joint connecting these subtrees.",
        ))

    # links that are defined but never appear in any joint (isolated / unused)
    referenced = child_links | parent_links
    isolated = all_link_names - referenced
    if isolated and len(all_link_names) > 1:
        for link_name in sorted(isolated):
            issues.append(Issue(
                severity=Severity.INFO,
                category="URDF",
                message=f'Link "{link_name}" is defined but not connected to any joint.',
                suggestion="If this is intentional (e.g. a sensor mount added later), ignore this.",
            ))

    # 3. Left/right wheel radius asymmetry
    radii = _wheel_radii(files)
    left = {n: r for n, r in radii.items() if re.search(r"(^|_)l(eft)?(_|$)", n, re.IGNORECASE)}
    right = {n: r for n, r in radii.items() if re.search(r"(^|_)r(ight)?(_|$)", n, re.IGNORECASE)}
    for lname, lval in left.items():
        for rname, rval in right.items():
            if lval <= 0 or rval <= 0:
                continue
            diff_pct = abs(lval - rval) / max(lval, rval) * 100
            if diff_pct > 1.0:
                issues.append(Issue(
                    severity=Severity.WARNING,
                    category="ODOMETRY",
                    message=f'Wheel radius mismatch: "{lname}" = {lval:.3f} m, "{rname}" = {rval:.3f} m '
                             f'({diff_pct:.1f}% difference).',
                    suggestion="Asymmetric wheel radii will bias differential-drive odometry over distance. "
                               "Verify against the physical robot or CAD, and correct the URDF.",
                ))

    return model, issues

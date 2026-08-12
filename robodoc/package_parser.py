"""Parses ROS 2 package.xml manifests."""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

from .models import RosPackage

DEPEND_TAGS = (
    "depend",
    "build_depend",
    "build_export_depend",
    "exec_depend",
    "run_depend",
    "test_depend",
    "buildtool_depend",
)


def parse_package_xml(path: Path) -> Optional[RosPackage]:
    try:
        tree = ET.parse(path)
    except ET.ParseError as e:
        # Still register the package so it shows up as broken, rather than
        # silently disappearing from the workspace.
        return RosPackage(name=path.parent.name, path=path.parent, parse_error=str(e))

    root = tree.getroot()

    def text_of(tag):
        el = root.find(tag)
        return el.text.strip() if el is not None and el.text else None

    name = text_of("name") or path.parent.name
    version = text_of("version")
    description = text_of("description")

    build_type = None
    export = root.find("export")
    if export is not None:
        bt = export.find("build_type")
        if bt is not None and bt.text:
            build_type = bt.text.strip()

    deps = []
    for tag in DEPEND_TAGS:
        for el in root.findall(tag):
            if el.text and el.text.strip():
                deps.append(el.text.strip())

    return RosPackage(
        name=name,
        path=path.parent,
        version=version,
        description=description,
        build_type=build_type,
        dependencies=sorted(set(deps)),
    )

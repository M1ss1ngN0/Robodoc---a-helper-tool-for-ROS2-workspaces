"""Shared data structures used across RoboDoc's analyzers."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    WARNING = "WARNING"
    INFO = "INFO"

    @property
    def rank(self) -> int:
        return {"CRITICAL": 0, "WARNING": 1, "INFO": 2}[self.value]


@dataclass
class Issue:
    severity: Severity
    category: str
    message: str
    suggestion: Optional[str] = None
    location: Optional[str] = None


@dataclass
class RosPackage:
    name: str
    path: Path
    version: Optional[str] = None
    description: Optional[str] = None
    build_type: Optional[str] = None  # ament_cmake / ament_python
    dependencies: list = field(default_factory=list)
    urdf_files: list = field(default_factory=list)
    launch_files: list = field(default_factory=list)
    parse_error: Optional[str] = None


@dataclass
class Link:
    name: str
    has_visual: bool = False
    has_collision: bool = False
    source_file: Optional[str] = None


@dataclass
class Joint:
    name: str
    joint_type: Optional[str]
    parent: Optional[str]
    child: Optional[str]
    source_file: Optional[str] = None


@dataclass
class RobotModel:
    links: dict = field(default_factory=dict)     # name -> Link
    joints: dict = field(default_factory=dict)     # name -> Joint
    source_files: list = field(default_factory=list)


@dataclass
class Workspace:
    root: Path
    src: Path
    packages: list = field(default_factory=list)   # list[RosPackage]

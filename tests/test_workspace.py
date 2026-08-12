from pathlib import Path

from robodoc.workspace import scan_workspace


def make_pkg(src: Path, name: str, deps=()):
    pkg_dir = src / name
    pkg_dir.mkdir(parents=True)
    deps_xml = "\n".join(f"  <depend>{d}</depend>" for d in deps)
    (pkg_dir / "package.xml").write_text(f"""<?xml version="1.0"?>
<package format="3">
  <name>{name}</name>
  <version>0.0.1</version>
  <description>test</description>
  <maintainer email="a@b.com">a</maintainer>
  <license>MIT</license>
{deps_xml}
</package>
""")
    return pkg_dir


def test_scan_finds_packages(tmp_path):
    src = tmp_path / "src"
    make_pkg(src, "pkg_a", deps=["rclpy"])
    make_pkg(src, "pkg_b", deps=["pkg_a"])

    ws = scan_workspace(tmp_path)
    assert ws is not None
    names = sorted(p.name for p in ws.packages)
    assert names == ["pkg_a", "pkg_b"]


def test_no_workspace_returns_none(tmp_path):
    ws = scan_workspace(tmp_path / "not_a_workspace")
    assert ws is None

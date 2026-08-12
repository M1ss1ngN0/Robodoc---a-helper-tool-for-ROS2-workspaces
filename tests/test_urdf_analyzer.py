import textwrap
from pathlib import Path

from robodoc.urdf_analyzer import analyze_robot_model


def write(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "robot.urdf"
    p.write_text(textwrap.dedent(content))
    return p


def test_detects_undefined_child_link(tmp_path):
    p = write(tmp_path, """
        <robot name="r">
          <link name="base_link"/>
          <joint name="j1" type="fixed">
            <parent link="base_link"/>
            <child link="does_not_exist"/>
          </joint>
        </robot>
    """)
    model, issues = analyze_robot_model([p])
    messages = [i.message for i in issues]
    assert any("does_not_exist" in m and "child" in m for m in messages)


def test_clean_robot_has_no_critical_issues(tmp_path):
    p = write(tmp_path, """
        <robot name="r">
          <link name="base_link"/>
          <link name="wheel"/>
          <joint name="j1" type="continuous">
            <parent link="base_link"/>
            <child link="wheel"/>
          </joint>
        </robot>
    """)
    model, issues = analyze_robot_model([p])
    assert len(model.links) == 2
    assert len(model.joints) == 1
    assert not any(i.severity.value == "CRITICAL" for i in issues)


def test_wheel_radius_asymmetry_detected(tmp_path):
    p = write(tmp_path, """
        <robot name="r">
          <link name="base_link"/>
          <link name="left_wheel">
            <collision><geometry><cylinder radius="0.05" length="0.02"/></geometry></collision>
          </link>
          <link name="right_wheel">
            <collision><geometry><cylinder radius="0.04" length="0.02"/></geometry></collision>
          </link>
          <joint name="jl" type="continuous">
            <parent link="base_link"/><child link="left_wheel"/>
          </joint>
          <joint name="jr" type="continuous">
            <parent link="base_link"/><child link="right_wheel"/>
          </joint>
        </robot>
    """)
    _, issues = analyze_robot_model([p])
    assert any(i.category == "ODOMETRY" for i in issues)

#!/usr/bin/env python3
"""Run synthetic end-to-end checks for every packaged converter route."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
SKILL = ROOT / "skills" / "chatcut-final-cut-compound-handoff"
SCRIPTS = SKILL / "scripts"


def run(*args: str) -> str:
    completed = subprocess.run(
        [sys.executable, *args],
        check=True,
        text=True,
        capture_output=True,
    )
    return completed.stdout


def assert_cuts_only(path: Path) -> None:
    payload = path / "Info.fcpxml" if path.is_dir() else path
    root = ET.parse(payload).getroot()
    projects = root.findall("./project") + root.findall("./library/event/project")
    project = projects[-1]
    spine = project.find("./sequence/spine")
    assert spine is not None
    assert len(list(spine)) == 2
    assert not spine.findall("./*/adjust-transform")
    assert not spine.findall("./*/timeMap")


def test_captions(payload: Path) -> None:
    sys.path.insert(0, str(ROOT / "skills/final-cut-aroll-captions/scripts"))
    from add_captions import attach
    raw = (FIXTURES / "cut-captions.srt").read_bytes()
    root = ET.parse(payload).getroot()
    before = ET.tostring(root.find("resources"))
    report = attach(root, raw)
    assert report["captions"] == 3 and report["cross_cut"] == 1
    assert ET.tostring(root.find("resources")) == before
    clips = root.findall("./library/event/project/sequence/spine/ref-clip")
    assert [len(c.findall("caption")) for c in clips] == [2, 1]
    assert clips[1].findtext("caption/text/text-style") == "第二段\n下一行"
    for invalid in (raw.replace(b"02,800", b"00,500"), raw.replace(b"04,000", b"09,000"),
                    raw.replace(b"01,000", b"00,201")):
        try:
            attach(ET.parse(payload).getroot(), invalid)
        except ValueError:
            continue
        raise AssertionError("bad subtitle input accepted")
    print("caption_roundtrip=ok rejected_bad_inputs=3")


def main() -> None:
    chatcut = FIXTURES / "chatcut-cuts.xml"
    compound = FIXTURES / "final-cut-compound.fcpxml"
    inline_sync = FIXTURES / "final-cut-inline-sync.fcpxmld"

    with tempfile.TemporaryDirectory(prefix="chatcut-workflow-skills-") as raw:
        temp = Path(raw)

        compound_output = temp / "compound-output.fcpxmld"
        report = run(
            str(SCRIPTS / "apply_chatcut_to_compound_fcpxml.py"),
            "--chatcut", str(chatcut),
            "--fcpxml-source", str(compound),
            "--output", str(compound_output),
            "--name", "Synthetic Compound Output",
            "--cuts-only",
        )
        assert "ignored_visual_clips=1" in report
        run(
            str(SCRIPTS / "validate_fcpxml_handoff.py"),
            "--input", str(compound_output),
            "--expect-cuts-only",
        )
        assert_cuts_only(compound_output)
        test_captions(compound_output / "Info.fcpxml")
        compound_root = ET.parse(compound_output / "Info.fcpxml").getroot()
        compound_cuts = compound_root.findall("./library/event/project/sequence/spine/ref-clip")
        assert [clip.get("useAudioSubroles") for clip in compound_cuts] == ["1", "1"]

        sync_output = temp / "sync-output.fcpxmld"
        run(
            str(SCRIPTS / "sync_chatcut_into_fcpxmld.py"),
            "--chatcut", str(chatcut),
            "--fcpxmld", str(inline_sync),
            "--output", str(sync_output),
            "--project", "Synthetic Sync Project",
            "--name", "Synthetic Sync Output",
            "--cuts-only",
        )
        run(
            str(SCRIPTS / "validate_fcpxml_handoff.py"),
            "--input", str(sync_output),
            "--project", "Synthetic Sync Output",
            "--expect-cuts-only",
        )
        assert_cuts_only(sync_output)

        standalone_output = temp / "standalone.fcpxml"
        run(
            str(SCRIPTS / "convert_xmeml_to_fcpxml.py"),
            str(chatcut), str(standalone_output),
            "--source", "/synthetic/Synthetic.mov",
            "--cuts-only",
        )
        run(
            str(SCRIPTS / "validate_fcpxml_handoff.py"),
            "--input", str(standalone_output),
            "--expect-cuts-only",
        )
        assert_cuts_only(standalone_output)

    print("converter_routes=3")
    print(run(str(ROOT / "tests" / "test_voice.py")).strip())


if __name__ == "__main__":
    main()

"""Hosted infrastructure check only. Does not certify a Helium build."""
import subprocess
import sys
import tempfile
from pathlib import Path

import cloud_stage
import smoke_test


def main(chrome):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        src = root / "build/src"
        out = src / "out/Default"
        out.mkdir(parents=True)
        (src / "BUILD.gn").touch()
        (out / "build.ninja").write_text("fixture")
        subprocess.run([cloud_stage.find_7z(), "a", "-tzip", "fixture.zip",
                        r"build\src", "-mx=3", "-mtc=on"], cwd=root, check=True)
        restored = root / "restored"
        cloud_stage.restore_artifact(restored, root)
        if (restored / "build/src/out/Default/build.ninja").read_text() != "fixture":
            raise RuntimeError("checkpoint mismatch")
        checks = [smoke_test.check_version(chrome),
                  smoke_test.check_headless(chrome, root, 60),
                  *smoke_test.check_launch(chrome, root, 60, True)]
        for check in checks:
            print(check)
        return int(any(c["required"] and not c["ok"] for c in checks))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))

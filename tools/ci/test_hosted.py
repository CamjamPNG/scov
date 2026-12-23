"""Hosted infrastructure check only. Does not certify a Helium build."""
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
        for rel in cloud_stage.TEST_LINKS:
            link = root / rel
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(out, target_is_directory=False)
            (link.parent / "keep.txt").write_text("neighbor")
        cloud_stage.archive_tree(root, root / "fixture.zip")
        restored = root / "restored"
        cloud_stage.restore_artifact(restored, root)
        if (restored / "build/src/out/Default/build.ninja").read_text() != "fixture":
            raise RuntimeError("checkpoint mismatch")
        for rel in cloud_stage.TEST_LINKS:
            link = restored / rel
            if link.exists() or link.is_symlink() or (link.parent / "keep.txt").read_text() != "neighbor":
                raise RuntimeError(f"incorrect checkpoint filtering at {rel}")
        print("Checkpoint round trip passed", flush=True)
        checks = [smoke_test.check_version(chrome),
                  smoke_test.check_headless(chrome, root, 60),
                  *smoke_test.check_launch(chrome, root, 60, True)]
        for check in checks:
            print(check)
        return int(any(c["required"] and not c["ok"] for c in checks))


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))

# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import demo
import package
import pytest

import emanual

ROOT = Path(package.__file__).resolve().parent.parent


def test_release_zip(tmp_path):
    path = package.build(tmp_path)
    assert path.read_bytes() == package.build(tmp_path).read_bytes()
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        archive.extractall(tmp_path / "card")
    assert all(name.startswith(("roms/tools/eManuAL", "roms/tools/images/eManuAL-")) for name in names)
    assert [n for n in names if n.endswith(".sh")] == ["roms/tools/eManuAL.sh"]
    assert not any("__pycache__" in n or "/dev/" in n or "/tests/" in n for n in names)

    # The unpacked copy must work alone, from its own folder, and leave nothing behind.
    app = tmp_path / "card/roms/tools/eManuAL"
    before = sorted(tmp_path.rglob("*"))
    code = "import emanual.app, emanual.ui as u, pygame as p; p.font.init(); print(u.Canvas().width('ok'))"
    result = subprocess.run([sys.executable, "-B", "-c", code], cwd=app, capture_output=True, text=True)
    assert result.returncode == 0 and int(result.stdout.split()[-1]) > 0, result.stderr
    assert sorted(tmp_path.rglob("*")) == before


def test_the_program_that_reads_scans_needs_nothing_from_the_firmware(tmp_path):
    with zipfile.ZipFile(package.build(tmp_path)) as archive:
        folder = "roms/tools/eManuAL/emanual/tesseract/"
        program = archive.read(folder + "tesseract")
        assert archive.getinfo(folder + "tesseract").external_attr >> 16 == 0o755
        assert b"Apache License" in archive.read(folder + "LICENSE_TESSERACT.txt")
        assert b"Leptonica" in archive.read(folder + "LICENSE_LEPTONICA.txt")
        assert archive.getinfo(folder + "eng.traineddata").file_size > 4_000_000
    assert program[:5] == b"\x7fELF\x02" and int.from_bytes(program[18:20], "little") == 183     # 64-bit ARM
    start, size, count = (int.from_bytes(program[at:at + wide], "little") for at, wide in ((32, 8), (54, 2), (56, 2)))
    kinds = [int.from_bytes(program[at:at + 4], "little") for at in range(start, start + size * count, size)]
    assert 1 in kinds and 3 not in kinds        # it asks for no loader, so it has every library inside


@pytest.mark.parametrize("al", [True, False])
def test_the_unpacked_copy_runs_and_closes(tmp_path, al):
    """The real main loop, from the release zip, on a pretend card. Also with all of AL's files deleted, as
    in a version that somebody shares without him."""
    with zipfile.ZipFile(package.build(tmp_path)) as archive:
        archive.extractall(tmp_path / "card")
    if not al:
        shutil.rmtree(tmp_path / "card/roms/tools/eManuAL/emanual/character")
        shutil.rmtree(tmp_path / "card/roms/tools/images")
    platform = demo.build("single", str(tmp_path))
    before = sorted((tmp_path / "card").rglob("*"))
    code = f"""
import dataclasses, pygame
from emanual import __main__, app, platforms
quit_soon, update = 40, app.App.update
def counted(self, now):
    global quit_soon
    quit_soon -= 1
    quit_soon or pygame.event.post(pygame.event.Event(pygame.QUIT))
    update(self, now)
app.App.update = counted
platforms.detect = lambda: dataclasses.replace(platforms.KNULLI, es_systems=(), es_input=(), home={platform.home!r}, root={platform.root!r})
__main__.main()
print("closed")"""
    result = subprocess.run([sys.executable, "-B", "-c", code], cwd=tmp_path / "card/roms/tools/eManuAL",
                            capture_output=True, text=True, timeout=30)
    assert result.stdout.endswith("closed\n"), result.stderr
    assert sorted((tmp_path / "card").rglob("*")) == before


def test_the_licence_and_the_credit_go_everywhere():
    licence, notice = (ROOT / "LICENSE").read_text(), (ROOT / "NOTICE").read_text()
    assert "GNU GENERAL PUBLIC LICENSE" in licence and "Version 3" in licence
    assert f"eManuAL by {emanual.__author__}, {emanual.HOME_PAGE}" in notice
    assert "memROMry by Benjamin Gorman, https://github.com/benjgorman/memromry" in notice      # built from it
    assert {"roms/tools/eManuAL/LICENSE.txt", "roms/tools/eManuAL/NOTICE.txt"} <= package.CONTENTS.keys()
    sources = [ROOT / "eManuAL.sh", *(path for folder in ("emanual", "dev", "tests")
                                       for path in (ROOT / folder).rglob("*.py"))]
    for path in sources:
        head = path.read_text()[:300]
        assert "Benjamin Gorman" in head and "GPL-3.0-only" in head, path


def test_al_has_a_licence_of_his_own():
    character, him = ROOT / "emanual/character", "roms/tools/eManuAL/emanual/character/"
    terms = (character / "LICENSE.txt").read_text()
    assert "LicenseRef-eManuAL-AL" in terms and "Copyright (c) 2026 Benjamin Gorman" in terms
    assert {him + name for name in ("LICENSE.txt", "al.json", "al.png", "lines.json", "logo.png")} == \
        {name for name in package.CONTENTS if name.startswith(him)}         # it always goes where he goes
    for name in ("al.json", "lines.json"):
        about = json.loads((character / name).read_text())
        assert "Benjamin Gorman" in about["copyright"] and "LicenseRef-eManuAL-AL" in about["licence"]
    notice = (ROOT / "NOTICE").read_text()
    assert "emanual/character/LICENSE.txt" in notice and "ADDITIONAL PERMISSION, under section 7" in notice
    assert "emanual/character/LICENSE.txt" in (ROOT / "README.md").read_text()


def test_the_reserved_manuals_have_a_licence_of_their_own():
    folder, rest = ROOT / "dev/manuals/reserved", [ROOT / "dev/manuals", ROOT / "emanual", ROOT / "tests"]
    if folder.exists():                                     # another project has to leave them out
        terms = (folder / "LICENSE.txt").read_text()
        assert "LicenseRef-eManuAL-Demonstration-Manuals" in terms and "Copyright (c) 2026 Benjamin Gorman" in terms
        for name in ("NOTICE", "README.md", "CONTRIBUTING.md"):
            assert "dev/manuals/reserved/LICENSE.txt" in (ROOT / name).read_text()
    stray = [path for place in rest for path in place.rglob("*") if folder not in path.parents
             and path.name.lower().startswith(("sid", "iron"))]
    assert not stray                                        # nothing of theirs belongs with the GPL's files
    assert not any(ROOT / "dev" in path.parents for path in package.CONTENTS.values())


def test_the_scripts_that_draw_al_stay_private():
    assert "private/" in (ROOT / ".gitignore").read_text().splitlines()
    assert not any("private" in path.relative_to(ROOT).parts for path in package.CONTENTS.values())
    if (ROOT / ".git").exists():
        known = subprocess.run(["git", "ls-files", "private"], cwd=ROOT, capture_output=True, text=True)
        assert known.returncode == 0 and not known.stdout


def test_launcher():
    script = ROOT / "eManuAL.sh"
    assert b"\r" not in script.read_bytes()
    assert subprocess.run(["bash", "-n", script]).returncode == 0
    addresses = set(re.findall(r"https?://[^/\s\"]+", script.read_text()))
    assert addresses == {"http://127.0.0.1:1234"}               # only ever the handheld itself


ALL = ("thumb", "image", "marquee")


@pytest.mark.parametrize("known, pictures, sent", [
    ('{"name": "eManuAL"}', ALL, ["thumbnail", "image", "marquee"]),
    ('{"image": "/chosen/by/someone"}', ALL, ["thumbnail", "marquee"]),
    ('{"thumbnail": "a", "image": "b", "marquee": "c"}', ALL, []),
    ('{"name": "eManuAL"}', ("image",), ["image"]),             # a version without AL's box art and logo
    (None, ALL, [])])                                           # no menu running
def test_the_launcher_adds_only_missing_pictures(tmp_path, known, pictures, sent):
    """Runs the real script with a pretend curl and python3 that write down what they were asked."""
    tools, bin_ = tmp_path / "a folder" / "tools", tmp_path / "bin"
    (tools / "eManuAL").mkdir(parents=True)
    (tools / "images").mkdir()
    for kind in pictures:
        (tools / f"images/eManuAL-{kind}.png").touch()
    bin_.mkdir()
    (tools / "eManuAL.sh").write_bytes((ROOT / "eManuAL.sh").read_bytes())
    reply = "exit 7" if known is None else f"printf %s '{known}'"
    commands = {
        "curl": f'[[ "$*" == *--data-binary* ]] && echo "$*" >> {tmp_path}/sent || {{ {reply}; }}',
        "md5sum": 'cat > /dev/null; echo "0123456789abcdef0123456789abcdef  -"',
        # The pictures are sent in the background, so wait for them, and then a little longer for any extra ones.
        "python3": f'for i in {{1..100}}; do [ "$(cat {tmp_path}/sent 2> /dev/null | wc -l)" -ge {len(sent)} ] && break; '
                   f'sleep 0.05; done; sleep 0.8; echo "$PWD $*" > {tmp_path}/started'}
    for name, body in commands.items():
        (bin_ / name).write_text(f"#!/bin/bash\n{body}\n")
        (bin_ / name).chmod(0o755)
    subprocess.run(["bash", tools / "eManuAL.sh"], check=True, cwd="/",
                   env={"PATH": f"{bin_}:/usr/bin:/bin"})
    assert (tmp_path / "started").read_text().endswith("tools/eManuAL -B -m emanual\n")
    asked = (tmp_path / "sent").read_text().splitlines() if (tmp_path / "sent").exists() else []
    entry = "http://127.0.0.1:1234/systems/tools/games/0123456789abcdef0123456789abcdef/media/"
    assert [line.split()[-1] for line in asked] == [entry + field for field in sent]
    names = set(re.findall(r"@(\S+)", " ".join(asked)))
    assert {f"roms/tools/{name}" for name in names} <= package.CONTENTS.keys()

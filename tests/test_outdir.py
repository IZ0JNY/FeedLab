"""Default output folder of 📦 Project outputs: installation folder, read-only fallback, saving."""
import os
import stat
import sys

import pytest

from feedlab import outdir


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    for k in ("FEEDLAB_OUTPUT", "APPIMAGE"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("FEEDLAB_HOME", str(tmp_path / "docs" / "FeedLab"))
    return tmp_path


def test_install_dir_windows_layout(monkeypatch, clean_env):
    inst = clean_env / "Programs" / "FeedLab"
    (inst / "python").mkdir(parents=True)
    (inst / "app" / "feedlab").mkdir(parents=True)
    monkeypatch.setattr(outdir, "PKG", inst / "app" / "feedlab")
    assert outdir.install_dir() == inst
    d, fb = outdir.default_dir()
    assert d == inst / "output" and not fb and d.is_dir()


def test_install_dir_appimage(monkeypatch, clean_env):
    img = clean_env / "Applications" / "FeedLab-1.1.0-x86_64.AppImage"
    img.parent.mkdir()
    img.write_bytes(b"")
    monkeypatch.setenv("APPIMAGE", str(img))
    assert outdir.install_dir() == img.parent.resolve()
    assert outdir.default_dir() == (img.parent.resolve() / "output", False)


@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="read-only folders are not enforced for root / on Windows")
def test_read_only_install_falls_back_to_documents(monkeypatch, clean_env):
    inst = clean_env / "opt" / "feedlab"
    (inst / "python").mkdir(parents=True)
    (inst / "app" / "feedlab").mkdir(parents=True)
    monkeypatch.setattr(outdir, "PKG", inst / "app" / "feedlab")
    inst.chmod(stat.S_IRUSR | stat.S_IXUSR)
    try:
        d, fb = outdir.default_dir()
    finally:
        inst.chmod(stat.S_IRWXU)
    assert fb and d == clean_env / "docs" / "FeedLab" / "output"


def test_fallback_when_probe_fails(monkeypatch, clean_env):
    inst = clean_env / "Program Files" / "FeedLab"
    monkeypatch.setattr(outdir, "install_dir", lambda: inst)
    real = outdir.writable
    monkeypatch.setattr(outdir, "writable", lambda p: False if inst in p.parents or p == inst else real(p))
    d, fb = outdir.default_dir()
    assert fb and d == clean_env / "docs" / "FeedLab" / "output"


def test_save_writes_files_in_named_subfolder(monkeypatch, tmp_path):
    monkeypatch.setenv("FEEDLAB_OUTPUT", str(tmp_path / "out"))
    d = outdir.save({"a.pdf": b"%PDF", "b.feedlab.json": '{"x": 1}'}, "FeedLab_w2imu_24.048GHz")
    assert d == tmp_path / "out" / "FeedLab_w2imu_24.048GHz"
    assert (d / "a.pdf").read_bytes() == b"%PDF" and (d / "b.feedlab.json").read_text() == '{"x": 1}'
    outdir.save({"a.pdf": b"new"}, "FeedLab_w2imu_24.048GHz")      # same name: replaced
    assert (d / "a.pdf").read_bytes() == b"new"
    assert not [p for p in d.parent.iterdir() if p.name.startswith(".feedlab_write_test")]


def test_source_checkout_uses_repo_folder(clean_env):
    if os.environ.get("APPIMAGE") or getattr(sys, "frozen", False):
        pytest.skip("not running from the sources")
    assert outdir.install_dir() == outdir.PKG.parent


def test_project_files_output_and_downloads(monkeypatch, clean_env):
    out = clean_env / "out"
    dl = clean_env / "dl"
    (out / "FeedLab_a").mkdir(parents=True)
    (dl / "sub").mkdir(parents=True)
    old = out / "FeedLab_a" / "a.feedlab.json"
    new = dl / "b.feedlab.json"
    old.write_text("{}")
    new.write_text("{}")
    (dl / "sub" / "deep.feedlab.json").write_text("{}")      # Downloads: first level only
    (out / "other.json").write_text("{}")                    # not a project file
    os.utime(old, (1_000_000, 1_000_000))
    monkeypatch.setenv("FEEDLAB_OUTPUT", str(out))
    monkeypatch.setenv("FEEDLAB_DOWNLOADS", str(dl))
    assert outdir.project_files() == [(old, out)]                    # «Open from my feeds»: output only
    assert outdir.project_files(downloads=True) == [(new, dl), (old, out)]

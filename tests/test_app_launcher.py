from pathlib import Path
import pytest
from msr_ai_keyboard.automation.app_launcher import (
    AppLaunchApproval, AppLauncherError, ApprovedAppLauncher, InstalledApp,
    discover_installed_apps, find_installed_apps,
)


def shortcut(root, name):
    path = root / (name + ".lnk")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"placeholder")
    return InstalledApp(name, str(path))


def test_discovery_only_returns_lnk_files(tmp_path):
    root = tmp_path / "Programs"
    root.mkdir()
    app = shortcut(root, "Device Manager")
    (root / "unsafe.exe").write_text("not a shortcut")
    assert discover_installed_apps([root]) == [app]


def test_discovery_ignores_symlink_escaping_start_menu(tmp_path):
    root = tmp_path / "Programs"
    root.mkdir()
    outside = tmp_path / "outside.lnk"
    outside.write_text("outside")
    try:
        (root / "Escape.lnk").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation is not permitted on this Windows runner.")
    assert discover_installed_apps([root]) == []


def test_search_is_case_insensitive_and_exact_match_first():
    apps = [InstalledApp("Device Manager Help", "x"), InstalledApp("Device Manager", "y")]
    assert [a.name for a in find_installed_apps("DEVICE MANAGER", apps)] == [
        "Device Manager", "Device Manager Help"
    ]


def test_search_rejects_empty_query():
    with pytest.raises(ValueError, match="application name"):
        find_installed_apps(" ", [])


def test_approved_launch_opens_exact_shortcut_once(tmp_path):
    root = tmp_path / "Programs"
    root.mkdir()
    app = shortcut(root, "Notepad")
    opened = []
    launcher = ApprovedAppLauncher([root], opener=opened.append)
    approval = launcher.approve(app)
    launcher.launch(approval)
    assert opened == [str(Path(app.shortcut_path).resolve())]
    with pytest.raises(AppLauncherError, match="already been used"):
        launcher.launch(approval)


def test_approval_rejects_executable_path(tmp_path):
    root = tmp_path / "Programs"
    root.mkdir()
    exe = tmp_path / "bad.exe"
    exe.write_text("no")
    launcher = ApprovedAppLauncher([root], opener=lambda _: None)
    with pytest.raises(ValueError, match=".lnk"):
        launcher.approve(InstalledApp("Bad", str(exe)))


def test_launch_revalidates_shortcut_after_approval(tmp_path):
    root = tmp_path / "Programs"
    root.mkdir()
    app = shortcut(root, "Calculator")
    launcher = ApprovedAppLauncher([root], opener=lambda _: None)
    approval = launcher.approve(app)
    Path(app.shortcut_path).unlink()
    with pytest.raises(AppLauncherError, match="no longer valid"):
        launcher.launch(approval)


def test_forged_approval_outside_start_menu_rejected(tmp_path):
    root = tmp_path / "Programs"
    root.mkdir()
    outside = tmp_path / "outside.lnk"
    outside.write_text("no")
    launcher = ApprovedAppLauncher([root], opener=lambda _: None)
    with pytest.raises(AppLauncherError, match="no longer valid"):
        launcher.launch(AppLaunchApproval("Outside", str(outside)))

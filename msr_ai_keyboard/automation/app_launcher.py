"""Safe discovery and one-use approval for Windows Start Menu applications."""
from dataclasses import dataclass
import os
from pathlib import Path
from typing import Callable, Iterable


@dataclass(frozen=True, slots=True)
class InstalledApp:
    name: str
    shortcut_path: str


@dataclass(frozen=True, slots=True)
class AppLaunchApproval:
    name: str
    shortcut_path: str


class AppLauncherError(RuntimeError):
    pass


def start_menu_roots(environ: dict[str, str] | None = None) -> tuple[Path, ...]:
    env = os.environ if environ is None else environ
    candidates = []
    for key in ("APPDATA", "PROGRAMDATA"):
        if env.get(key):
            candidates.append(Path(env[key]) / "Microsoft/Windows/Start Menu/Programs")
    return tuple(p for p in candidates if p.is_dir())


def discover_installed_apps(roots: Iterable[Path] | None = None) -> list[InstalledApp]:
    selected = tuple(start_menu_roots() if roots is None else roots)
    found: dict[str, InstalledApp] = {}
    for root in selected:
        try:
            base = root.resolve(strict=True)
            if not base.is_dir():
                continue
            for shortcut in base.rglob("*.lnk"):
                try:
                    resolved = shortcut.resolve(strict=True)
                    resolved.relative_to(base)
                    if resolved.is_file() and resolved.suffix.lower() == ".lnk":
                        name = shortcut.stem.strip()
                        if name:
                            found[str(resolved).casefold()] = InstalledApp(name, str(resolved))
                except (OSError, ValueError, RuntimeError):
                    continue
        except (OSError, RuntimeError):
            continue
    return sorted(found.values(), key=lambda a: (a.name.casefold(), a.shortcut_path.casefold()))


def find_installed_apps(query: str, apps: Iterable[InstalledApp] | None = None) -> list[InstalledApp]:
    needle = query.strip().casefold()
    if not needle:
        raise ValueError("Enter an application name to search.")
    catalog = list(discover_installed_apps() if apps is None else apps)
    matches = [app for app in catalog if needle in app.name.casefold()]
    return sorted(matches, key=lambda a: (a.name.casefold() != needle, a.name.casefold()))[:50]


class ApprovedAppLauncher:
    """Only opens a discovered .lnk under a Start Menu root; never runs commands."""
    def __init__(self, roots: Iterable[Path] | None = None,
                 opener: Callable[[str], object] | None = None) -> None:
        self._roots = tuple(start_menu_roots() if roots is None else roots)
        self._opener = opener
        self._used: set[AppLaunchApproval] = set()

    def _valid_shortcut(self, value: str) -> Path | None:
        try:
            path = Path(value).resolve(strict=True)
            if not path.is_file() or path.suffix.lower() != ".lnk":
                return None
            for root in self._roots:
                try:
                    path.relative_to(root.resolve(strict=True))
                    return path
                except (OSError, ValueError, RuntimeError):
                    pass
        except (OSError, RuntimeError):
            pass
        return None

    def approve(self, app: InstalledApp) -> AppLaunchApproval:
        if not isinstance(app, InstalledApp) or not app.name.strip():
            raise ValueError("Choose an application from the installed-app results.")
        path = self._valid_shortcut(app.shortcut_path)
        if path is None:
            raise ValueError("Only discovered Start Menu .lnk shortcuts can be approved.")
        return AppLaunchApproval(app.name, str(path))

    def launch(self, approval: AppLaunchApproval) -> None:
        if not isinstance(approval, AppLaunchApproval):
            raise AppLauncherError("A valid one-use application approval is required.")
        if approval in self._used:
            raise AppLauncherError("This application approval has already been used.")
        path = self._valid_shortcut(approval.shortcut_path)
        if path is None or not approval.name.strip():
            raise AppLauncherError("The approved Start Menu shortcut is no longer valid.")
        self._used.add(approval)
        try:
            if self._opener is not None:
                self._opener(str(path))
            elif os.name == "nt":
                os.startfile(str(path))
            else:
                raise AppLauncherError("Installed-app launching is supported only on Windows.")
        except AppLauncherError:
            raise
        except OSError as exc:
            raise AppLauncherError(f"Windows could not open {approval.name}: {exc}") from exc

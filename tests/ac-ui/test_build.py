"""The CSS build runs only the pinned tools, never leaves them in the repo, and writes stable output.

The real Tailwind CLI is not downloaded here: a stand-in executable with its
own SHA-256 in fake pins exercises the same fetch, check, stage and compile
path. CI rebuilds with the real pinned tools and fails when the committed CSS
differs (`cli.py build --check`).
"""

import hashlib
import stat
from pathlib import Path

import pytest
import uibuild
from _ac_ui import BUILD_DIR
from typer.testing import CliRunner

runner = CliRunner()
FAKE_CLI = """#!/bin/sh
# Stand-in for tailwindcss: writes a notice and the input's line count.
while [ $# -gt 0 ]; do
    case "$1" in
        --input) in="$2"; shift 2 ;;
        --output) out="$2"; shift 2 ;;
        *) shift ;;
    esac
done
{ printf '/*! fake */\\n'; grep -c . "$in"; printf '\\n\\n\\n'; } > "$out"
"""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def fake_tools(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A cache already holding a stand-in CLI and plugin files, and pins that match them."""
    cache = tmp_path / "cache"
    cache.mkdir()
    cli_bytes = FAKE_CLI.encode()
    plugin = b"export default {};\n"
    (cache / "tailwindcss-0.0.0-test-os").write_bytes(cli_bytes)
    for name in ("daisyui.mjs", "daisyui-theme.mjs"):
        (cache / name).write_bytes(plugin)
    pins = {
        "tailwind": {
            "version": "0.0.0",
            "url": "https://example.invalid/{version}/{platform}",
            "sha256": {"test-os": _digest(cli_bytes)},
        },
        "daisyui": {
            "version": "0.0.0",
            "url": "https://example.invalid/{version}/{file}",
            "sha256": {"daisyui.mjs": _digest(plugin), "daisyui-theme.mjs": _digest(plugin)},
        },
    }
    monkeypatch.setattr(uibuild, "load_pins", lambda: pins)
    return cache


class TestPins:
    def test_every_pin_is_a_sha256(self) -> None:
        pins = uibuild.load_pins()
        digests = [*pins["tailwind"]["sha256"].values(), *pins["daisyui"]["sha256"].values(), pins["axe"]["sha256"]]
        assert all(len(d) == 64 and int(d, 16) >= 0 for d in digests)

    def test_every_vendored_file_matches_its_pin(self) -> None:
        pins = uibuild.load_pins()["vendored"]
        shipped = {path.name for path in (uibuild.STATIC_DIR / "vendor").glob("*.js")}
        assert set(pins) == shipped
        assert {name: uibuild.sha256_of(uibuild.STATIC_DIR / "vendor" / name) for name in pins} == pins

    def test_the_head_loads_the_pinned_files(self) -> None:
        from ac_ui import assets  # ruff: ignore[import-outside-top-level]

        assert {Path(assets.HTMX_JS).name, Path(assets.IDIOMORPH_JS).name} == set(uibuild.load_pins()["vendored"])

    def test_ci_and_the_mac_both_have_a_pinned_cli(self) -> None:
        assert {"linux-x64", "macos-arm64"} <= set(uibuild.load_pins()["tailwind"]["sha256"])

    def test_the_tools_are_https_downloads_named_by_version(self) -> None:
        cli, plugins = uibuild.tools(uibuild.load_pins(), "linux-x64")
        assert cli.url.endswith("/v4.3.5/tailwindcss-linux-x64")
        assert cli.executable
        assert [p.name for p in plugins] == ["daisyui-theme.mjs", "daisyui.mjs"]
        assert all(t.url.startswith("https://") for t in (cli, *plugins))

    def test_axe_core_is_pinned_for_the_accessibility_check(self) -> None:
        tool = uibuild.axe_tool(uibuild.load_pins())
        assert tool.url == "https://cdn.jsdelivr.net/npm/axe-core@4.14.1/axe.min.js"
        assert len(tool.sha256) == 64

    def test_an_unpinned_platform_is_refused(self) -> None:
        with pytest.raises(uibuild.BuildError, match="no Tailwind CLI for"):
            uibuild.tools(uibuild.load_pins(), "plan9-mips")

    def test_this_machine_has_a_platform_name(self) -> None:
        assert uibuild.current_platform() in uibuild.load_pins()["tailwind"]["sha256"]


class TestFetch:
    def test_a_cached_file_with_the_pinned_digest_is_used(self, tmp_path: Path) -> None:
        (tmp_path / "tool").write_bytes(b"ok")
        path = uibuild.fetch(
            uibuild.Tool("tool", "https://example.invalid/tool", _digest(b"ok"), executable=True), tmp_path
        )
        assert path.stat().st_mode & stat.S_IXUSR

    def test_a_cached_file_with_another_digest_is_removed(self, tmp_path: Path) -> None:
        (tmp_path / "tool").write_bytes(b"altered")
        with pytest.raises(uibuild.BuildError, match="is not the pinned"):
            uibuild.fetch(uibuild.Tool("tool", "https://example.invalid/tool", _digest(b"ok")), tmp_path)
        assert not (tmp_path / "tool").exists()

    def test_a_plain_http_download_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(uibuild.BuildError, match="non-https"):
            uibuild.fetch(uibuild.Tool("tool", "http://example.invalid/tool", "0" * 64), tmp_path)

    def test_the_cache_lives_outside_the_repo(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
        assert uibuild.cache_dir() == tmp_path / "ac-ui"
        monkeypatch.delenv("XDG_CACHE_HOME")
        assert uibuild.cache_dir() == Path.home() / ".cache" / "ac-ui"


class TestStage:
    def test_relative_paths_become_absolute_and_plugins_point_at_the_copies(self, tmp_path: Path) -> None:
        plugins = {"daisyui.mjs": tmp_path / "daisyui.mjs", "daisyui-theme.mjs": tmp_path / "daisyui-theme.mjs"}
        staged = uibuild.stage(BUILD_DIR / "input.css", plugins, tmp_path).read_text(encoding="utf-8")
        assert f'@plugin "{(tmp_path / "daisyui.mjs").as_posix()}"' in staged
        assert f'@import "{(BUILD_DIR / "tokens.css").as_posix()}"' in staged
        assert '"./' not in staged
        assert '"../' not in staged
        assert '@import "tailwindcss" source(none);' in staged


class TestBuild:
    def test_it_writes_both_bundles_with_one_final_newline(self, fake_tools: Path, tmp_path: Path) -> None:
        written = uibuild.build(tmp_path / "out", cache=fake_tools, plat="test-os")
        assert sorted(p.name for p in written) == ["ac-ui-admin.css", "ac-ui.css"]
        text = (tmp_path / "out" / "ac-ui.css").read_text(encoding="utf-8")
        assert text.startswith("/*! fake */")
        assert text.endswith("\n")
        assert not text.endswith("\n\n")

    def test_no_tool_file_lands_next_to_the_sources(self, fake_tools: Path, tmp_path: Path) -> None:
        before = sorted(p.name for p in BUILD_DIR.iterdir())
        uibuild.build(tmp_path / "out", cache=fake_tools, plat="test-os")
        assert sorted(p.name for p in BUILD_DIR.iterdir()) == before

    def test_stale_names_what_differs_from_a_fresh_build(self, fake_tools: Path, tmp_path: Path) -> None:
        committed = tmp_path / "committed"
        uibuild.build(committed, cache=fake_tools, plat="test-os")
        assert uibuild.stale(committed, cache=fake_tools, plat="test-os") == []
        (committed / "ac-ui.css").write_text("edited\n", encoding="utf-8")
        assert uibuild.stale(committed, cache=fake_tools, plat="test-os") == ["ac-ui.css"]

    def test_a_failing_cli_is_reported(self, fake_tools: Path, tmp_path: Path) -> None:
        broken = b"#!/bin/sh\necho 'no such plugin' >&2\nexit 3\n"
        (fake_tools / "tailwindcss-0.0.0-test-os").write_bytes(broken)
        pins = uibuild.load_pins()
        pins["tailwind"]["sha256"]["test-os"] = _digest(broken)
        with pytest.raises(uibuild.BuildError, match="no such plugin"):
            uibuild.build(tmp_path / "out", cache=fake_tools, plat="test-os")


class TestCommand:
    def test_check_exits_7_when_the_bundle_is_stale(self, cli, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(uibuild, "stale", lambda: ["ac-ui.css"])
        result = runner.invoke(cli.app, ["build", "--check"])
        assert result.exit_code == 7
        assert "stale" in result.output

    def test_check_passes_on_a_fresh_build(self, cli, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(uibuild, "stale", list)
        result = runner.invoke(cli.app, ["build", "--check"])
        assert result.exit_code == 0
        assert "fresh build" in result.output

    def test_a_build_error_exits_8(self, cli, monkeypatch: pytest.MonkeyPatch) -> None:
        def broken() -> list[Path]:
            msg = "sha256 mismatch"
            raise uibuild.BuildError(msg)

        monkeypatch.setattr(uibuild, "build", broken)
        result = runner.invoke(cli.app, ["build"])
        assert result.exit_code == 8
        assert "sha256 mismatch" in result.output

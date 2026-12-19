#!/usr/bin/env python3
"""Build the portable .skill file, sync to agent skills, and generate AGENTS.md."""

import argparse
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "3dsmax-mcp-dev"
SKILL_SRC = SKILL_DIR / "SKILL.md"
SKILL_OUT = ROOT / "3dsmax-mcp-dev.skill"
LOCAL_AGENTS_DIR = ROOT / ".agents" / "skills" / "3dsmax-mcp-dev"
GLOBAL_SKILLS_DIR = Path.home() / ".claude" / "skills" / "3dsmax-mcp-dev"
GLOBAL_AGENTS_DIR = Path.home() / ".agents" / "skills" / "3dsmax-mcp-dev"
AGENTS_MD = ROOT / "AGENTS.md"

AGENTS_HEADER = """# 3dsmax-mcp

MCP server for AI agents to control 3ds Max. This file is auto-generated from `scripts/build_skill.py`.

## learn-from-mistakes

When you encounter a bug, unexpected behavior, or discover a MAXScript/3ds Max/MCP pitfall:
1. Fix the issue
2. Record the fix in the project handoff. Update `skills/3dsmax-mcp-dev/SKILL.md` only when the user authorizes skill maintenance; do not silently change account skills
3. One line per lesson — include the pattern or fix
4. Check for duplicates before adding

## Project Structure
- `src/server.py` — FastMCP server entry point
- `src/max_client.py` — named-pipe/native bridge client with explicit TCP fallback; verify the selected instance/transport rather than assuming port 8765
- `src/tools/` — MCP tool implementations (one file per category)
- `maxscript/mcp_server.ms` — MAXScript listener (runs inside 3ds Max)
- `maxscript/startup/mcp_autostart.ms` — auto-start loader for 3ds Max
- `native/` — C++ GUP named-pipe bridge; current handler coverage comes from the checked-out implementation

## Skills & Build
- `skills/3dsmax-mcp-dev/SKILL.md` — source of truth (grows via learn-from-mistakes)
- Before 3ds Max tool or scene work, read the [local agent guide](skills/3dsmax-mcp-dev/SKILL.md) for tool choice, scene organization, tool coverage, MAXScript pitfalls, and reference links.
- `scripts/build_skill.py` — build() packages and installs skills (separate authorization required); for rule-only updates call generate_agents_md() alone after changing AGENTS_HEADER or the authorized skill source
- `.agents/skills/` and `AGENTS.md` are gitignored — never edit them directly

## Key Patterns
- Tools registered via `@mcp.tool()` in `src/tools/*.py`
- External MCP defaults to `MCP_TOOL_PROFILE=full`, registering core and specialty modules (`data_channel`, `effects`, `floor_plan`, `railclone`, `render`, `scattering`, `state_sets`, `tyflow`, `wire_params`, `chat`); set `MCP_TOOL_PROFILE=core` to expose only common scene/object/material/inspection tools.
- Direct scene reads use `query_scene` and `get_session_context`; use repo/source inspection only for code, build, packaging, or debugging requests.
- All tools send MAXScript strings to 3ds Max via `client.send_command()`
- MAXScript results returned as JSON strings via manual concatenation
- Prefer OpenPBR for neutral PBR material creation/conversion; use PhysicalMaterial only as fallback or when explicitly requested.
- Viewport capture: `gw.getViewportDib()` → save to temp → `Read` tool to view
- Do not RENDER unless user explicitly asks — but `capture_multi_view` (quad view) is encouraged after scene changes
- Standalone chat (v0.7.0): `MCP Chat` macroscript opens a Win32 window; config in `%LOCALAPPDATA%\\3dsmax-mcp\\mcp_config.ini` `[llm]`, tool registry auto-generated from Python by `scripts/gen_tool_registry.py`, dispatches through the same `CommandDispatcher` so `safe_mode` applies. Prompt defaults stay compact, tool coverage defaults to full (`prompt_mode=compact`, `tool_profile=full`), scene is not auto-injected (`include_scene_snapshot=false`); use `tool_profile=core` only when a smaller tool list is needed.
"""


def generate_agents_md():
    """Generate the repo rules with a pointer to the checked-in skill."""
    if not SKILL_SRC.is_file():
        raise FileNotFoundError(SKILL_SRC)
    AGENTS_MD.write_text(AGENTS_HEADER, encoding="utf-8")
    print(f"  Generated {AGENTS_MD.name}")


def collect_skill_files():
    """Collect SKILL.md + all maxscript-*.md reference files."""
    files = [SKILL_SRC]
    for md in sorted(SKILL_DIR.glob("maxscript-*.md")):
        files.append(md)
    return files


def build(target="both"):
    if not SKILL_SRC.exists():
        print(f"ERROR: source not found: {SKILL_SRC}")
        raise SystemExit(1)

    skill_files = collect_skill_files()

    # 1. Build .skill ZIP archive
    with zipfile.ZipFile(SKILL_OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.mkdir("./")
        for f in skill_files:
            zf.write(f, f"./{f.name}")
    print(f"  Built {SKILL_OUT.name} ({len(skill_files)} files)")

    # 2. Select install targets
    local_dests = [
        (".agents/skills", LOCAL_AGENTS_DIR),
    ]
    global_dests = [
        ("~/.claude/skills", GLOBAL_SKILLS_DIR),
        ("~/.agents/skills", GLOBAL_AGENTS_DIR),
    ]

    if target == "local":
        dests = local_dests
    elif target == "global":
        dests = global_dests
    else:
        dests = local_dests + global_dests

    for label, dest in dests:
        # Clean stale symlinks/junctions from older installs (pre-0.5)
        if dest.is_symlink() or dest.is_junction():
            print(f"  Replacing old symlink: {dest}")
            dest.unlink()
        dest.mkdir(parents=True, exist_ok=True)
        try:
            for f in skill_files:
                shutil.copy2(f, dest / f.name)
            print(f"  Copied to {label}/")
        except PermissionError:
            print(f"  WARN: {label} locked, skipped")

    # 3. Generate AGENTS.md
    generate_agents_md()

    print("Done.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build and install 3dsmax-mcp-dev skill")
    parser.add_argument(
        "--target",
        choices=["local", "global", "both"],
        default="both",
        help="Where to install: 'local' (project only), 'global' (~/ only), 'both' (default)",
    )
    args = parser.parse_args()
    build(target=args.target)

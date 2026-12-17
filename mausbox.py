#!/usr/bin/env python3
"""MausBox — a universal box for your tools and agents.

Think of it as a software NAS: one box where you put everything you
run — AI agents, CLI tools, scripts, services — each described by a
small manifest, then list, run and manage them from one place.

Types are fully customizable: `agent`, `tool`, `service` are just
examples. Invent your own (`cat`, `pipeline`, `toy`, ...).

Zero dependencies. Python 3.9+.

Box layout (default ~/.mausbox, override with --box or $MAUSBOX_HOME):
    box.json          registry of everything in the box
    items/<name>/     optional home folder per item (cwd for its command)
"""

import argparse
import json
import os
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.1.0"


def box_home(args) -> Path:
    raw = getattr(args, "box", None) or os.environ.get("MAUSBOX_HOME") or "~/.mausbox"
    return Path(raw).expanduser()


def registry_path(home: Path) -> Path:
    return home / "box.json"


def load_registry(home: Path) -> dict:
    path = registry_path(home)
    if not path.exists():
        return {"version": 1, "items": {}}
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("items", {})
    return data


def save_registry(home: Path, data: dict) -> None:
    home.mkdir(parents=True, exist_ok=True)
    tmp = registry_path(home).with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp.replace(registry_path(home))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def cmd_init(args) -> int:
    home = box_home(args)
    existed = registry_path(home).exists()
    (home / "items").mkdir(parents=True, exist_ok=True)
    if not existed:
        save_registry(home, {"version": 1, "created_at": now_iso(), "items": {}})
    print(f"{'Box already at' if existed else 'Box created at'} {home}")
    return 0


def cmd_add(args) -> int:
    home = box_home(args)
    data = load_registry(home)
    if args.name in data["items"] and not args.force:
        print(f"error: '{args.name}' is already in the box (use --force to replace)", file=sys.stderr)
        return 1
    item_home = home / "items" / args.name
    item_home.mkdir(parents=True, exist_ok=True)
    data["items"][args.name] = {
        "type": args.type,
        "command": args.cmd,
        "description": args.desc or "",
        "cwd": args.cwd or str(item_home),
        "added_at": now_iso(),
        "runs": 0,
        "last_run_at": None,
        "last_exit_code": None,
    }
    save_registry(home, data)
    print(f"Added [{args.type}] {args.name} -> {args.cmd}")
    return 0


def cmd_list(args) -> int:
    home = box_home(args)
    items = load_registry(home)["items"]
    if args.type:
        items = {k: v for k, v in items.items() if v["type"] == args.type}
    if not items:
        print("The box is empty. Add something: mausbox add <name> --type tool --cmd \"...\"")
        return 0
    width = max(len(k) for k in items)
    for name in sorted(items):
        it = items[name]
        desc = f"  {it['description']}" if it["description"] else ""
        print(f"[{it['type']}] {name.ljust(width)}  runs={it['runs']}{desc}")
    return 0


def cmd_info(args) -> int:
    home = box_home(args)
    items = load_registry(home)["items"]
    if args.name not in items:
        print(f"error: '{args.name}' is not in the box", file=sys.stderr)
        return 1
    print(json.dumps({args.name: items[args.name]}, ensure_ascii=False, indent=2))
    return 0


def cmd_remove(args) -> int:
    home = box_home(args)
    data = load_registry(home)
    if args.name not in data["items"]:
        print(f"error: '{args.name}' is not in the box", file=sys.stderr)
        return 1
    del data["items"][args.name]
    save_registry(home, data)
    print(f"Removed {args.name} (its folder under items/ is kept)")
    return 0


def cmd_run(args) -> int:
    home = box_home(args)
    data = load_registry(home)
    if args.name not in data["items"]:
        print(f"error: '{args.name}' is not in the box", file=sys.stderr)
        return 1
    item = data["items"][args.name]
    argv = shlex.split(item["command"]) + list(args.rest)
    print(f"[{item['type']}] {args.name}: {' '.join(argv)}", file=sys.stderr)
    try:
        proc = subprocess.run(argv, cwd=item["cwd"])
        code = proc.returncode
    except FileNotFoundError:
        print(f"error: command not found: {argv[0]}", file=sys.stderr)
        code = 127
    item["runs"] += 1
    item["last_run_at"] = now_iso()
    item["last_exit_code"] = code
    save_registry(home, data)
    return code


def cmd_types(args) -> int:
    home = box_home(args)
    counts = {}
    for it in load_registry(home)["items"].values():
        counts[it["type"]] = counts.get(it["type"], 0) + 1
    if not counts:
        print("No types yet — the box is empty.")
        return 0
    for t in sorted(counts):
        print(f"{t}: {counts[t]}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mausbox", description="A universal box for your tools and agents.")
    p.add_argument("--box", help="box directory (default: $MAUSBOX_HOME or ~/.mausbox)")
    p.add_argument("--version", action="version", version=f"mausbox {VERSION}")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create the box").set_defaults(func=cmd_init)

    a = sub.add_parser("add", help="put something in the box")
    a.add_argument("name")
    a.add_argument("--type", default="tool", help="item type, any string you like (default: tool)")
    a.add_argument("--cmd", required=True, help="command to run it")
    a.add_argument("--desc", help="one-line description")
    a.add_argument("--cwd", help="working directory (default: items/<name> inside the box)")
    a.add_argument("--force", action="store_true", help="replace if the name already exists")
    a.set_defaults(func=cmd_add)

    l = sub.add_parser("list", help="see what's in the box")
    l.add_argument("--type", help="only show this type")
    l.set_defaults(func=cmd_list)

    sub.add_parser("types", help="list types in the box").set_defaults(func=cmd_types)

    i = sub.add_parser("info", help="show one item's manifest")
    i.add_argument("name")
    i.set_defaults(func=cmd_info)

    r = sub.add_parser("remove", help="take something out of the box")
    r.add_argument("name")
    r.set_defaults(func=cmd_remove)

    run = sub.add_parser("run", help="run something from the box")
    run.add_argument("name")
    run.add_argument("rest", nargs=argparse.REMAINDER, help="extra args passed to the command")
    run.set_defaults(func=cmd_run)

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

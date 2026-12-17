# MausBox 🐭📦

**A universal box for your tools and agents.**

MausBox is a software NAS: one box where you put everything you run —
AI agents, CLI tools, scripts, services — each described by a small
manifest, then list, run and manage them all from one place. Like a
tiny computer that lives in a folder.

Types are fully customizable. `agent`, `tool`, `service` are just
examples — invent your own: `cat`, `pipeline`, `toy`, anything.

Zero dependencies. Python 3.9+.

## Quick start

```bash
python3 mausbox.py init

# Put things in the box
python3 mausbox.py add codex    --type agent   --cmd "codex"            --desc "coding agent"
python3 mausbox.py add radar    --type service --cmd "docker start radar"
python3 mausbox.py add yuanyuan --type cat     --cmd "echo meow"

# See what's inside
python3 mausbox.py list
python3 mausbox.py list --type agent
python3 mausbox.py types

# Run something (extra args are passed through)
python3 mausbox.py run codex --help

# Inspect / remove
python3 mausbox.py info codex
python3 mausbox.py remove yuanyuan
```

## How it works

The box lives in `~/.mausbox` by default (override with `--box` or
`$MAUSBOX_HOME`):

```
~/.mausbox/
├── box.json          # registry: every item's manifest
└── items/
    └── <name>/       # home folder per item, used as its cwd
```

Each item records its type, command, description, working directory,
run count, last run time and last exit code — so the box remembers
what you actually use.

## Roadmap

- [ ] `mausbox export` / `import` — move your whole box to another machine
- [ ] Health checks per item (`--check` command, status in `list`)
- [ ] Background services (`run --detach`, `stop`, `logs`)
- [ ] Web dashboard — see your box in a browser
- [ ] Acceptance gate — verify an item really did its job after running

## License

MIT

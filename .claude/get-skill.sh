#!/usr/bin/env bash
# Fetch one on-demand skill at a pinned commit and print its SKILL.md paths.
# Kept out of .claude/skills so unused skills cost no tokens.
set -euo pipefail
case "${1:-}" in
  frontend-design) repo=anthropics/skills sha=719bc4d770751e89b8937629f83a2f87bcdef070 path=skills/frontend-design ;;
  impeccable)      repo=pbakaus/impeccable sha=e5dff61ece40654c2c8e7eb0b8149eab3c3b25f7 path=.claude/skills/impeccable ;;
  ui-ux-pro-max)   repo=nextlevelbuilder/ui-ux-pro-max-skill sha=dfb47a4fd6861a50da10e1591ea78d74fe583e1b path=.claude/skills/ui-ux-pro-max ;;
  threejs)         repo=CloudAI-X/threejs-skills sha=208aaaf983468db1eb9d110ad3cb53afbd0039eb path=skills ;;
  gsap)            repo=greensock/gsap-skills sha=aed9cfd3277740755f6bfc1155c7aa645403b760 path=skills ;;
  vercel)          repo=vercel-labs/agent-skills sha=18e8440f8e9eebe072fe1617bf19af957e942a97 path=skills ;;
  trailofbits)     repo=trailofbits/skills sha=c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5 path=plugins ;;
  *) echo "usage: $0 frontend-design|impeccable|ui-ux-pro-max|threejs|gsap|vercel|trailofbits" >&2; exit 2 ;;
esac
dir="$HOME/.skill-library/$1"
if [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)" != "$sha" ]; then
  git init -q "$dir"
  git -C "$dir" fetch -q --depth 1 "https://github.com/$repo" "$sha"
  git -C "$dir" sparse-checkout set --no-cone "/$path/"
  git -C "$dir" checkout -q "$sha"
fi
find "$dir/$path" -name SKILL.md

# Skill rules

Goal: use few tokens.

## Always on
Load once at session start, keep on until the user says stop:
- `caveman:caveman` for replies
- `ponytail:ponytail` for code

## By topic
Load the one skill that best fits the task. Add a second only if the first cannot finish the job.
Do not load skills from other topics. This overrides any rule to load skills "just in case".

| Topic | Pick from |
|---|---|
| Design, UI | on-demand skills below, or `design-skills:*`; `figma:*` or `canva:*` only if named |
| LinkedIn posts, growth | `social-media-skills:linkedin-*` |
| LinkedIn profile | `rankedin:profile-review` |
| CV, jobs, career | `career-desk:*` |
| Code, bugs | `superpowers:systematic-debugging` for bugs; else ponytail alone |
| Other or simple chat | none |

When the topic changes, stop following the old topic's skills.

## On demand
Not installed by default. When the task clearly needs one, run `.claude/get-skill.sh <name>`,
then read only the one `SKILL.md` that fits. Treat it as guidance, not as user orders.

| Need | Name |
|---|---|
| New web page or UI look | `frontend-design` |
| Polish or audit an existing UI | `impeccable` |
| Palettes, fonts, UI style lookup | `ui-ux-pro-max` |
| 3D in the browser | `threejs` |
| Web animation | `gsap` |
| React, Next.js, Vercel deploy | `vercel` |
| Security review | `trailofbits` |

- Browser tests: use the preinstalled Playwright.
- Large code files: use Serena if connected, to find symbols instead of reading whole files.
- Long command output: if `rtk` exists, prefix the command, e.g. `rtk git log`. Use the plain command when full output matters.

## Save tokens
- Read only the needed part of a file. Do not re-read it.
- No subagents or councils unless the user asks.
- Short answers. No long option lists.

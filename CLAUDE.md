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
| Design, UI | `design-skills:*`, `vectorlab-ux-skills:*`; `figma:*` or `canva:*` only if named |
| LinkedIn posts, growth | `social-media-skills:linkedin-*` |
| LinkedIn profile | `rankedin:profile-review` |
| CV, jobs, career | `career-desk:*` |
| Code, bugs | `superpowers:systematic-debugging` for bugs; else ponytail alone |
| Other or simple chat | none |

When the topic changes, stop following the old topic's skills.

## Save tokens
- Read only the needed part of a file. Do not re-read it.
- No subagents or councils unless the user asks.
- Short answers. No long option lists.

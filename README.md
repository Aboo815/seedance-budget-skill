# Seedance Budget Skill

[中文说明](README.zh-CN.md)

Lets Claude Code, Codex and other coding agents make Seedance videos **without overspending**. It prices every take first, stops at your limit, and tells you what each clip you kept actually cost.

One Python file, no dependencies.

> **Disclosure:** made by someone who works with [PxRouter](https://pricing.pxrouter.com/?utm_source=github&utm_medium=readme&utm_campaign=budget_skill), the paid API it calls. It was written with AI assistance.

## Is drafting at 480p really cheaper?

Not always. At `seedance-2.5-yh` prices, with four 5-second shots:

| Takes per shot | Draft at 480p, finish at 720p | Every take at 720p | Cheaper |
| --- | --- | --- | --- |
| 2 | $2.16 | $1.74 | All 720p |
| 3 | $2.80 | $2.61 | All 720p |
| 4 | $3.45 | $3.48 | Draft first |
| 5 | $4.09 | $4.35 | Draft first |

The final render is an extra generation, so drafting only pays off from the fourth take. Try your own numbers, no key needed:

```bash
python3 seedance-budget/scripts/seedance.py plan --shots 4 --takes 5 --seconds 5
```

## Install

```bash
npx skills add Aboo815/seedance-budget-skill
```

The installer asks which coding agent to use. To install by hand, copy the `seedance-budget` folder into your agent's skills folder, such as `~/.claude/skills/` or `~/.codex/skills/`.

Then [create a key](https://cn.pxrouter.com/register?utm_source=github&utm_medium=readme&utm_campaign=budget_skill) in the **Value line** group and set it in your shell:

```bash
export PXROUTER_API_KEY="your-key"
```

The minimum top-up is $3. Now ask your agent something like:

> Make four 5-second vertical product shots of a ceramic mug. Keep the total under $3 and show me the price before you start.

## What it does

- **Estimates first.** Nothing is submitted if a take passes `--max-usd` or the project passes `--budget`.
- **Never resubmits by itself.** If the connection drops, it tells you to check your usage log, because the task may already be billed.
- **Resumes.** A timed-out wait picks up the same task instead of paying for a new one.
- **Reports cost per kept clip.** Rejected takes are included, so you see the real number.
- **Protects your key.** It reads the key from the environment, never prints it, and never forwards it when a download moves to another host.

## Good to know

- Costs are estimates from [PxRouter's price table](https://pxrouter.com/en/docs/yh/), checked on 2026-12-22. Your usage log is the final word.
- The value line is a separate channel from PxRouter's official Seedance line. Test quality and speed on your own prompts before a big batch.
- **Status: 0.1.** The tests run against a mock server. It has not been through a full paid run yet, so start with one short clip and please [report problems](https://github.com/Aboo815/seedance-budget-skill/issues).

## Tests

```bash
python3 -m unittest discover -s tests
```

MIT licensed. Seedance is a ByteDance model. This project is not affiliated with ByteDance.

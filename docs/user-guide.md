# miyagi user guide

miyagi helps you practise programming katas: short, focused exercises you
repeat over weeks so a skill stays fresh. It keeps your katas, times your
practice, records how each session went and tells you what to practise next.
You write the code in your own editor and run the tests in your own shell;
miyagi never runs your work.

This guide covers what miyagi does today. For how it is built, see the
[README](../README.md) and [AGENTS.md](../AGENTS.md).

## Contents

- [Install](#install)
- [Make an instance](#make-an-instance)
- [Write a kata](#write-a-kata)
- [Practise](#practise)
- [The log](#the-log)
- [What to practise next](#what-to-practise-next)
- [The web UI](#the-web-ui)
- [Command reference](#command-reference)

## Install

You need [uv](https://docs.astral.sh/uv/). From a clone of this repository:

```bash
uv tool install .
miyagi --help
```

## Make an instance

Your katas and your practice history live in an **instance**, a folder of its
own, kept apart from the app. Make it a git repository so your katas and
history are versioned:

```bash
miyagi init my-katas
cd my-katas
git init
```

An instance holds:

```
katas/              your kata definitions, as plain files
work/               where you practise; not checked in (.gitignore)
.miyagi/miyagi.db   your practice history
```

miyagi finds the instance from `--root <folder>`, then the `MIYAGI_ROOT`
environment variable, then the nearest folder at or above the current one
that holds `.miyagi/`. Set `MIYAGI_ROOT` in your shell profile to use one
instance from anywhere.

## Write a kata

### Size

A kata is meant for one sitting of about 20 to 30 minutes: read a prompt,
write code, run the tests, move on to the next prompt. If it is bigger,
either split it into **steps**, each a sitting of that size, or keep it as one
step and stop when your timebox runs out (`park` keeps your place).

### Create it

Katas are grouped by **skillset** (a language, a library, a topic) and
addressed as `<skillset>/<kata>`:

```bash
miyagi new python/fizzbuzz --title "Fizz Buzz" --language python \
  --test-command pytest --description "Classic warm-up"
```

This makes `katas/python/fizzbuzz/` with a `kata.toml` and a first step,
`steps/01-start/PROMPT.md`. Names are lower-case kebab-case (`two-sum`,
`async-io`). The test command is what you run in the workspace to check your
work, for example `pytest` or `cargo test`.

### What a kata looks like

Everything is a plain file you can edit by hand:

```
katas/python/fizzbuzz/
  kata.toml                    id, title, description, language, test_command
  steps/
    01-parse/                  a step with a single prompt
      PROMPT.md                what to do, in Markdown
      test_parse.py            tests, and any starter files
      .reference/              your solution, kept hidden
        parse.py
    02-evaluate/               a step made of several prompts
      helpers.py               starter files for the whole step
      prompts/
        01-plain/
          PROMPT.md
          test_plain.py
          .reference/plain.py
        02-mod/
          PROMPT.md
          test_mod.py
          .reference/mod.py
```

- **A step** holds either one `PROMPT.md` with its files, or a `prompts/`
  folder of ordered prompts, never both.
- **A prompt** is a `PROMPT.md`, the tests that check it, any starter files,
  and a `.reference/` folder with a solution. Prompts in a step follow each
  other: each builds on the work you did for the ones before.
- **`.reference/`** never reaches your workspace, `show` or the web UI. You
  see it only when you ask for it with `reveal`.
- **`kata.toml`'s `id`** is how your history finds the kata. Do not change it;
  you can rename or move the kata freely.

### Manage steps

```bash
miyagi step add python/fizzbuzz evaluate        # at the end
miyagi step add python/fizzbuzz parse --at 1    # at a position
miyagi step mv python/fizzbuzz 3 1              # renumbers the others
miyagi step rm python/fizzbuzz 2                # a kata keeps at least one step
```

Prompts inside a step are folders: add, rename or reorder them by hand under
`prompts/`, keeping the `NN-<slug>` names.

### Check it

```bash
miyagi check                   # every problem in every kata, with its path
miyagi show python/fizzbuzz    # details, steps, prompts and their files
miyagi list [skillset]         # all katas with practice and schedule
```

### Move, rename or delete

```bash
miyagi mv python/fizzbuzz rust/fizzbuzz   # history follows the kata
miyagi rm rust/fizzbuzz                   # asks first; history is kept
```

## Practise

### A run, steps and attempts

Practising a kata from its first step to its last is a **run**. Each step is
done in an **attempt**: one sitting, which may be paused or parked and picked
up later. Only one attempt is active at a time.

### Start

```bash
miyagi start python/fizzbuzz --timebox 25m
```

`start` does the right thing for where you are: it continues a parked
attempt, starts the next step of a run in progress, or begins a new run. It
prints the prompt and the workspace folder, `work/python/fizzbuzz/`, where
you find `PROMPT.md`, the tests and any starter files. Open it in your editor
and run the test command there.

A new run empties the workspace first. Later steps and prompts are copied on
top of your work, replacing files of the same name and keeping the rest.

The **timebox** is a target, not a limit: the clock keeps running after it,
and `status` tells you how far over you are.

### During an attempt

```bash
miyagi status    # what is active or parked, time so far, timebox left
miyagi advance   # on to the step's next prompt; the clock keeps running
miyagi pause     # stop the clock for a break
miyagi resume
miyagi reveal    # show the current prompt's reference solution
```

`reveal` is recorded, and the log shows that the step was revealed.

### Finish a step

```bash
miyagi done normal --note "forgot the edge case"
```

Pick how it went:

| Outcome  | Meaning                         |
| -------- | ------------------------------- |
| `easy`   | done without effort             |
| `normal` | done, with some thought         |
| `hard`   | done, but it was a struggle     |
| `wrong`  | not done, or done wrong         |

You can finish a step before its last prompt; the log then shows how far you
got, for example `2/3 prompts`. When the last step is done, the run is
complete. Its outcome is its worst step, and its duration the sum of its
attempts.

### Stop for now

```bash
miyagi park                           # keep the step and prompt for another day
miyagi abandon                        # drop the active attempt
miyagi abandon python/fizzbuzz --run  # drop the whole run
```

Parked attempts are listed by `status` and `next`, and `start` picks them up
where you left off, at the same prompt.

## The log

```bash
miyagi log                               # the latest runs
miyagi log python --all                  # every run of a skillset
miyagi log python/fizzbuzz --limit 5
miyagi stats [skillset]                  # runs, outcomes and median time
```

Each run is listed with its id, and each step result as `<run>.<step>`, for
example `42.2`. Correct anything after the fact:

```bash
miyagi log add python/fizzbuzz easy --duration 25m --at 2026-12-01T18:00 \
  --note "on paper, no timer"
miyagi log edit 42.2 --outcome hard --duration 20m
miyagi log edit 42 --note "..."          # when the run has one result
miyagi log rm 42
```

Durations are written like `25m`, `1h30m` or `90s`.

## What to practise next

```bash
miyagi next [skillset] [-n 5]
```

miyagi schedules reviews with five boxes, reviewed after 1, 3, 7, 14 and 30
days. A completed run moves its kata: `wrong` back to box 1, `hard` stays,
`normal` up one box, `easy` up two. `next` lists, in order: runs in progress
(parked ones first), katas that are due, then katas never practised.

The box and due date are worked out from the log every time, so correcting
the log corrects the schedule.

## The web UI

```bash
miyagi serve [--port 7531]
```

Open the address it prints. The web UI shows the same katas, practice
controls, log and schedule as the command line, with prompts rendered. The
active attempt is shown at the top of every page, with a notice when its
timebox is spent. Anything you start in the shell you can finish in the
browser, and the other way round.

It listens on this machine only (`127.0.0.1`) and has no login.

## Command reference

`miyagi --help` lists every command; `miyagi <command> --help` shows its
options.

| Command | What it does |
| --- | --- |
| `init [path]` | make an instance |
| `new <kata>` | create a kata |
| `step add\|mv\|rm` | add, move or remove a kata's steps |
| `check` | report invalid kata definitions |
| `list [skillset]` | katas with their practice and schedule |
| `show <kata>` | a kata's details, steps and prompts |
| `mv <kata> <new>` | move or rename a kata |
| `rm <kata>` | delete a kata, keeping its history |
| `start <kata>` | start or continue a kata |
| `advance` | go on to the next prompt |
| `pause`, `resume` | stop and restart the clock |
| `park` | stop for now; continue another day |
| `done <outcome>` | finish the active step |
| `abandon [kata]` | discard the attempt, or `--run` the whole run |
| `status` | the active and parked attempts |
| `reveal` | the current prompt's reference solution |
| `log` | runs; also `log add\|edit\|rm` |
| `stats [skillset]` | practice summary |
| `next [skillset]` | what to practise next |
| `serve` | the web UI |

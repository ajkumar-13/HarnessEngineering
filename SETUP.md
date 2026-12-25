# Setting up and running the series

Every command the series needs, kept in one place for setting up a server or a fresh machine. Readers run a post's scripts from its code panel; the posts carry no commands. **For the axonn.in team:** the last section, "The website's code panel (for the axonn.in team)", lists everything the server needs for the code panel. Commands run from the series root unless a block changes directory.

## Environment

Python 3.11 or later, git, and [uv](https://docs.astral.sh/uv/). The root `pyproject.toml` and `uv.lock` pin the packages the post scripts use: `tiktoken` and `pyyaml`.

```bash
uv sync
```

`tiktoken` downloads an encoding's vocabulary file the first time it is used and caches it. A server without network access needs that cache filled once:

```bash
uv run python -c "import tiktoken; [tiktoken.get_encoding(n) for n in ('o200k_base', 'cl100k_base')]"
```

## Post scripts

Every script at the top level of a post's `snippets/` runs with no arguments, needs no key and calls no model, finishes in seconds (post 18's `ralph_driver.py` takes about twenty), writes nothing into the repository, and prints what its post quotes:

```bash
uv run python posts/NN-slug/snippets/<name>.py
```

The scripts of posts 08, 14 and 18 call `git`, so it must be on the path.

A script may import another post's companion by its path from the series root, so a runner must mount the whole `posts/` directory, not one post. The companions used across posts:

| Companion of | Also loaded by scripts in |
|---|---|
| post 03 | posts 05, 19, 21 |
| post 13 | post 14 |
| post 24 | posts 04, 20, 25 |
| post 25 | posts 15, 20 |
| post 26 | posts 10, 23 |

## The long job

Post 17's `rename_race.py` races two broken claim protocols. Its counts are a measurement of the machine and change from run to run:

```bash
uv run python posts/17-parallel-agents-shared-repo/snippets/jobs/rename_race.py
```

## Companion projects

A companion lives at `posts/NN-slug/snippets/project/<name>/`, with its own `pyproject.toml` and tests. Its tests and its demo run offline, with no key, from its own directory:

```bash
cd posts/03-the-agent-loop/snippets/project/agent-loop                        # 12 tests
uv run --no-project --with pytest python -m pytest -q -p no:cacheprovider
PYTHONPATH=src uv run --no-project python -m agent_loop                       # the demo
```

The others, with their demo module: `posts/06-tools-bash-code/snippets/project/tools-and-bash` (33 tests, `tools`; eight of them need bash, on Windows from Git for Windows, and are skipped without it), `posts/11-verification-loops/snippets/project/verification-loop` (19, `verification_loop`), `posts/13-hooks-enforcement/snippets/project/hooks` (13, `hook_system`), `posts/17-parallel-agents-shared-repo/snippets/project/parallel-agents` (34, `parallel_agents`), `posts/24-build-minimal-harness/snippets/project/minimal-harness` (10, `minimal_harness`), `posts/25-build-harness-plus/snippets/project/harness-plus` (13, `harness_plus`), and `posts/26-capstone-coding-agent/snippets/project/coding-agent` (8, `coding_agent`).

### A live model

Posts 03 and 24 ship an `AnthropicModel` adapter that no test runs against the real API. It needs `ANTHROPIC_API_KEY` in the environment and the `anthropic` extra:

```bash
cd posts/03-the-agent-loop/snippets/project/agent-loop
uv run --extra anthropic python -c "from agent_loop import run, AnthropicModel, DEFAULT_TOOLS; print(run(AnthropicModel(), DEFAULT_TOOLS, 'What is (2 + 3) * 4? Use the calculator.', max_iters=8).answer)"
```

`uv run` without `--no-project` creates a `uv.lock` and a `.venv/` in the companion's directory; do not commit them.

## Projects

**night-shift** (`projects/night-shift/`, id `hrn-p01`) is released as version 0.1.0. It has an environment of its own, with its own `uv.lock`. It needs git 2.36 or later, no key and, once installed, no network. The tests take four to five minutes, and the whole evaluation takes half an hour to an hour.

```bash
cd projects/night-shift
uv sync --frozen
uv run pytest                              # the tests
uv run python scripts/demo.py              # one short night with a worker that behaves badly
uv run python scripts/evaluate.py --quick  # a part of the evaluation; without --quick it writes docs/EVALUATION.md
python ../../../series-standard/tools/readerzip.py .   # the zip for readers, from the sources
```

### The project page (for the axonn.in team)

The website shows `index.md` with the figures in `diagrams/`, the code files that `frontmatter.yaml` lists under `code_files`, for reading only, and the zip named under `download: file`. Nothing else in the folder is shown or downloadable. The import, the links by id and the check of the zip's SHA-256 are described in Section 9 of the AI Security series' `SETUP.md`, and the same rules hold here. In the list of the series, the project stands after post 26, whose Section 11 links to it.

## Figures

Every figure is regenerated from its source script, which needs the sibling `series-standard/` repository beside this one:

```bash
uv run python posts/NN-slug/diagrams/src/<name>.py
uv run python ../series-standard/tools/figcheck.py posts/NN-slug/diagrams --series-root . --png .review/figures-postNN
```

A source asserts that the phrases and numbers it draws are still in the post, so it fails when a reworded sentence leaves the figure behind.

## Checks

The author's checks, with the sibling `series-standard/` repository beside this one:

```bash
uv run --with jsonschema python ../series-standard/tools/validate.py . --strict            # the whole series
uv run --with jsonschema python ../series-standard/tools/validate.py . --posts 01 --strict # one post
uv run --with jsonschema python tools/lint_repo.py                                         # validator plus the series checks
uv run --with jsonschema python tools/lint_repo.py --posts 01 --run --strict               # one post, with its snippets
uv run python ../series-standard/tools/publish_rules.py .                # what is published
uv run python ../series-standard/tools/build_questions_html.py .         # question review viewer into .review/
```

## The website's code panel (for the axonn.in team)

This section lists what the server needs so that the Run button works on all 99 scripts the posts show, which are the `.py` files at the top level of each `snippets/` folder. All 99 were run on 2026-12-24 on the author's Windows laptop with the locked environment, from a copy of the committed files, each from its own folder, with outgoing network connections refused and no API key set. All exited normally and printed a result. They were not run on Linux.

### Files

**The whole `posts/` folder is needed, not only the open post's `snippets/`.** Fifty scripts import or read a companion project, some of them through another script, and many of those projects belong to another post; the table under "Post scripts" above lists them. The scripts find the companions by their own position in the repository, and the companions need no installation. No script writes into the repository, so it can be mounted read-only.

### Packages and programs

Tested with Python 3.12.12. The package version is the one `uv.lock` pins.

| What | Version tested | Needed by |
|---|---|---|
| `tiktoken` | 0.14.0 | 11 scripts, listed below |
| `git`, on the path | the author's Git for Windows | post 08 `git_checkpoint.py` and `handoff.py`, post 14 `escape_attempts.py`, `gate_outcomes.py` and `left_open.py`, post 18 `cheats.py` and `ralph_driver.py` |
| the command `python`, on the path | the same interpreter | post 24 `dispatch_table.py` |

```bash
pip install tiktoken==0.14.0
```

- **Without `git`,** the seven scripts stop with a `FileNotFoundError` traceback and exit status 1. They create throwaway repositories in the temporary directory and need no git identity or configuration: they also ran with an empty one. Slim container images usually leave git out, so check for it.
- **Without a command named `python`** (a server with only `python3`), `dispatch_table.py` still exits with status 0 but prints an error from the shell in place of the output the post quotes.

### The tokeniser files

`tiktoken` downloads an encoding's vocabulary the first time a script uses it. **On a server without network access, put the file in place first.** Otherwise these eleven scripts stop with an error and exit status 1: post 06 `run_tests_schema.py`, post 07 `prefix_cache.py`, post 09 `compact.py`, `ladder.py`, `offload.py` and `transcript.py`, post 12 `three_roles.py`, post 16 `fan_out.py`, post 18 `ralph_driver.py`, and post 20 `harness_ab.py` and `two_shapes.py`.

On a machine with network access, choose a folder and fill it:

```bash
export TIKTOKEN_CACHE_DIR=/opt/tiktoken-cache
mkdir -p "$TIKTOKEN_CACHE_DIR"
python -c "import tiktoken; [tiktoken.get_encoding(n) for n in ('o200k_base', 'cl100k_base')]"
```

Set `TIKTOKEN_CACHE_DIR` to that folder whenever a script runs. Without the variable, `tiktoken` looks in a `data-gym-cache` folder inside the system's temporary directory, which is lost when each run gets a fresh `/tmp`. The Context Engineering series needs the same two files, so one folder serves both.

### How to run a script

- From the script's own folder, `posts/<post>/snippets/`: `python <file>.py`, with no arguments and no input.
- Network: none, once the tokeniser files are in place. No script calls a model or needs an API key.
- Writable space: `/tmp`. Twenty-four scripts create a temporary folder there. Post 17's `claim_race.py` creates and removes 6,400 small files in one run, which is most of its time.
- Allow child processes: the scripts above that call `git` or `python`, and also post 13 `block_vs_report.py`, post 21 `trace_context.py`, post 25 `awkward_calls.py` and post 26 `awkward_runs.py`, start other programs.
- Set `PYTHONDONTWRITEBYTECODE=1` if the checkout is read-only.

### Limits

The panel's limits of 180 seconds and 1 GB of memory are enough. No script used more than 100 MB. The slowest are:

| Script | Time |
|---|---|
| post 18, `ralph_driver.py` | 23 s |
| post 18, `cheats.py` | 14 s |
| post 17, `claim_race.py` | 12 s |
| post 14, `left_open.py`, and post 22, `ab_runner.py` and `ab_design.py` | 7 s each |
| post 09, `ladder.py`, and post 16, `fan_out.py` | 5 to 6 s each |
| all the others | under 5 s |

### Checking the installation

Run this from the series root, with `TIKTOKEN_CACHE_DIR` set. It should print nothing:

```bash
for f in posts/*/snippets/*.py; do
  out=$(cd "$(dirname "$f")" && python "$(basename "$f")" 2>&1) || echo "FAILED  $f"
  [ -n "$out" ] || echo "EMPTY   $f"
done
command -v python git > /dev/null || echo "MISSING python or git"
```

## The mystery cases (for the axonn.in team)

A mystery case is a page of its own at the end of a part, in `cases/<slug>/`, with an `index.md`, a `frontmatter.yaml` and one figure. There is one for each part, with seven to nine questions in the text. A case has no quiz and no script.

| Part | Folder | Id | Stands after |
|---|---|---|---|
| I | `cases/the-salt-in-pan-seven/` | `hrn-c01` | `hrn-005` |
| II | `cases/the-soles-for-stella/` | `hrn-c02` | `hrn-010` |
| III | `cases/the-untouched-carrot/` | `hrn-c03` | `hrn-015` |
| IV | `cases/the-onions-at-crow-hut/` | `hrn-c04` | `hrn-020` |
| V | `cases/the-owls-front-door/` | `hrn-c05` | `hrn-026` |

How to import and show a case, and how it fits into the series map, is described in Section 10 of the AI Security series' `SETUP.md`. The same rules hold here: skip a case whose `status` is `draft`, and link it by its id.

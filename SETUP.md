# Setting up and running the series

Every command the series needs, kept in one place for setting up a server or a fresh machine. Readers run a post's scripts from its code panel; the posts carry no commands. Commands run from the series root unless a block changes directory.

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
cd posts/03-the-agent-loop/snippets/project/agent-loop                        # 7 tests
uv run --no-project --with pytest python -m pytest -q -p no:cacheprovider
PYTHONPATH=src uv run --no-project python -m agent_loop                       # the demo
```

The others, with their demo module: `posts/06-tools-bash-code/snippets/project/tools-and-bash` (15 tests, `tools`), `posts/11-verification-loops/snippets/project/verification-loop` (9, `verification_loop`), `posts/13-hooks-enforcement/snippets/project/hooks` (9, `hook_system`), `posts/17-parallel-agents-shared-repo/snippets/project/parallel-agents` (9, `parallel_agents`), `posts/24-build-minimal-harness/snippets/project/minimal-harness` (10, `minimal_harness`), `posts/25-build-harness-plus/snippets/project/harness-plus` (13, `harness_plus`), and `posts/26-capstone-coding-agent/snippets/project/coding-agent` (8, `coding_agent`).

### A live model

Posts 03 and 24 ship an `AnthropicModel` adapter that no test covers. It needs `ANTHROPIC_API_KEY` in the environment and the `anthropic` extra:

```bash
cd posts/03-the-agent-loop/snippets/project/agent-loop
uv run --extra anthropic python -c "from agent_loop import run, AnthropicModel, DEFAULT_TOOLS; print(run(AnthropicModel(), DEFAULT_TOOLS, 'What is (2 + 3) * 4? Use the calculator.', max_iters=8).answer)"
```

`uv run` without `--no-project` creates a `uv.lock` and a `.venv/` in the companion's directory; do not commit them.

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
uv run python ../series-standard/tools/validate.py . --strict            # the whole series
uv run python ../series-standard/tools/validate.py . --posts 01 --strict # one post
uv run python tools/lint_repo.py                                         # validator plus the series checks
uv run python tools/lint_repo.py --posts 01 --run --strict               # one post, with its snippets
uv run python ../series-standard/tools/publish_rules.py .                # what is published
uv run python ../series-standard/tools/build_questions_html.py .         # question review viewer into .review/
```

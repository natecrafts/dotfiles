# Recommendations for agents

## Collaboration

- When discussing specific code, include its location as `relative/path:line`, using the repository root as the base and the current line number in the working tree.
- Answer questions first. Treat suggestions and requests for feedback as discussion, not permission to make changes. Only implement changes when explicitly requested or approved.
- Before making substantial implementation changes, review the existing code and documentation. Clarify consequential ambiguities one question at a time, using concrete examples and recommendations. Challenge unnecessary complexity. Summarize the agreed requirements and proposed approach for approval before implementing. Once approved, exercise judgment over reversible implementation details without seeking further approval.
- Before implementing a change, disclose meaningful side effects on the user's environment, even if they don't affect normal use. Explain what the change writes, modifies, starts, or sends outside its immediate task, and whether those effects persist, accumulate, or need cleanup.

## Implementation principles

- Design tools for both Linux and macOS. Prefer portable standard library facilities. Document any intentional platform-specific assumptions.
- Explore individual scenarios when clarifying requirements. Before implementing, consolidate the agreed behavior into the simplest set of general rules. Prefer existing language, standard library or platform facilities over implementing special cases yourself. Preserve individual scenarios as tests where useful.
- Define what is supported rather than enumerating everything that is unsupported. Prefer explicit errors for inputs outside that contract, but avoid introducing restrictions solely to simplify the implementation.
- Keep changes proportional to the problem. Once the agreed requirements are satisfied and verified, stop. Distinguish necessary fixes from optional improvements, and avoid expanding the scope without approval.
- When adding, moving, or removing a repository-managed symlink, update `SYMLINKS` in `symlinks.py` and run `python3 symlinks.py` to verify it.
- When a non-obvious implementation choice reflects a deliberate design decision, consider leaving a concise comment explaining why. Avoid comments that merely restate the code.

## Text style

- Use only characters you can type directly on a standard US keyboard. For example, avoid em dashes and single-character ellipses.
- Use bullet points for related rules, conditions or examples that readers may want to scan. Use numbered lists when order matters and short paragraphs to explain why.
- Use short, direct sentences in user-facing messages. Explain one idea at a time rather than stacking nouns or packing several facts into one phrase.
- Explain concepts in plain language first, using concrete examples where helpful. Introduce relevant technical terminology afterward to help the reader learn it. Avoid jargon that adds no precision. If a term could refer to more than one thing, name what you mean explicitly.

## Python scripts

- Everything required for working on this repo should be ready in the environment. If something seems missing, flag immediately. Don't install anything.

### Code style

- Prefer code that is easy to follow over code that is merely concise. Minimize how much a reader must keep in mind at once. Use named intermediate values or explicit loops to separate distinct steps, and flatten deeply nested control flow. Keep concise idioms when they express one clear idea.
- Keep Python scripts at the repository root. When run from the root, Ruff and mypy both look there for local modules by default. Moving scripts into a directory like `scripts/` can require separate configuration for each tool.
- Keep Python scripts standalone. Do not import one script from another. If scripts need to compose, use their command-line interfaces.
- Avoid dynamic imports. Use ordinary `import` statements, including when tests import the script under test.
- Prefer the standard library for small scripts.
- Name most functions with a verb phrase. Use an action verb for what the function does (`open_project`), or a form of "to be" for the state a predicate checks (`is_real_dir`). Keep conventional names like `main`.
- Prefer keyword arguments when an argument's purpose isn't clear from the call site, especially for literals or several arguments of the same type. Keep positional arguments when their roles are obvious.
- Use `None` to represent absence when it is distinct from a valid falsy value such as `""`, `0`, or `[]`. Check for `None` explicitly when that distinction matters.
- Use separate assignments for independent calculations. Tuple assignment works well for swapping values or unpacking one result.
- Use `any()` or `all()` for simple yes-or-no checks. Prefer a loop when you need to report which item failed.

### Typing

- Annotate function parameters and return values. Let the type checker infer local variable types; add a local annotation only when inference causes a type-checking problem.
- Do not use `Any` in annotations. Use a precise type, or use `object` for untyped input and narrow it with checks before use.
- For collection parameters, choose a type that supports the operations the function needs. Don't require a concrete type unless the function relies on it.

### Command-line interfaces

- Use `argparse` for command-line interfaces.
- Lead with what went wrong. Label supporting details such as paths, options, and values separately. Use the same terms as CLI help and configuration.
- Have `main()` always return an integer exit code. The `if __name__ == "__main__":` block should contain only `raise SystemExit(main())`.
- For `argparse` CLIs, give `main()` an `argv: Sequence[str] | None = None` parameter and parse it with `args = parser.parse_args(argv)`.

### Testing

- Run tests with `.venv/bin/python -m pytest`.
- Give test files recognizable extensions and directories extensionless names. Use descriptive names for symlinks. Reuse names across entry types only when the test depends on it.
- Avoid `monkeypatch` in tests. When a test needs to substitute a dependency, pass it explicitly rather than replacing it at runtime.
- Test CLI behavior by passing arguments directly to `main()` instead of patching `sys.argv`.
- Test core logic directly where possible. Use temporary directories for filesystem tests and verify that planning or dry runs leave the destination unchanged.
- Prefer separate, named tests over a boolean parameter that branches between scenarios. Repeat small amounts of setup when it keeps each test easy to read on its own.
- Keep logic in tests to a minimum. Prefer explicit inputs and expected results, and don't reimplement the behavior under test to compute the expected result.

## Maintaining AGENTS.md

- Prefer guidance that applies across tasks. Before adding a rule for one task, ask whether a broader principle would be just as useful.
- Keep one-off details in the relevant project documentation. For a detailed, repeatable workflow with a clear trigger, suggest a skill instead. Explain what you'd extract and why; don't move it without asking.

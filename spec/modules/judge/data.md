# judge: data

## EN-401  Judge settings and test files
Uses: D-7, EN-206

The judge reads the table `[judge]` of the file `fig.toml` at the top of the
commit it is checking:

| Setting | Default | Meaning |
|---|---|---|
| `test_dir` | `tests/spec` | directory that holds the tests written for spec items |
| `collect_cmd` | `python -m pytest --collect-only -q {files}` | proves that test files can be loaded |
| `test_cmd` | `python -m pytest -q {files}` | runs test files |
| `checks` | empty list | further commands every build must pass |
| `timeout_seconds` | 900 | longest time one command may run |
| `setup` | empty list | commands, in order, that install on a new sandbox the tools the commands above need; they run before the project's files are in it, and only when commands run in sandboxes |

A missing file or setting means the default. A file that is not valid TOML, or a
setting of the wrong type, cannot be read as settings. Commands run through the shell with
the top of the checked-out commit as the current directory. `{files}` is
replaced by the paths of the files, relative to that directory and separated by
spaces. A command that runs longer than `timeout_seconds` is stopped and counts
as failed.

The test files of an item are the files directly in `test_dir` whose name
without its extension is `test_<slug>` or starts with `test_<slug>_`, in
ascending order of path. The slug of an item is its ID in lower case with the
hyphen replaced by an underscore: `c_101` for an item `C-101`.

The fingerprint of a file at a commit is the ID git gives to the file's content
there, as printed by `git rev-parse <commit>:<path>`.

The head of a project's branch is the commit that `origin/<branch>` names, after
`git fetch --all`, where `<branch>` is the project's `branch` as
`GET /api/projects` gives it; in a repository with no remote `origin` it is the
commit the local branch `<branch>` names.

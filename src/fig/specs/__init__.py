"""Reading, checking and packaging a spec (the `specs` module).

The command line is `fig.specs.cli`. Programs use this small interface; it
works on an in-memory spec, so no disk is needed:

    from fig.specs import Spec, UnknownItem, NotBuildable, read_directory

    spec = Spec(files, limits=None)
        files   {relative path with "/": file text}, as C-201 receives it
        limits  optional {"item_words": int, "file_lines": int, "packet_words": int};
                absent settings keep their defaults (400, 300, 6000).
                Raises ValueError for a limit that is not a non-negative integer.

    spec.items       parsed items in file order; each has .id .kind .title
                     .module .file .line .meta .body .words .text .hash and
                     .to_dict() (JSON-ready, as in the packet)
    spec.findings    findings in the order of C-101; each has .code .item
                     .file .line .message and .to_dict()
    spec.ok          True when there are no findings
    spec.report()    the dict `fig spec lint --json` prints:
                     {"ok", "items": <count>, "findings": [<finding dict>]}
    spec.packet(id)  JSON-ready packet {"item", "items", "words", "hash"};
                     raises UnknownItem or NotBuildable
    spec.targets()   {"targets": [<target definition dict>], "skipped": [IDs]}

Packets and targets are meant for specs without findings (check `spec.ok`).
`read_directory(path)` returns the `files` mapping of a directory and raises
`fig.specs.source.UsageError` when the directory cannot be used.
"""

from fig.specs.source import read_directory
from fig.specs.spec import NotBuildable, Spec, UnknownItem

__all__ = ["NotBuildable", "Spec", "UnknownItem", "read_directory"]

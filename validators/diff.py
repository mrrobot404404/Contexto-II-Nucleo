from difflib import unified_diff


def diff(before: str, after: str) -> str:
    return "".join(
        unified_diff(
            before.splitlines(keepends=True),
            after.splitlines(keepends=True),
            fromfile="antes",
            tofile="después",
        )
    )

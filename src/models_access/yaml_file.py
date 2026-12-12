"""What is wrong with a YAML file of the user, without saying what it says.

A file of the user may hold a key: the layer says where the file is wrong,
and never repeats a line of it.
"""


def yaml_error(error: Exception) -> str:
    """What is wrong with a YAML file, without a line of it.

    The parser names the line that is broken, and the line may hold a key: the
    layer says where the file is wrong, and stops there.
    """
    problem = str(getattr(error, "problem", "") or "").strip()
    mark = getattr(error, "problem_mark", None) or getattr(error, "context_mark", None)
    where = f" (line {mark.line + 1}, column {mark.column + 1})" if mark is not None else ""
    return f"{problem or type(error).__name__}{where}"

def is_int(value):
    """True for real integers only (Python treats True/False as ints)."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_text(value):
    """True for a non-empty, non-whitespace string."""
    return isinstance(value, str) and bool(value.strip())

import re


def check_times(value: str) -> tuple[str, ...]:
    if not value.strip():
        return ()
    times = {s.strip() for s in value.split(",")}
    if not all(re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", t) for t in times):
        raise ValueError("Use comma-separated UTC times in HH:MM format.")
    return tuple(sorted(times))

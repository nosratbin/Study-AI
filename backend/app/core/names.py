"""Short forms of people's names. `web/src/lib/names.ts` and `mobile/src/lib/names.ts` mirror `given_name`."""

# Common Bangladeshi prefixes and titles: "Md. Karim Hasan" is called Karim, not Md.
HONORIFICS = {"md", "mohammad", "mohammed", "muhammad", "mohd", "mst", "most", "mosammat", "mosammot", "sk", "sheikh", "dr", "prof"}


def _parts(full_name: str) -> list[str]:
    parts = full_name.split()
    while len(parts) > 1 and parts[0].lower().rstrip(".") in HONORIFICS:
        parts = parts[1:]
    return parts


def given_name(full_name: str) -> str:
    return next(iter(_parts(full_name)), "")


def short_name(full_name: str) -> str:
    """Given name and last initial: enough to recognise a classmate, not a full identity."""
    parts = _parts(full_name)
    return f"{parts[0]} {parts[-1][0]}." if len(parts) > 1 else "".join(parts)

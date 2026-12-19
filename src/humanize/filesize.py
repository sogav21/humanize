"""Bits and bytes related humanization."""

from __future__ import annotations

import re
from bisect import bisect_right

__lazy_modules__ = {"humanize.i18n"}

from humanize.i18n import _gettext as _
from humanize.i18n import _gettext_noop as N_
from humanize.i18n import decimal_separator

suffixes = {
    "decimal": (
        N_("kB"),
        N_("MB"),
        N_("GB"),
        N_("TB"),
        N_("PB"),
        N_("EB"),
        N_("ZB"),
        N_("YB"),
        N_("RB"),
        N_("QB"),
    ),
    "binary": (
        N_("KiB"),
        N_("MiB"),
        N_("GiB"),
        N_("TiB"),
        N_("PiB"),
        N_("EiB"),
        N_("ZiB"),
        N_("YiB"),
        N_("RiB"),
        N_("QiB"),
    ),
    "gnu": "KMGTPEZYRQ",
}

_DECIMAL_SCALES = tuple(1000**power for power in range(1, len(suffixes["decimal"]) + 1))
_BINARY_SCALES = tuple(1024**power for power in range(1, len(suffixes["binary"]) + 1))
_INTEGER_FORMAT = re.compile(r"\s*%[-+ #0]*[0-9]*(?:\.[0-9]*)?[hlL]?[diu]\s*")


def naturalsize(
    value: float | str,
    binary: bool = False,
    gnu: bool = False,
    format: str = "%.1f",
) -> str:
    """Format a number of bytes like a human-readable filesize (e.g. 10 kB).

    By default, decimal suffixes (kB, MB) are used.
    The decimal separator follows the active humanize locale.

    Non-GNU modes are compatible with jinja2's `filesizeformat` filter.

    Examples:
        ```pycon
        >>> naturalsize(3000000)
        '3.0 MB'
        >>> naturalsize(300, False, True)
        '300B'
        >>> naturalsize(3000, False, True)
        '2.9K'
        >>> naturalsize(3000, False, True, "%.3f")
        '2.930K'
        >>> naturalsize(3000, True)
        '2.9 KiB'
        >>> naturalsize(10**28)
        '10.0 RB'
        >>> naturalsize(10**34 * 3)
        '30000.0 QB'
        >>> naturalsize(-4096, True)
        '-4.0 KiB'

        ```

    Args:
        value (int, float, str): Integer to convert.
        binary (bool): If `True`, uses binary suffixes (KiB, MiB) with base
            2<sup>10</sup> instead of 10<sup>3</sup>.
        gnu (bool): If `True`, the binary argument is ignored and GNU-style
            (`ls -sh` style) prefixes are used (K, M) with the 2**10 definition.
        format (str): Custom formatter.

    Returns:
        str: Human readable representation of a filesize.
    """
    if gnu:
        suffix = suffixes["gnu"]
    elif binary:
        suffix = suffixes["binary"]
    else:
        suffix = suffixes["decimal"]

    scales = _BINARY_SCALES if (gnu or binary) else _DECIMAL_SCALES
    base = scales[0]
    if isinstance(value, int):
        bytes_: int | float = value
    elif isinstance(value, str):
        try:
            bytes_ = int(value)
        except ValueError:
            bytes_ = float(value)
    else:
        bytes_ = float(value)
    abs_bytes = abs(bytes_)

    if abs_bytes == 1 and not gnu:
        return _("%d Byte") % int(bytes_)

    if not abs_bytes >= base:
        return f"{int(bytes_)}B" if gnu else _("%d Bytes") % int(bytes_)

    index = bisect_right(scales, abs_bytes) - 1
    scale = scales[index]
    if format != "%.1f" and _INTEGER_FORMAT.fullmatch(format):
        whole = int(abs_bytes) // scale
        rendered = format % (-whole if bytes_ < 0 else whole)
    else:
        rendered = format % (bytes_ / scale)
        # Carry any rounding up to the base into the next available suffix.
        if index + 1 < len(scales) and abs(float(rendered)) >= base:
            index += 1
            rendered = format % (bytes_ / scales[index])
        if "." in rendered:
            separator = decimal_separator()
            if separator != ".":
                # Custom formats can include text when using the largest suffix.
                try:
                    float(rendered)
                except ValueError:
                    pass
                else:
                    rendered = rendered.replace(".", separator, 1)
    space = "" if gnu else " "
    return rendered + space + _(suffix[index])

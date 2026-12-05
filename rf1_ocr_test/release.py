"""Release date of this version, shown next to the version number (0.5.56).

Set together with the version in config.yaml for every release; the test suite checks that it
matches the heading of this version in CHANGELOG.md.
"""

RELEASE_DATE = "2026-12-06"


def release_date_text(language="de"):
    """The release date as shown in the app: 29.11.2026, or 29 Nov 2026 in English."""
    year, month, day = (int(part) for part in RELEASE_DATE.split("-"))
    if language == "en":
        months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
        return f"{day} {months[month - 1]} {year}"
    return f"{day:02d}.{month:02d}.{year}"

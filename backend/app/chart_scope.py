"""Shared chart attribution for natal and divisional placement validation."""
import re
import unicodedata

CHART = re.compile(r"\bD[\s\-\u2010-\u2015]*(\d{1,3})\b", re.I)
HEADING = re.compile(r"^\s*(#{1,6})\s+(.*)$")
PLACEMENT = re.compile(
    r"\b(?:Aries|Taurus|Gemini|Cancer|Leo|Virgo|Libra|Scorpio|"
    r"Sagittarius|Capricorn|Aquarius|Pisces|house|bhava?|"
    r"nakshatra|pada|retrograde|longitude|degrees?)\b", re.I)
NATAL = re.compile(r"\b(?:natal|birth\s+chart|rashi\s+chart)\b", re.I)
TRANSIT = re.compile(r"\b(?:transit|transiting|gochar)\b", re.I)
PROTECTED = re.compile(r"\b(?:dasha|mahadasha|antardasha|pratyantardasha|transit|transiting|gochar|natal|birth chart)\b", re.I)

def clean_text(text):
    return unicodedata.normalize("NFKC", text).replace("**", "").replace("__", "").replace("`", "")

def chart_refs(text):
    refs = {int(n) for n in CHART.findall(text)}
    if NATAL.search(text):
        refs.add(1)
    return refs

def _scope(refs, inherited):
    if len(refs) > 1:
        return None, True
    if refs:
        return next(iter(refs)), False
    return inherited

_SPLIT = re.compile(
    r"(?<=[.!?;])\s+|;\s*|"
    r"\s+(?:whereas|while|but|and)\s+(?=(?:in\s+(?:the\s+)?)?(?:D[\s\-\u2010-\u2015]*\d|natal\b|birth\s+chart\b))|"
    r",\s*(?=(?:in\s+(?:the\s+)?)?(?:D[\s\-\u2010-\u2015]*\d|natal\b))",
    re.I,
)


def _split_scoped(line):
    start = 0

    for match in _SPLIT.finditer(line):
        left = line[start:match.start()]

        # Do not split chart lists such as "D10 and D9".
        if chart_refs(left) and not PLACEMENT.search(left):
            continue

        yield left
        start = match.end()

    yield line[start:]


def scoped_fragments(answer, preserve_protected=False):
    """Yield (text, division number, ambiguous flag, heading flag).
    Headings can mention a chart anywhere; deeper subheadings inherit scope.
    Inline chart labels override inherited scope.
    """
    stack = []
    loose_scope = None
    for raw in answer.splitlines():
        line = clean_text(raw).strip()
        heading = HEADING.match(line)
        if heading:
            level, title = len(heading.group(1)), heading.group(2)
            while stack and stack[-1][0] >= level:
                stack.pop()
            inherited = stack[-1][1] if stack else (None, False)
            current = _scope(chart_refs(title), inherited)
            if TRANSIT.search(title) and not CHART.search(title):
                current = (None, False)
            stack.append((level, current))
            loose_scope = None
            yield line, current[0], current[1], True
            continue

        inherited = loose_scope or (stack[-1][1] if stack else (None, False))
        # Also support standalone bold/chart labels without Markdown hashes.
        refs = chart_refs(line)
        if len(refs) == 1 and not PLACEMENT.search(line) and (
                (raw.strip().startswith("**") and raw.strip().endswith("**"))
                or line.endswith(":")
                or CHART.fullmatch(line)):
            loose_scope = _scope(refs, inherited)
            yield line, loose_scope[0], loose_scope[1], True
            continue

        if preserve_protected and (
            PROTECTED.search(line)
            or any(
                len(chart_refs(sentence)) > 1
                for sentence in re.split(
                    r"(?<=[.!?])\s+", line
                )
            )
        ):
            yield raw, None, False, False
            continue

        # Preserve ordinary unscoped natal prose and tables as-is.
        if not refs and inherited == (None, False):
            yield raw, None, False, False
            continue

        for fragment in _split_scoped(line):
            current = _scope(chart_refs(fragment), inherited)
            # Transit statements must not inherit a divisional heading.
            if TRANSIT.search(fragment) and not CHART.search(fragment):
                current = (None, False)
            yield fragment, current[0], current[1], False

def _project_natal_text(answer, preserve_protected):
    retained = []
    for fragment, scope, ambiguous, heading in scoped_fragments(answer, preserve_protected=preserve_protected):
        if scope not in (None, 1) and not ambiguous:
            if heading:
                # Keep a neutral section boundary, not a divisional title claim.
                retained.append("### Divisional chart")
            elif PLACEMENT.search(fragment):
                continue
            else:
                retained.append(fragment)
        else:
            retained.append(fragment)
    projected = "\n".join(retained)
    if answer.strip() and not projected.strip():
        return "Divisional chart statements."
    return projected


def isolate_natal_text(answer):
    return _project_natal_text(answer, True)


def project_natal_text(answer):
    return _project_natal_text(answer, False)

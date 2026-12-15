"""Print checks use tenths of a millimetre until the report boundary."""

from geometry import edges, project_box, spine_half


def clearances(frame, region, size, key):
    left, top, right, bottom = edges(project_box(frame, region))
    x, y, r, b = edges(frame.box)
    width, height = size
    trim = min(left, top, width - right, height - bottom)
    fold = max(width / 2 - right, left - width / 2) - spine_half(key, width)
    inside = min(left - x, top - y, r - right, b - bottom)
    return trim, fold, inside


def region_checks(frame, region, kind, size, key):
    trim, fold, inside = clearances(frame, region, size, key)
    margin = 150 if key == "cover" else 80 if kind == "face" else 50
    hard = 50 if kind == "subject" else 0
    if fold < hard or fold == 0:
        yield "ERROR", "crosses binding or spine safety zone"
    if trim < hard or trim == 0 or inside < hard:
        yield "ERROR", "too close to trim or adjoining frame"
    for gap, name in [(trim, "trim"), (fold, "binding"), (inside, "frame")]:
        if hard <= gap < margin and (name != "frame" or inside < min(trim, fold)):
            yield "WARN", f"{gap / 10:.1f} mm from {name}"
    if kind == "face":
        x, y, w, h = region
        if w * frame.photo["width"] * frame.crop[2] < 90:
            yield "WARN", "face under 9 mm wide, check its role"
        head = (x - 0.2 * w, y - 0.35 * h, 1.4 * w, 1.35 * h)
        if min(clearances(frame, head, size, key)) < 0:
            yield "WARN", "inspect hair and sides of head"


def photo_checks(frame, key, size):
    ppi = 254 / frame.crop[2]
    if ppi < 150:
        yield "ERROR", f"{ppi:.1f} ppi below 150"
    elif ppi < (250 if frame.faces else 200):
        yield "WARN", f"{ppi:.1f} ppi, check detail"
    for kind, regions in (
        ("face", frame.faces),
        ("keep", frame.keep),
        ("subject", frame.subjects),
    ):
        for i, region in enumerate(regions, 1):
            for level, reason in region_checks(frame, region, kind, size, key):
                yield level, f"{kind} {i}: {reason}"


def metrics(frame, sheet):
    x, y, r, b = edges(frame.box)
    w, h = sheet.size
    s = frame.crop[2]
    area = (min(r, w) - max(x, 0)) * (min(b, h) - max(y, 0))
    fraction = area / (frame.photo["width"] * frame.photo["height"] * s**2)
    sizes = ", ".join(f"{project_box(frame, face)[2] / 10:.1f}" for face in frame.faces)
    return (
        f"{254 / s:.1f} ppi, visible {fraction:.1%}, face widths (mm): {sizes or '-'}"
    )


def editorial_checks(frame, slot, pick):
    if not str(pick.get("note") or "").strip():
        yield "WARN", "record why this photo is here"
    if not slot.get("role"):
        yield "WARN", "missing editorial role"
    if slot.get("across") and (
        "subjects" not in pick or not pick.get("note", "").strip()
    ):
        yield "ERROR", "mark subjects or document an empty list for the panorama"
    n = len(frame.faces)
    if n == 0 and pick.get("eyes") != "none":
        yield "ERROR", "add undetected faces to manual_faces or review eyes"
    if type(pick.get("visible_faces")) is not int or pick.get("visible_faces") != n:
        yield "ERROR", f"confirm visible_faces ({n}) or add missing manual_faces"
    reviews = pick.get("face_reviews", [])
    if n > 1 or reviews:
        if (
            not isinstance(reviews, list)
            or len(reviews) != n
            or any(v not in ("open", "intentional", "exception") for v in reviews)
        ):
            yield "ERROR", "one decision per protected face required"
        elif pick["eyes"] != max(
            reviews, key=("open", "intentional", "exception").index
        ):
            yield "ERROR", "eyes must summarize face_reviews"
        elif any(v != "open" for v in reviews) and not pick.get("note", "").strip():
            yield "ERROR", "explain the expression in note"


def inspect_plan(plan, sheets, verbose):
    from text_audit import text_findings

    errors = []
    previous = None
    count = 0
    for key, frames in plan.items():
        sheet = sheets[key]
        pattern = sorted(f.box for f in frames)
        count = count + 1 if pattern == previous else 1
        previous = pattern
        if count == 3:
            print(f"WARN Spread {key}: third identical layout, check sequence")
        for frame, slot in zip(frames, plan.source["spreads"][key]):
            pid = slot["id"]
            label = f"Spread {key}, {pid}"
            if verbose:
                print(label, metrics(frame, sheet))
            findings = list(photo_checks(frame, key, sheet.size))
            findings.extend(editorial_checks(frame, slot, plan.source["picks"][pid]))
            for level, reason in findings:
                message = f"{level} {label}: {reason}"
                if level == "ERROR":
                    errors.append(message)
                else:
                    print(message)
        for message in text_findings(key, sheet, frames, plan.text.get(key, [])):
            if message.startswith("ERROR "):
                errors.append(message)
            else:
                print("WARN", message)
    if errors:
        raise ValueError("\n".join(errors))

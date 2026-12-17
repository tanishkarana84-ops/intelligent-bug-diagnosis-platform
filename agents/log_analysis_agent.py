
import re


def analyze_logs(logs):
    if not logs or not logs.strip():
        return {
            "exception_type": "Not Available",
            "error_message": "No logs or stack trace provided",
            "failure_point": {
                "file": None,
                "class": None,
                "method": None,
                "line": None
            },
            "code_path": [],
            "confidence": 0.0,
            "status": "No logs provided"
        }

    exception_type = None
    error_message = None
    frames = []

    # Find common exception and error types
    exception_pattern = (
        r"(?m)^([\w.$]*(?:Error|Exception))"
        r"(?::\s*(.*))?$"
    )

    exception_match = re.search(exception_pattern, logs)

    if exception_match:
        exception_type = exception_match.group(1).split(".")[-1]
        error_message = (exception_match.group(2) or "").strip()

    # Python stack trace frames
    python_pattern = (
        r'File ["\']([^"\']+)["\'],\s*line\s*(\d+)'
        r'(?:,\s*in\s*([\w<>]+))?'
    )

    for match in re.finditer(python_pattern, logs):
        frames.append({
            "file": match.group(1),
            "class": None,
            "method": match.group(3),
            "line": int(match.group(2)),
            "raw": match.group(0)
        })

    is_python = bool(frames)

    # Java stack trace frames
    if not frames:
        java_pattern = (
            r"at\s+([\w.$]+)\(([^():]+\.java):(\d+)\)"
        )

        for match in re.finditer(java_pattern, logs):
            full_method = match.group(1)
            parts = full_method.rsplit(".", 1)

            frames.append({
                "file": match.group(2),
                "class": parts[0] if len(parts) > 1 else None,
                "method": parts[-1],
                "line": int(match.group(3)),
                "raw": match.group(0)
            })

    # Node.js stack trace frames
    if not frames:
        node_pattern = (
            r"at\s+(?:(.*?)\s+\()?(.+?):(\d+):(\d+)\)?"
        )

        for match in re.finditer(node_pattern, logs):
            frames.append({
                "file": match.group(2),
                "class": None,
                "method": match.group(1) or None,
                "line": int(match.group(3)),
                "raw": match.group(0)
            })

    # Fallback: identify ordinary error messages
    if not error_message:
        for line in logs.splitlines():
            if re.search(r"\b(error|exception|failed|failure)\b",
                         line, re.IGNORECASE):
                error_message = line.strip()
                break

    if not exception_type:
        generic = re.search(
            r"\b(error|exception)\b",
            logs,
            re.IGNORECASE
        )
        exception_type = (
            generic.group(1).capitalize() if generic else "Unknown"
        )

    # Python's last traceback frame is usually the failure point.
    # Java and Node stack traces normally start at the throw point.
    if frames:
        failure = frames[-1] if is_python else frames[0]
        code_path = frames
    else:
        failure = {
            "file": None,
            "class": None,
            "method": None,
            "line": None
        }
        code_path = []

    if exception_type != "Unknown" and frames:
        confidence = 0.95
    elif exception_type != "Unknown":
        confidence = 0.75
    elif frames:
        confidence = 0.65
    else:
        confidence = 0.20

    return {
        "exception_type": exception_type,
        "error_message": error_message or "No specific error message found",
        "failure_point": {
            "file": failure["file"],
            "class": failure["class"],
            "method": failure["method"],
            "line": failure["line"]
        },
        "code_path": code_path,
        "confidence": confidence,
        "status": "Analysis completed"
    }


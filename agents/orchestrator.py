
from agents.triage_agent import classify_bug
from agents.log_analysis_agent import analyze_logs


def orchestrate_bug(title, description, logs=""):
    result = {
        "triage": None,
        "log_analysis": None,
        "status": "Completed",
        "errors": []
    }

    # Run Triage Agent
    try:
        result["triage"] = classify_bug(
            title or "",
            description or "",
            logs or ""
        )
    except Exception as error:
        result["errors"].append(
            f"Triage Agent failed: {str(error)}"
        )

    # Run Log Analysis Agent
    try:
        result["log_analysis"] = analyze_logs(logs or "")
    except Exception as error:
        result["errors"].append(
            f"Log Analysis Agent failed: {str(error)}"
        )

    if result["errors"]:
        result["status"] = "Partially Completed"

    # Common context for downstream agents
    result["bug_context"] = {
        "title": title or "",
        "description": description or "",
        "triage": result["triage"],
        "log_analysis": result["log_analysis"]
    }

    return result


if __name__ == "__main__":
    sample_logs = """
    Traceback (most recent call last):
      File "app.py", line 25, in login
        user = database.connect()
    ConnectionError: Database connection failed
    """

    output = orchestrate_bug(
        "Login failure",
        "Users cannot log in to the application.",
        sample_logs
    )

    print(output)


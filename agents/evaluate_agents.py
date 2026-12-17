
from agents.orchestrator import orchestrate_bug


# Representative test cases with expected results
triage_tests = [
    {
        "title": "Database data loss",
        "description": "Critical data loss in the database.",
        "severity": "Critical",
        "priority": "P1",
        "component": "Database"
    },
    {
        "title": "Login failure",
        "description": "Authentication failure prevents users from logging in.",
        "severity": "High",
        "priority": "P2",
        "component": "Authentication"
    },
    {
        "title": "Slow application",
        "description": "Slow performance and timeout issues.",
        "severity": "Medium",
        "priority": "P3",
        "component": "Performance"
    },
    {
        "title": "UI alignment issue",
        "description": "Minor UI alignment and font issue.",
        "severity": "Low",
        "priority": "P4",
        "component": "Frontend/UI"
    }
]

log_tests = [
    {
        "name": "Python",
        "logs": '''Traceback (most recent call last):
  File "/app/service.py", line 42, in process
    raise ValueError("Invalid input")
ValueError: Invalid input''',
        "exception": "ValueError",
        "line": "42"
    },
    {
        "name": "Java",
        "logs": '''java.lang.NullPointerException: User object is null
    at com.example.UserService.login(UserService.java:88)
    at com.example.LoginController.authenticate(LoginController.java:25)''',
        "exception": "NullPointerException",
        "line": "88"
    },
    {
        "name": "Node.js",
        "logs": '''TypeError: Cannot read properties of undefined
    at processRequest (/app/server.js:15:7)
    at handleRequest (/app/app.js:30:4)''',
        "exception": "TypeError",
        "line": "15"
    }
]


def percentage(correct, total):
    return round((correct / total) * 100, 2) if total else 0


def run_evaluation():

    severity_correct = 0
    priority_correct = 0
    component_correct = 0

    exception_correct = 0
    failure_point_correct = 0
    code_path_correct = 0

    failures = []

    print("\n========== TRIAGE AGENT EVALUATION ==========\n")

    for test in triage_tests:

        result = orchestrate_bug(
            test["title"],
            test["description"],
            ""
        )

        triage = result.get("triage") or {}

        checks = {
            "severity": triage.get("severity") == test["severity"],
            "priority": triage.get("priority") == test["priority"],
            "component": triage.get("component") == test["component"]
        }

        severity_correct += checks["severity"]
        priority_correct += checks["priority"]
        component_correct += checks["component"]

        print(f'Test: {test["title"]}')
        print("Predicted:", triage)
        print("Expected:", {
            "severity": test["severity"],
            "priority": test["priority"],
            "component": test["component"]
        })

        if not all(checks.values()):
            failures.append({
                "test": test["title"],
                "type": "Triage",
                "predicted": triage,
                "expected": test
            })

        print("-" * 45)

    print("\n========== LOG ANALYSIS EVALUATION ==========\n")

    for test in log_tests:

        result = orchestrate_bug(
            test["name"] + " error",
            "Application error during execution.",
            test["logs"]
        )

        analysis = result.get("log_analysis") or {}

        exception_ok = (
            test["exception"].lower()
            in str(analysis.get("exception_type", "")).lower()
        )

        failure_point = analysis.get("failure_point") or {}

        line_ok = (
            str(failure_point.get("line", ""))
            == test["line"]
        )

        code_path_ok = bool(analysis.get("code_path"))

        exception_correct += exception_ok
        failure_point_correct += line_ok
        code_path_correct += code_path_ok

        print("Format:", test["name"])
        print("Predicted:", analysis)
        print("Expected exception:", test["exception"])
        print("Expected failure line:", test["line"])

        if not (exception_ok and line_ok and code_path_ok):
            failures.append({
                "test": test["name"],
                "type": "Log Analysis",
                "predicted": analysis,
                "expected_exception": test["exception"],
                "expected_line": test["line"]
            })

        print("-" * 45)

    print("\n========== ACCURACY RESULTS ==========\n")

    results = {
        "Severity accuracy": percentage(severity_correct, len(triage_tests)),
        "Priority accuracy": percentage(priority_correct, len(triage_tests)),
        "Component accuracy": percentage(component_correct, len(triage_tests)),
        "Exception detection accuracy": percentage(exception_correct, len(log_tests)),
        "Failure point accuracy": percentage(failure_point_correct, len(log_tests)),
        "Code path extraction accuracy": percentage(code_path_correct, len(log_tests))
    }

    for name, score in results.items():
        print(f"{name}: {score}%")

    print("\n========== MISSING LOG TEST ==========\n")

    missing_result = orchestrate_bug(
        "Login issue",
        "User cannot login.",
        ""
    )

    print("Orchestration status:", missing_result.get("status"))
    print(
        "Log analysis:",
        missing_result.get("log_analysis")
    )

    print("\n========== FAILURE CASES ==========\n")

    if failures:
        for failure in failures:
            print(failure)
    else:
        print("No failures in the representative test set.")

    print("\nEvaluation completed.")


if __name__ == "__main__":
    run_evaluation()

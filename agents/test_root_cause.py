
from agents.root_cause_agent import analyze_root_cause

result = analyze_root_cause(
    title="Login application crash",
    description="Application crashes when users try to login.",
    triage_result={
        "severity": "High",
        "priority": "P2",
        "component": "Authentication"
    },
    log_result={
        "exception_type": "NullPointerException",
        "error_message": "User object is null",
        "failure_point": {
            "file": "UserService.java",
            "method": "login",
            "line": 88
        },
        "code_path": ["UserService.login"]
    }
)

print("\nROOT CAUSE ANALYSIS")
print(result)


def classify_bug(title, description, logs=""):
    text = f"{title} {description} {logs}".lower()

    # Severity classification
    rules = {
        "Critical": [
            "data loss", "security breach", "server down",
            "system down", "complete failure", "system unavailable",
            "production down"
        ],
        "High": [
            "login failure", "authentication failure",
            "application crash", "payment failure",
            "feature not working", "cannot access"
        ],
        "Medium": [
            "slow performance", "timeout", "memory leak",
            "incorrect result", "partial failure"
        ],
        "Low": [
            "typo", "cosmetic", "alignment issue",
            "font issue", "color issue", "minor ui"
        ]
    }

    severity = "Medium"
    severity_matches = []

    # Explicit severity keywords take precedence.
    for level in ["Critical", "High", "Medium", "Low"]:
        matches = [word for word in rules[level] if word in text]
        if matches:
            severity = level
            severity_matches = matches
            break

    # Component identification
    component_rules = {
        "Authentication": [
            "login", "logout", "password", "authentication"
        ],
        "Database": [
            "database", "sql", "query", "connection"
        ],
        "Frontend/UI": [
            "button", "page", "screen", "interface",
            "layout", "css", "font", "color"
        ],
        "API/Backend": [
            "api", "endpoint", "server", "request", "response"
        ],
        "Payment": [
            "payment", "transaction", "billing"
        ],
        "Performance": [
            "slow", "performance", "memory", "timeout"
        ]
    }

    scores = {
        component: sum(1 for word in keywords if word in text)
        for component, keywords in component_rules.items()
    }

    component = max(scores, key=scores.get)
    component_matches = [
        word for word in component_rules[component] if word in text
    ]

    if scores[component] == 0:
        component = "Unknown"
        component_matches = []

    # Priority based on severity
    priority_map = {
        "Critical": "P1",
        "High": "P2",
        "Medium": "P3",
        "Low": "P4"
    }

    priority = priority_map[severity]

    # Heuristic confidence score, not a calibrated probability
    confidence = 0.50

    if severity_matches:
        confidence += 0.20

    if component_matches:
        confidence += 0.20

    if title.strip() and description.strip():
        confidence += 0.10

    confidence = round(min(confidence, 1.0), 2)

    reasoning = (
        f"Severity: {severity}. "
        f"Matched severity indicators: {severity_matches or 'No exact match'}. "
        f"Component: {component}. "
        f"Matched component indicators: {component_matches or 'No exact match'}. "
        f"Priority {priority} was assigned using the severity mapping."
    )

    return {
        "severity": severity,
        "priority": priority,
        "component": component,
        "confidence": confidence,
        "reasoning": reasoning
    }

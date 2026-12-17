
def generate_remediation(
    title,
    description,
    triage_result,
    log_result,
    root_cause_result,
    duplicate_result
):

    try:
        recommendations = []

        exception = log_result.get("exception_type", "")
        error = log_result.get("error_message", "")
        component = triage_result.get("component", "Unknown")

        # Exception-based guidance
        if "NullPointerException" in exception:
            recommendations.append({
                "fix": "Check for null objects before accessing their properties.",
                "steps": [
                    "Inspect the reported failure point.",
                    "Validate whether the object is initialized.",
                    "Add null checks or appropriate validation.",
                    "Add tests for null and missing input cases."
                ],
                "basis": "General programming best practice",
                "confidence": 0.65
            })

        elif "ValueError" in exception:
            recommendations.append({
                "fix": "Validate input values before processing them.",
                "steps": [
                    "Inspect the invalid input at the failure point.",
                    "Check input type, range and format.",
                    "Handle invalid values with appropriate exceptions.",
                    "Add tests for invalid and boundary inputs."
                ],
                "basis": "General programming best practice",
                "confidence": 0.65
            })

        elif "TypeError" in exception:
            recommendations.append({
                "fix": "Verify variable types and handle unexpected or missing values.",
                "steps": [
                    "Inspect the variable at the reported failure point.",
                    "Check its actual runtime type.",
                    "Validate inputs before performing operations.",
                    "Add tests for unexpected data types."
                ],
                "basis": "General programming best practice",
                "confidence": 0.65
            })

        # Component-based guidance
        if component == "Database":
            recommendations.append({
                "fix": "Inspect database queries, connection handling and transaction management.",
                "steps": [
                    "Check database connectivity.",
                    "Review the failing query.",
                    "Validate transaction handling.",
                    "Test rollback and recovery behaviour."
                ],
                "basis": "General best practice",
                "confidence": 0.55
            })

        elif component == "Authentication":
            recommendations.append({
                "fix": "Review authentication validation and session handling.",
                "steps": [
                    "Inspect login validation.",
                    "Check credential and token handling.",
                    "Verify session creation and expiration.",
                    "Test valid and invalid authentication scenarios."
                ],
                "basis": "General best practice",
                "confidence": 0.55
            })

        elif component == "Frontend/UI":
            recommendations.append({
                "fix": "Inspect the affected UI component and its event handling.",
                "steps": [
                    "Reproduce the interface issue.",
                    "Inspect the relevant component and styles.",
                    "Check event handlers and input validation.",
                    "Test the corrected interface."
                ],
                "basis": "General best practice",
                "confidence": 0.55
            })

        # Recommendations based on historical matches
        historical_matches = duplicate_result.get("matches", [])

        for match in historical_matches:

            resolution = match.get("resolution", "")

            if (
                resolution
                and resolution != "No historical resolution available"
                and resolution != "No resolution recorded"
            ):
                recommendations.append({
                    "fix": f"Review the historical resolution: {resolution}",
                    "steps": [
                        "Compare the historical defect with the current bug.",
                        "Verify that the same failure mechanism exists.",
                        "Adapt the historical solution only if applicable.",
                        "Test the proposed change."
                    ],
                    "basis": (
                        "Historical resolution from "
                        + str(match.get("title", "historical bug"))
                    ),
                    "confidence": match.get("similarity_score") or 0.0
                })

        if not recommendations:
            recommendations.append({
                "fix": "Insufficient evidence for a specific technical fix.",
                "steps": [
                    "Reproduce the reported bug.",
                    "Inspect the affected component and logs.",
                    "Collect additional debugging information.",
                    "Verify the root cause before modifying code."
                ],
                "basis": "Insufficient evidence; general debugging guidance",
                "confidence": 0.0
            })

        return {
            "status": "Recommendations Generated",
            "recommendations": recommendations,
            "exception_context": exception or "Not available",
            "error_context": error or "Not available",
            "root_cause_status": root_cause_result.get(
                "status", "Not available"
            )
        }

    except Exception as e:
        return {
            "status": "Analysis Failed",
            "recommendations": [],
            "error": str(e)
        }

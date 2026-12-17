
# Milestone 2: Agent Development and Evaluation

## 1. Objective

The objective of Milestone 2 is to implement and test intelligent agents for software bug triage and log analysis, and integrate them through a multi-agent orchestration system.

## 2. Triage Agent

The Triage Agent analyzes the bug title and description and predicts:

- Severity: Critical, High, Medium or Low.
- Priority: P1, P2, P3 or P4.
- Affected software component.
- Confidence score.
- Reasoning behind the classification.

The current implementation uses keyword-based rules and a severity-to-priority mapping.

## 3. Log Analysis Agent

The Log Analysis Agent processes error logs and stack traces to identify:

- Exception or error type.
- Relevant error message.
- Failure point, including file, method and line number where available.
- Probable code path.
- Analysis confidence.

The implementation uses regular expressions to support common Python, Java and Node.js stack trace formats.

## 4. Multi-Agent Orchestration

The Orchestrator connects the Triage Agent and Log Analysis Agent.

When a new bug report is submitted:

1. The report is saved in the SQLite database.
2. The Triage Agent analyzes its title and description.
3. The Log Analysis Agent examines the available logs.
4. Both outputs are combined into a common bug context.
5. Errors and incomplete analysis are handled through exception handling.

## 5. Testing and Validation

The agents are evaluated using representative test cases.

The test set includes:

- Critical, High, Medium and Low severity bug reports.
- Python stack traces.
- Java exceptions.
- Node.js errors.
- Bug reports without uploaded logs.

The evaluation script calculates:

- Severity classification accuracy.
- Priority classification accuracy.
- Component identification accuracy.
- Exception detection accuracy.
- Failure point extraction accuracy.
- Code path extraction accuracy.

## 6. Evaluation Results

Actual results obtained after executing `python -m agents.evaluate_agents`:

| Metric | Accuracy |
|---|---|
| Severity classification | To be filled |
| Priority classification | To be filled |
| Component identification | To be filled |
| Exception detection | To be filled |
| Failure point extraction | To be filled |
| Code path extraction | To be filled |

## 7. Limitations

- Classification currently relies on predefined keyword rules.
- Confidence scores are heuristic estimates and are not calibrated probabilities.
- Log parsing supports common formats but may not handle every stack trace variation.
- Priority is mapped from severity rather than independently predicted.
- Evaluation uses a small representative test set and does not establish accuracy across the entire historical dataset.

## 8. Conclusion

Milestone 2 implements the Triage Agent, Log Analysis Agent and Multi-Agent Orchestrator. The system automatically analyzes submitted bug reports, extracts relevant diagnostic information and combines the outputs into a structured bug context for subsequent development.


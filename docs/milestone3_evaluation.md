
# Milestone 3: Root Cause Analysis, Duplicate Detection and Remediation

## 1. Objective

Milestone 3 extends the Intelligent Bug Diagnosis Platform by implementing root cause analysis, duplicate detection, remediation recommendations and structured findings display.

## 2. Root Cause Agent

The Root Cause Agent uses the existing RAG pipeline to retrieve relevant historical defects.

It considers:
- Bug description
- Severity and affected component
- Exception type and error message
- Failure point and code path
- Similar historical defect reports

It generates probable root cause hypotheses and provides supporting historical evidence.

Confidence is based on a retrieval-distance heuristic and is not a calibrated probability.

## 3. Duplicate Detection Agent

The Duplicate Detection Agent searches:
- Historical defects stored in the FAISS knowledge base.
- Previously submitted bug reports stored in SQLite.

It ranks matching reports using semantic similarity and classifies the result as:
- Potential Duplicate
- Related Issue
- New / Unmatched Issue

The similarity thresholds are configurable and require validation against labelled duplicate test cases.

## 4. Remediation Agent

The Remediation Agent combines:
- Triage Agent output
- Log Analysis Agent output
- Root Cause Agent hypotheses
- Duplicate Detection results

It generates actionable recommendations using exception patterns, affected components, historical resolutions where available and general programming best practices.

Recommendations are not treated as verified fixes.

## 5. Structured Findings Display

The Streamlit interface displays:
- Severity, priority and affected component
- Exception and failure point
- Root cause hypotheses and historical evidence
- Potential duplicate bug reports and similarity scores
- Recommended fixes and implementation steps
- A complete structured diagnosis report

## 6. Testing

Test the following scenarios:

1. Bug with a known historical match.
2. Bug with no relevant historical match.
3. Previously submitted duplicate bug.
4. Related but non-identical bug.
5. Bug without an error log.
6. Bug with an exception and stack trace.
7. Bug without a historical resolution.

Record actual results after testing. Do not claim verified accuracy without a labelled evaluation dataset.

## 7. Limitations

- Root cause hypotheses are retrieval-grounded and require developer verification.
- Similarity scores are heuristic ranking signals, not duplicate probabilities.
- Historical resolutions may be unavailable in the existing datasets.
- Remediation recommendations use predefined technical guidance and are not automatically verified code patches.
- The system requires further evaluation on manually labelled test cases.

## 8. Conclusion

Milestone 3 extends the platform into a multi-agent bug diagnosis system. It retrieves historical defects, identifies potential duplicates, generates evidence-based root cause hypotheses, recommends remediation steps and presents the findings through a structured Streamlit interface.

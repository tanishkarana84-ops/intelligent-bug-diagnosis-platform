
import pandas as pd
from pathlib import Path


def load_bug_reports(dataset_dir="datasets"):
    dataset_dir = Path(dataset_dir)
    all_bugs = []

    csv_files = [
        dataset_dir / "issues.csv",
        dataset_dir / "sample_data.csv"
    ]

    for file_path in csv_files:

        if not file_path.exists():
            print(f"File not found: {file_path}")
            continue

        print(f"Loading: {file_path.name}")

        df = pd.read_csv(file_path, low_memory=False)

        for _, row in df.iterrows():

            # Mozilla + Apache dataset
            if file_path.name == "issues.csv":
                title = row.get("summary", "")
                description = row.get("description", "")
                source = row.get("source", "Mozilla/Apache")
                product = row.get("product", "")
                component = row.get("component", "")
                severity = row.get("severity", "")
                priority = row.get("priority", "")
                status = row.get("status", "")

            # Eclipse dataset
            else:
                title = row.get("Summary", "")
                description = row.get("Description", "")
                source = "Eclipse"
                product = row.get("Product", "")
                component = row.get("Component", "")
                severity = row.get("Severity", "")
                priority = row.get("Priority", "")
                status = row.get("Status", "")

            # Convert missing values into empty strings
            fields = [title, description, product, component,
                      severity, priority, status]

            fields = [
                "" if pd.isna(value) else str(value)
                for value in fields
            ]

            title, description, product, component, severity, priority, status = fields

            if not title.strip() and not description.strip():
                continue

            all_bugs.append({
                "title": title,
                "description": description,
                "source": str(source),
                "product": product,
                "component": component,
                "severity": severity,
                "priority": priority,
                "status": status
            })

    print(f"\nTotal bug reports loaded: {len(all_bugs)}")

    return all_bugs

import json
from datetime import datetime
import random

timestamp = datetime.utcnow().isoformat() + "Z"

# Users
users = [
    {"pk": 1, "username": "jdoe", "full_name": "John Doe", "email_id": "john@example.com", "business_unit": "IT"},
    {"pk": 2, "username": "asmith", "full_name": "Alice Smith", "email_id": "alice@example.com", "business_unit": "Security"},
    {"pk": 3, "username": "mjordan", "full_name": "Michael Jordan", "email_id": "mjordan@example.com", "business_unit": "Finance"},
    {"pk": 4, "username": "tswift", "full_name": "Taylor Swift", "email_id": "tswift@example.com", "business_unit": "Operations"},
]

# Data Sources
data_sources = [
    {"pk": 1, "type": "Jira", "owner": 1},
    {"pk": 2, "type": "Confluence", "owner": 2},
    {"pk": 3, "type": "Veeam", "owner": 3},
    {"pk": 4, "type": "ServiceNow", "owner": 4},
]

frequencies = ["Daily", "Weekly", "Monthly", "Quarterly", "Semi-Annually", "Annually"]
control_names = ["Access Review", "Backup and Recovery", "Vulnerability Scan", "Incident Response", "Patch Management"]
statuses = ["Pending", "In Progress", "Completed", "Failed"]

fixture = []

# Users
for u in users:
    fixture.append({
        "model": "myapp.user",
        "pk": u["pk"],
        "fields": {
            "username": u["username"],
            "full_name": u["full_name"],
            "email_id": u["email_id"],
            "business_unit": u["business_unit"],
            "created_at": timestamp,
            "updated_at": timestamp
        }
    })

# Data Sources
for ds in data_sources:
    fixture.append({
        "model": "myapp.datasource",
        "pk": ds["pk"],
        "fields": {
            "type": ds["type"],
            "owner": ds["owner"],
            "created_at": timestamp,
            "updated_at": timestamp
        }
    })

# Controls (50 records)
for i in range(1, 51):
    fixture.append({
        "model": "myapp.control",
        "pk": i,
        "fields": {
            "control_name": f"{random.choice(control_names)} {i}",
            "data_source": random.choice(data_sources)["pk"],
            "frequency": random.choice(frequencies),
            "owner": random.choice(users)["pk"],
            "assessor": random.choice(users)["pk"],
            "created_at": timestamp,
            "updated_at": timestamp
        }
    })

# Control Assessments (1 per control)
for i in range(1, 51):
    fixture.append({
        "model": "myapp.controlassessment",
        "pk": i,
        "fields": {
            "control": i,
            "status": random.choice(statuses),
            "created_at": timestamp,
            "updated_at": timestamp
        }
    })

with open("initial_data.json", "w") as f:
    json.dump(fixture, f, indent=2)

print("✅ initial_data.json created successfully")

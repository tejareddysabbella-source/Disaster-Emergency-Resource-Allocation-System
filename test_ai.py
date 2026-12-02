from ai_matching import predict_ai_suitability


incident = {
    "incident_type": "Flood",
    "severity": "Critical",
    "people_affected": 20
}

resource = {
    "resource_type": "Rescue Boat",
    "capacity": 30
}

distance = 0.5


result = predict_ai_suitability(
    incident,
    resource,
    distance
)


print("\n========== AI TEST ==========")

print(
    "Incident:",
    incident["incident_type"]
)

print(
    "Resource:",
    resource["resource_type"]
)

print(
    "AI Prediction:",
    result["ai_prediction"]
)

print(
    "AI Confidence:",
    result["ai_confidence"],
    "%"
)

print("=============================")
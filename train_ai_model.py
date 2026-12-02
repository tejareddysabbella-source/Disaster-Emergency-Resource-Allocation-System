import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score, classification_report
import joblib

# -----------------------------------------
# 1. Load training data
# -----------------------------------------

data = pd.read_csv("ai_training_data.csv")

print("Training data loaded successfully!")
print("Number of records:", len(data))

# -----------------------------------------
# 2. Convert text columns into numbers
# -----------------------------------------

encoders = {}

text_columns = [
    "incident_type",
    "severity",
    "resource_type"
]

for column in text_columns:
    encoder = LabelEncoder()
    data[column] = encoder.fit_transform(data[column])
    encoders[column] = encoder

# -----------------------------------------
# 3. Separate input and output
# -----------------------------------------

X = data[
    [
        "incident_type",
        "severity",
        "people_affected",
        "distance_km",
        "resource_type",
        "capacity"
    ]
]

y = data["allocated"]

# -----------------------------------------
# 4. Split training and testing data
# -----------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("Training records:", len(X_train))
print("Testing records:", len(X_test))

# -----------------------------------------
# 5. Create the AI model
# -----------------------------------------

model = DecisionTreeClassifier(
    max_depth=5,
    random_state=42
)

# -----------------------------------------
# 6. Train the model
# -----------------------------------------

model.fit(X_train, y_train)

print("\nAI MODEL TRAINING COMPLETED!")

# -----------------------------------------
# 7. Test the model
# -----------------------------------------

predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)

print("\nModel Accuracy:", round(accuracy * 100, 2), "%")

print("\nClassification Report:")
print(classification_report(y_test, predictions))

# -----------------------------------------
# 8. Save the trained model
# -----------------------------------------

joblib.dump(model, "ai_model.pkl")

# Save the encoders too
joblib.dump(encoders, "encoders.pkl")

print("\nAI model saved as: ai_model.pkl")
print("Encoders saved as: encoders.pkl")

print("\n========== AI TRAINING COMPLETE ==========")
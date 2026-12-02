import math
import joblib


# ==========================================
# LOAD TRAINED AI MODEL
# ==========================================

try:
    ai_model = joblib.load("ai_model.pkl")
    encoders = joblib.load("encoders.pkl")

    AI_AVAILABLE = True

    print("AI model loaded successfully!")

except Exception as e:
    ai_model = None
    encoders = None
    AI_AVAILABLE = False

    print("AI model could not be loaded:", e)


# ==========================================
# INCIDENT → REQUIRED RESOURCE
# ==========================================

REQUIRED_RESOURCE = {
    "Flood": "Rescue Boat",
    "Fire": "Fire Engine",
    "Accident": "Ambulance"
}


# ==========================================
# SEVERITY WEIGHTS
# ==========================================

SEVERITY_SCORES = {
    "Critical": 10,
    "High": 8,
    "Medium": 5,
    "Low": 2
}


# ==========================================
# CALCULATE DISTANCE
# Haversine Formula
# ==========================================

def calculate_distance(lat1, lon1, lat2, lon2):

    lat1 = float(lat1)
    lon1 = float(lon1)

    lat2 = float(lat2)
    lon2 = float(lon2)

    # Convert degrees to radians
    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    # Difference
    dlat = lat2 - lat1
    dlon = lon2 - lon1

    # Haversine calculation
    a = (
        math.sin(dlat / 2) ** 2
        +
        math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    # Earth radius in kilometers
    earth_radius = 6371

    distance = earth_radius * c

    return distance


# ==========================================
# CALCULATE RULE-BASED MATCHING SCORE
# ==========================================

def calculate_matching_score(
    incident,
    resource,
    distance
):

    # --------------------------------------
    # RESOURCE TYPE
    # --------------------------------------

    # Type is already filtered before this
    # function is called.

    type_score = 40


    # --------------------------------------
    # CAPACITY
    # --------------------------------------

    required_capacity = int(
        incident["people_affected"]
    )

    available_capacity = int(
        resource["capacity"]
    )

    # Safety check
    if available_capacity <= 0:
        return 0

    capacity_ratio = (
        required_capacity / available_capacity
    )

    if capacity_ratio <= 0.5:

        capacity_score = 25

    elif capacity_ratio <= 0.75:

        capacity_score = 20

    elif capacity_ratio <= 1:

        capacity_score = 15

    else:

        capacity_score = 0


    # --------------------------------------
    # DISTANCE
    # --------------------------------------

    if distance <= 2:

        distance_score = 25

    elif distance <= 5:

        distance_score = 20

    elif distance <= 10:

        distance_score = 15

    elif distance <= 20:

        distance_score = 10

    else:

        distance_score = 5


    # --------------------------------------
    # SEVERITY
    # --------------------------------------

    severity_score = SEVERITY_SCORES.get(
        incident["severity"],
        0
    )


    # --------------------------------------
    # FINAL RULE-BASED SCORE
    # --------------------------------------

    total_score = (
        type_score
        + capacity_score
        + distance_score
        + severity_score
    )

    return total_score


# ==========================================
# AI PREDICTION
# ==========================================

def predict_ai_suitability(
    incident,
    resource,
    distance
):

    # --------------------------------------
    # CHECK AI AVAILABILITY
    # --------------------------------------

    if not AI_AVAILABLE:

        return {
            "ai_prediction": "Unavailable",
            "ai_confidence": 0.0
        }


    try:

        # ----------------------------------
        # ENCODE INCIDENT TYPE
        # ----------------------------------

        incident_type_encoded = encoders[
            "incident_type"
        ].transform([
            incident["incident_type"]
        ])[0]


        # ----------------------------------
        # ENCODE SEVERITY
        # ----------------------------------

        severity_encoded = encoders[
            "severity"
        ].transform([
            incident["severity"]
        ])[0]


        # ----------------------------------
        # ENCODE RESOURCE TYPE
        # ----------------------------------

        resource_type_encoded = encoders[
            "resource_type"
        ].transform([
            resource["resource_type"]
        ])[0]


        # ----------------------------------
        # CREATE MODEL INPUT
        #
        # IMPORTANT:
        # The order must match the order
        # used during model training.
        # ----------------------------------

        features = [[

            incident_type_encoded,

            severity_encoded,

            int(
                incident["people_affected"]
            ),

            float(distance),

            resource_type_encoded,

            int(
                resource["capacity"]
            )

        ]]


        # ----------------------------------
        # AI PREDICTION
        # ----------------------------------

        prediction = ai_model.predict(
            features
        )[0]


        # ----------------------------------
        # AI PROBABILITY
        # ----------------------------------

        probabilities = ai_model.predict_proba(
            features
        )[0]


        # ----------------------------------
        # FIND PROBABILITY OF CLASS 1
        # ----------------------------------

        classes = list(
            ai_model.classes_
        )

        if 1 in classes:

            class_index = classes.index(1)

            confidence = (
                probabilities[class_index]
                * 100
            )

        else:

            confidence = 0.0


        # ----------------------------------
        # CONVERT PREDICTION TO TEXT
        # ----------------------------------

        if prediction == 1:

            result = "Suitable"

        else:

            result = "Not Suitable"


        # ----------------------------------
        # RETURN AI RESULT
        # ----------------------------------

        return {

            "ai_prediction": result,

            "ai_confidence": round(
                confidence,
                2
            )

        }


    except Exception as e:

        print(
            "AI prediction error:",
            e
        )

        return {

            "ai_prediction":
                "Unavailable",

            "ai_confidence":
                0.0

        }


# ==========================================
# FIND MATCHING RESOURCES
# ==========================================

def find_matching_resources(
    incident,
    resources
):

    # --------------------------------------
    # GET INCIDENT TYPE
    # --------------------------------------

    incident_type = incident[
        "incident_type"
    ]


    # --------------------------------------
    # FIND REQUIRED RESOURCE TYPE
    # --------------------------------------

    required_type = REQUIRED_RESOURCE.get(
        incident_type
    )


    # --------------------------------------
    # INVALID INCIDENT TYPE
    # --------------------------------------

    if required_type is None:

        return []


    ranked_resources = []


    # ======================================
    # CHECK EACH RESOURCE
    # ======================================

    for resource in resources:


        # ----------------------------------
        # RESOURCE TYPE CHECK
        # ----------------------------------

        if (
            resource["resource_type"]
            != required_type
        ):

            continue


        # ----------------------------------
        # CAPACITY CHECK
        # ----------------------------------

        if int(
            resource["capacity"]
        ) < int(
            incident["people_affected"]
        ):

            continue


        # ----------------------------------
        # CALCULATE DISTANCE
        # ----------------------------------

        distance = calculate_distance(

            incident["latitude"],

            incident["longitude"],

            resource["latitude"],

            resource["longitude"]

        )


        # ----------------------------------
        # RULE-BASED MATCHING SCORE
        # ----------------------------------

        matching_score = (
            calculate_matching_score(
                incident,
                resource,
                distance
            )
        )


        # ----------------------------------
        # AI PREDICTION
        # ----------------------------------

        ai_result = predict_ai_suitability(

            incident,

            resource,

            distance

        )


        ai_prediction = (
            ai_result["ai_prediction"]
        )

        ai_confidence = (
            ai_result["ai_confidence"]
        )


        # ----------------------------------
        # FINAL COMBINED SCORE
        #
        # 60% Rule-Based Score
        # 40% AI Confidence
        # ----------------------------------

        final_score = round(

            (
                matching_score * 0.60
            )

            +

            (
                ai_confidence * 0.40
            ),

            2

        )


        # ----------------------------------
        # IMPORTANT:
        # If AI says NOT SUITABLE,
        # reduce the final score.
        #
        # This prevents a resource that
        # the model considers unsuitable
        # from becoming the recommendation.
        # ----------------------------------

        if ai_prediction == "Not Suitable":

            final_score = 0.0


        # ----------------------------------
        # STORE RESOURCE RESULT
        # ----------------------------------

        ranked_resources.append({

            "resource_id":
                resource["resource_id"],

            "resource_name":
                resource["resource_name"],

            "resource_type":
                resource["resource_type"],

            "location":
                resource["location"],

            "capacity":
                resource["capacity"],

            "distance_km":
                round(
                    distance,
                    2
                ),

            "matching_score":
                matching_score,

            "ai_prediction":
                ai_prediction,

            "ai_confidence":
                ai_confidence,

            "final_score":
                final_score

        })


    # ======================================
    # SORT RESOURCES
    # ======================================

    ranked_resources.sort(

        key=lambda x:
            x["final_score"],

        reverse=True

    )


    # ======================================
    # RETURN RANKED RESOURCES
    # ======================================

    return ranked_resources
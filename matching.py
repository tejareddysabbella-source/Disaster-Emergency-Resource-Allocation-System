import mysql.connector
import math


# ==========================================
# 1. CONNECT TO MYSQL
# ==========================================

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root123",
    database="disaster_management"
)

cursor = connection.cursor(dictionary=True)


# ==========================================
# 2. GET PENDING INCIDENTS
# ==========================================

cursor.execute("""
    SELECT
        incident_id,
        incident_type,
        location,
        latitude,
        longitude,
        people_affected,
        severity
    FROM incidents
    WHERE status = 'Pending'
    ORDER BY
        CASE severity
            WHEN 'Critical' THEN 1
            WHEN 'High' THEN 2
            WHEN 'Medium' THEN 3
            WHEN 'Low' THEN 4
        END
""")

incidents = cursor.fetchall()


# ==========================================
# 3. GET AVAILABLE RESOURCES
# ==========================================

cursor.execute("""
    SELECT
        resource_id,
        resource_name,
        resource_type,
        location,
        latitude,
        longitude,
        capacity
    FROM resources
    WHERE status = 'Available'
""")

resources = cursor.fetchall()
# Finish the read-only transaction
connection.commit()


# ==========================================
# 4. INCIDENT → RESOURCE MAPPING
# ==========================================

required_resource = {
    "Flood": "Rescue Boat",
    "Fire": "Fire Engine",
    "Accident": "Ambulance"
}


# ==========================================
# 5. HAVERSINE DISTANCE
# ==========================================

def calculate_distance(lat1, lon1, lat2, lon2):

    lat1 = float(lat1)
    lon1 = float(lon1)
    lat2 = float(lat2)
    lon2 = float(lon2)

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    earth_radius = 6371

    return earth_radius * c


# ==========================================
# 6. MATCHING SCORE
# ==========================================

def calculate_matching_score(incident, resource, distance):

    type_score = 40

    required_capacity = incident["people_affected"]
    available_capacity = resource["capacity"]

    capacity_ratio = required_capacity / available_capacity

    if capacity_ratio <= 0.5:
        capacity_score = 25
    elif capacity_ratio <= 0.75:
        capacity_score = 20
    else:
        capacity_score = 15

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

    severity_scores = {
        "Critical": 10,
        "High": 8,
        "Medium": 5,
        "Low": 2
    }

    severity_score = severity_scores.get(
        incident["severity"],
        0
    )

    return (
        type_score
        + capacity_score
        + distance_score
        + severity_score
    )


# ==========================================
# 7. CREATE ALLOCATION
# ==========================================

def allocate_resource(incident_id, resource_id, officer_id):

    try:

        # Start database transaction
        connection.start_transaction()

        # --------------------------------------
        # Insert allocation
        # --------------------------------------

        cursor.execute("""
            INSERT INTO allocations
            (
                incident_id,
                resource_id,
                assigned_by,
                status
            )
            VALUES (%s, %s, %s, 'Assigned')
        """, (
            incident_id,
            resource_id,
            officer_id
        ))


        # --------------------------------------
        # Update incident
        # --------------------------------------

        cursor.execute("""
            UPDATE incidents
            SET status = 'Assigned'
            WHERE incident_id = %s
            AND status = 'Pending'
        """, (incident_id,))


        if cursor.rowcount != 1:
            raise Exception(
                "Incident could not be updated."
            )


        # --------------------------------------
        # Update resource
        # --------------------------------------

        cursor.execute("""
            UPDATE resources
            SET status = 'Assigned'
            WHERE resource_id = %s
            AND status = 'Available'
        """, (resource_id,))


        if cursor.rowcount != 1:
            raise Exception(
                "Resource is no longer available."
            )


        # --------------------------------------
        # Commit
        # --------------------------------------

        connection.commit()

        return True


    except Exception as error:

        connection.rollback()

        print("\nAllocation failed:")
        print(error)

        return False


# ==========================================
# 8. RESOURCE MATCHING
# ==========================================

print("\n========== RESOURCE MATCHING ==========\n")


for incident in incidents:

    incident_type = incident["incident_type"]

    required_type = required_resource.get(
        incident_type
    )

    print("--------------------------------------")

    print(
        "Incident ID:",
        incident["incident_id"]
    )

    print(
        "Type:",
        incident_type
    )

    print(
        "Location:",
        incident["location"]
    )

    print(
        "People affected:",
        incident["people_affected"]
    )

    print(
        "Severity:",
        incident["severity"]
    )

    print(
        "Required resource:",
        required_type
    )


    candidates = []


    # ======================================
    # FIND SUITABLE RESOURCES
    # ======================================

    for resource in resources:

        if resource["resource_type"] != required_type:
            continue

        if resource["capacity"] < incident["people_affected"]:
            continue

        distance = calculate_distance(
            incident["latitude"],
            incident["longitude"],
            resource["latitude"],
            resource["longitude"]
        )

        score = calculate_matching_score(
            incident,
            resource,
            distance
        )

        candidates.append({
            "resource": resource,
            "distance": distance,
            "score": score
        })


    # ======================================
    # SORT RESOURCES
    # ======================================

    candidates.sort(
        key=lambda x: x["score"],
        reverse=True
    )


    # ======================================
    # SHOW RECOMMENDATION
    # ======================================

    if candidates:

        print("\nRESOURCE RANKING:")

        for rank, candidate in enumerate(
            candidates,
            start=1
        ):

            resource = candidate["resource"]

            print(
                f"{rank}. "
                f"{resource['resource_name']} "
                f"| Score: {candidate['score']}/100 "
                f"| Distance: "
                f"{candidate['distance']:.2f} km "
                f"| Capacity: "
                f"{resource['capacity']}"
            )


        best = candidates[0]

        print("\n⭐ RECOMMENDED RESOURCE:")

        print(
            "Resource:",
            best["resource"]["resource_name"]
        )

        print(
            "Type:",
            best["resource"]["resource_type"]
        )

        print(
            "Capacity:",
            best["resource"]["capacity"]
        )

        print(
            "Distance:",
            round(best["distance"], 2),
            "km"
        )

        print(
            "Matching Score:",
            best["score"],
            "/ 100"
        )


        # ==================================
        # OFFICER APPROVAL
        # ==================================

        print("\n--------------------------------------")

        approval = input(
            "Accept this allocation? (Y/N): "
        )


        if approval.strip().upper() == "Y":

            # For now we use Officer ID 2
            officer_id = 2

            success = allocate_resource(
                incident["incident_id"],
                best["resource"]["resource_id"],
                officer_id
            )


            if success:

                print("\n✅ ALLOCATION SUCCESSFUL")

                print(
                    "Incident:",
                    incident["incident_id"]
                )

                print(
                    "Resource:",
                    best["resource"]["resource_name"]
                )

                print(
                    "Assigned by Officer ID:",
                    officer_id
                )

            else:

                print(
                    "\n❌ ALLOCATION FAILED"
                )

        else:

            print(
                "\nAllocation rejected by officer."
            )


    else:

        print(
            "\nNO SUITABLE RESOURCE AVAILABLE"
        )


# ==========================================
# 9. CLOSE DATABASE
# ==========================================

cursor.close()
connection.close()
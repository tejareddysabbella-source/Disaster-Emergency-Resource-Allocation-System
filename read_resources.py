import mysql.connector

# Connect to MySQL
connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root123",
    database="disaster_management"
)

# Create cursor
cursor = connection.cursor()

# Get available resources
cursor.execute("""
    SELECT
        resource_id,
        resource_name,
        resource_type,
        location,
        latitude,
        longitude,
        capacity,
        status
    FROM resources
    WHERE status = 'Available'
""")

resources = cursor.fetchall()

print("----- AVAILABLE RESOURCES -----")

for resource in resources:
    print(resource)

# Close connection
cursor.close()
connection.close()
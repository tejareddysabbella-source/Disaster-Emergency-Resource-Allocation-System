import mysql.connector

# Connect to MySQL
connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root123",
    database="disaster_management"
)

# Create a cursor
cursor = connection.cursor()

# Execute SQL query
cursor.execute("SELECT * FROM incidents")

# Get all results
incidents = cursor.fetchall()

# Display the incidents
print("----- INCIDENTS -----")

for incident in incidents:
    print(incident)

# Close cursor and connection
cursor.close()
connection.close()
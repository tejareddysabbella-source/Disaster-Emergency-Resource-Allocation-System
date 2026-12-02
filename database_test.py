import mysql.connector

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root123",
    database="disaster_management"
)

if connection.is_connected():
    print("Successfully connected to MySQL!")
    print("Database:", connection.database)

connection.close()

print("Connection closed.")
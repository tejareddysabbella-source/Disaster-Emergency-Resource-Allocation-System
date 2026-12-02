import mysql.connector
import os
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from getpass import getpass

load_dotenv()

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )


email = input("Enter user email: ").strip()
password = getpass("Enter current password: ")

password_hash = generate_password_hash(password)

connection = None
cursor = None

try:
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE users
        SET password_hash = %s
        WHERE email = %s
    """, (password_hash, email))

    if cursor.rowcount == 0:
        print("❌ User not found.")
    else:
        connection.commit()
        print("✅ Password hash stored successfully.")

except Exception as error:
    if connection:
        connection.rollback()

    print("❌ Error:", error)

finally:
    if cursor:
        cursor.close()

    if connection:
        connection.close()
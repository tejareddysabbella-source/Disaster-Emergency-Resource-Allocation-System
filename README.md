
# Disaster & Emergency Resource Allocation System
### AI-Powered Incident Matching

## 1. Project Overview
The Disaster & Emergency Resource Allocation System is a
web-based application designed to support emergency
response operations by managing incidents, identifying
suitable resources and coordinating shelter assignments.

The system integrates Machine Learning with web
technologies to assist administrators in making
resource allocation decisions.

## 2. Problem Statement
During disasters such as floods, fires and accidents,
manual management of incidents, emergency resources
and shelters can cause delays and inefficient resource
utilisation.

This project provides a centralised platform for
incident reporting, AI-based resource matching,
resource allocation and shelter management.

## 3. Technologies Used
- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- Database: MySQL
- Machine Learning: Decision Tree Classifier

## 4. Key Features
- Citizen, Officer and Administrator roles
- User registration and authentication
- Incident reporting and management
- Emergency resource management
- AI-powered resource suitability prediction
- Resource allocation
- Shelter management
- Shelter capacity validation

## 5. Project Modules
1. User Authentication Module
2. Incident Management Module
3. Resource Management Module
4. AI-Based Matching Module
5. Resource Allocation Module
6. Shelter Management Module

## 6. AI-Based Resource Matching
The system uses a Decision Tree classification model
to predict resource suitability based on incident and
resource details.

Factors considered include:
- Resource type
- Resource capacity
- Distance
- Incident severity

The matching results help administrators identify
suitable resources for emergency incidents.

## 7. Database Design
The application uses MySQL to maintain structured
records for:
- USERS
- INCIDENTS
- RESOURCES
- ALLOCATIONS
- SHELTERS
- INCIDENT_SHELTERS

## 8. Installation and Execution

### Clone the Repository
git clone https://github.com/tejareddysabbella-source/Disaster-Emergency-Resource-Allocation-System.git

### Open the Project Folder
cd Disaster-Emergency-Resource-Allocation-System

### Create a Virtual Environment
python -m venv venv

### Activate the Environment (Windows)
venv\Scripts\activate

### Install Dependencies
pip install -r requirements.txt

### Configure the Database
Create the MySQL database and configure the
required environment variables in a local .env file.

### Run the Application
python app.py

Open in your browser:
http://127.0.0.1:5000

## 9. Project Structure
- app.py - Main Flask application
- ai_matching.py - AI resource matching
- train_ai_model.py - Model training
- matching.py - Matching functionality
- templates/ - HTML pages
- static/ - CSS and JavaScript
- tests/ - Testing files
- requirements.txt - Python dependencies

## 10. Team Members
- S Sri Tejaswi Reddy
- N Likhith
- R Kodanda Sai


## 11. Future Enhancements
- Real-time GPS tracking
- Offline incident reporting
- Mobile application
- Live disaster alerts
- Advanced AI-based resource prediction

## GitHub Repository
https://github.com/tejareddysabbella-source/Disaster-Emergency-Resource-Allocation-System

TaskFlow – Project Management System

Project Overview

TaskFlow is a web-based project management application developed using Python and Django. It helps users manage projects, collaborate with team members, assign tasks, track progress, and communicate through comments.

Technologies Used

Python
Django
HTML
CSS
JavaScript
SQLite
Visual Studio Code
Features

User Registration and Login
Project Creation and Management
Team Member Management
Task Creation and Assignment
Task Editing and Deletion
Task Status Tracking
Priority Management
Due Date Management
Search and Filtering
Task Sorting
Comments
Task Activity History
Recent Activity Dashboard
Project Progress Tracking
Overdue and Upcoming Deadline Tracking
Role-Based Permissions
Installation and Setup

Clone or download the project.

Open the project folder in VS Code.

Create a virtual environment:

"python -m venv venv"

Activate the environment:

"venv\Scripts\activate"

Install dependencies:

"pip install -r requirements.txt"

Apply database migrations:

"python manage.py migrate"

Start the development server:

"python manage.py runserver"

Open "http://127.0.0.1:8000/" in your browser.

Database

SQLite is used to store user accounts, projects, tasks, comments, and activity records.

Project Purpose

TaskFlow provides a simple and organized platform for project management and team collaboration.

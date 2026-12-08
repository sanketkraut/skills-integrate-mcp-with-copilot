# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities
- Discover clubs and request membership
- Create and manage clubs with student, club leader, and administrator roles

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Configure school accounts on the server. Keep these credentials out of source control:

   ```
   export SCHOOL_USERS='[
     {"email":"admin@mergington.edu","password":"replace-me","role":"administrator"},
     {"email":"leader@mergington.edu","password":"replace-me","role":"club_leader"},
     {"email":"student@mergington.edu","password":"replace-me","role":"student"}
   ]'
   ```

   Supported roles are `student`, `club_leader`, and `administrator`. Administrators create clubs and assign configured club leader accounts. Students request to join; the club's leaders or an administrator can approve or reject requests. Club leaders can update only clubs assigned to them.

3. Run the application:

   ```
   uvicorn app:app --app-dir src --reload
   ```

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| GET | `/activities` | Get activities and their current participants |
| POST | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity |
| GET | `/clubs` | Public club discovery; does not expose member lists or pending requests |
| GET | `/auth/me` | Verify credentials and return the signed-in user's role |
| GET | `/managed-clubs` | List all clubs for administrators or assigned clubs for club leaders |
| POST | `/clubs` | Create a club (administrator only) |
| PUT | `/clubs/{club_name}` | Update club details (administrator or assigned club leader) |
| POST | `/clubs/{club_name}/membership-requests` | Request membership (student only) |
| GET | `/clubs/{club_name}/membership-requests` | View pending requests (administrator or assigned club leader) |
| POST | `/clubs/{club_name}/membership-requests/{student_email}/decision` | Approve or reject a request (administrator or assigned club leader) |

## Data Model

Activities and clubs currently use in-memory data stores, so records reset when the server restarts. School accounts and their roles are configured in the server's `SCHOOL_USERS` environment variable; clients cannot assign themselves roles. The club APIs use HTTP Basic authentication, so deploy them only behind HTTPS and store credentials in a secret manager in shared environments.

Each club stores:

- Contact, description, category, officers, and schedule
- One or more assigned club leaders
- Approved members and pending membership requests

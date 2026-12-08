"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi import Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import hmac
import json
import os
from pathlib import Path

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

ROLES = {"student", "club_leader", "administrator"}


def load_school_users():
    """Load accounts and roles from server-side environment configuration."""
    raw_users = os.environ.get("SCHOOL_USERS", "[]")
    try:
        configured_users = json.loads(raw_users)
    except json.JSONDecodeError as error:
        raise RuntimeError("SCHOOL_USERS must contain a valid JSON array") from error

    if not isinstance(configured_users, list):
        raise RuntimeError("SCHOOL_USERS must contain a JSON array")

    users = {}
    for configured_user in configured_users:
        if not isinstance(configured_user, dict):
            raise RuntimeError("Each SCHOOL_USERS entry must be an object")

        email = configured_user.get("email")
        password = configured_user.get("password")
        role = configured_user.get("role")
        if not all(isinstance(value, str) and value for value in (email, password)):
            raise RuntimeError("Each school user needs a non-empty email and password")
        if not isinstance(role, str) or role not in ROLES:
            raise RuntimeError(f"School user {email} has an unsupported role")

        email = email.strip().lower()
        if not email or email in users:
            raise RuntimeError("SCHOOL_USERS must contain unique, non-empty emails")
        users[email] = {"email": email, "password": password, "role": role}

    return users


school_users = load_school_users()
clubs = {}
security = HTTPBasic(auto_error=False)


class ClubCreate(BaseModel):
    name: str = Field(min_length=1)
    contact: str = Field(min_length=1)
    description: str = Field(min_length=1)
    category: str = Field(min_length=1)
    officers: list[str] = Field(default_factory=list)
    schedule: str = Field(min_length=1)
    leaders: list[str] = Field(min_length=1)


class ClubUpdate(BaseModel):
    contact: str | None = None
    description: str | None = None
    category: str | None = None
    officers: list[str] | None = None
    schedule: str | None = None
    leaders: list[str] | None = None


class MembershipDecision(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")


def get_current_user(
        credentials: HTTPBasicCredentials | None = Depends(security)):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Sign in with your school account",
            headers={"WWW-Authenticate": "Basic"},
        )

    email = credentials.username.strip().lower()
    user = school_users.get(email)
    expected_password = user["password"] if user else ""
    password_matches = hmac.compare_digest(
        expected_password.encode("utf-8"),
        credentials.password.encode("utf-8"),
    )
    if user is None or not password_matches:
        raise HTTPException(
            status_code=401,
            detail="Invalid school email or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return {"email": user["email"], "role": user["role"]}


def require_roles(user, *roles):
    if user["role"] not in roles:
        raise HTTPException(status_code=403, detail="Insufficient permissions")


def get_club_or_404(club_name):
    club = clubs.get(club_name)
    if club is None:
        raise HTTPException(status_code=404, detail="Club not found")
    return club


def can_manage_club(user, club):
    return (
        user["role"] == "administrator"
        or (
            user["role"] == "club_leader"
            and user["email"] in club["leaders"]
        )
    )


def validate_leaders(leaders):
    if not leaders:
        raise HTTPException(status_code=400, detail="A club needs at least one leader")
    normalized_leaders = []
    for email in leaders:
        normalized_email = email.strip().lower()
        user = school_users.get(normalized_email)
        if user is None or user["role"] != "club_leader":
            raise HTTPException(
                status_code=400,
                detail=f"{email} is not a configured club leader",
            )
        if normalized_email not in normalized_leaders:
            normalized_leaders.append(normalized_email)
    return normalized_leaders


# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.get("/auth/me")
def get_authenticated_user(user: dict = Depends(get_current_user)):
    return {"email": user["email"], "role": user["role"]}


@app.get("/clubs")
def get_clubs():
    """Return public club discovery data without member or request details."""
    return [
        {
            "name": name,
            "contact": club["contact"],
            "description": club["description"],
            "category": club["category"],
            "officers": club["officers"],
            "schedule": club["schedule"],
            "leaders": club["leaders"],
        }
        for name, club in clubs.items()
    ]


@app.get("/managed-clubs")
def get_managed_clubs(user: dict = Depends(get_current_user)):
    require_roles(user, "administrator", "club_leader")
    if user["role"] == "administrator":
        return clubs
    return {
        name: club
        for name, club in clubs.items()
        if user["email"] in club["leaders"]
    }


@app.post("/clubs", status_code=201)
def create_club(club_data: ClubCreate, user: dict = Depends(get_current_user)):
    require_roles(user, "administrator")
    club_name = club_data.name.strip()
    if not club_name:
        raise HTTPException(status_code=400, detail="Club name cannot be empty")
    if club_name in clubs:
        raise HTTPException(status_code=409, detail="A club with this name already exists")

    club = club_data.model_dump()
    club["name"] = club_name
    club["leaders"] = validate_leaders(club["leaders"])
    club["members"] = []
    club["pending_members"] = []
    clubs[club_name] = club
    return club


@app.put("/clubs/{club_name}")
def update_club(
        club_name: str,
        updates: ClubUpdate,
        user: dict = Depends(get_current_user)):
    club = get_club_or_404(club_name)
    if not can_manage_club(user, club):
        raise HTTPException(status_code=403, detail="You cannot manage this club")

    changes = updates.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No club details were provided")
    if any(value is None for value in changes.values()):
        raise HTTPException(status_code=400, detail="Club details cannot be null")
    if "leaders" in changes:
        require_roles(user, "administrator")
        changes["leaders"] = validate_leaders(changes["leaders"])
    club.update(changes)
    return club


@app.post("/clubs/{club_name}/membership-requests", status_code=201)
def request_club_membership(
        club_name: str,
        user: dict = Depends(get_current_user)):
    require_roles(user, "student")
    club = get_club_or_404(club_name)
    email = user["email"]
    if email in club["members"]:
        raise HTTPException(status_code=409, detail="You are already a club member")
    if email in club["pending_members"]:
        raise HTTPException(status_code=409, detail="Your membership request is pending")
    club["pending_members"].append(email)
    return {"message": f"Membership request submitted for {club_name}"}


@app.get("/clubs/{club_name}/membership-requests")
def get_membership_requests(
        club_name: str,
        user: dict = Depends(get_current_user)):
    club = get_club_or_404(club_name)
    if not can_manage_club(user, club):
        raise HTTPException(status_code=403, detail="You cannot manage this club")
    return {"pending_members": club["pending_members"]}


@app.post("/clubs/{club_name}/membership-requests/{student_email}/decision")
def decide_membership_request(
        club_name: str,
        student_email: str,
        decision: MembershipDecision,
        user: dict = Depends(get_current_user)):
    club = get_club_or_404(club_name)
    if not can_manage_club(user, club):
        raise HTTPException(status_code=403, detail="You cannot manage this club")

    student_email = student_email.strip().lower()
    if student_email not in club["pending_members"]:
        raise HTTPException(status_code=404, detail="Membership request not found")
    club["pending_members"].remove(student_email)
    if decision.decision == "approve":
        club["members"].append(student_email)
        return {"message": f"Approved {student_email} for {club_name}"}
    return {"message": f"Rejected {student_email} for {club_name}"}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}

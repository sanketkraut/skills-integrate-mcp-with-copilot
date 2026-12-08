import unittest

from fastapi import HTTPException
from fastapi.security import HTTPBasicCredentials

from src import app as school_app


class ClubManagementTests(unittest.TestCase):
    def setUp(self):
        school_app.school_users.clear()
        school_app.school_users.update({
            "admin@mergington.edu": {
                "email": "admin@mergington.edu",
                "password": "admin-pass",
                "role": "administrator",
            },
            "leader@mergington.edu": {
                "email": "leader@mergington.edu",
                "password": "leader-pass",
                "role": "club_leader",
            },
            "student@mergington.edu": {
                "email": "student@mergington.edu",
                "password": "student-pass",
                "role": "student",
            },
            "other@mergington.edu": {
                "email": "other@mergington.edu",
                "password": "other-pass",
                "role": "club_leader",
            },
        })
        school_app.clubs.clear()

    def tearDown(self):
        school_app.clubs.clear()

    def create_club(self):
        data = school_app.ClubCreate(
            name="Chess Club",
            contact="chess@mergington.edu",
            description="Play chess",
            category="Games",
            officers=["Pat"],
            schedule="Fridays",
            leaders=["leader@mergington.edu"],
        )
        return school_app.create_club(
            data,
            {"email": "admin@mergington.edu", "role": "administrator"},
        )

    def test_only_administrators_can_create_clubs(self):
        data = school_app.ClubCreate(
            name="Chess Club",
            contact="chess@mergington.edu",
            description="Play chess",
            category="Games",
            schedule="Fridays",
            leaders=["leader@mergington.edu"],
        )

        with self.assertRaises(HTTPException) as error:
            school_app.create_club(
                data,
                {"email": "leader@mergington.edu", "role": "club_leader"},
            )

        self.assertEqual(error.exception.status_code, 403)
        self.assertEqual(school_app.clubs, {})

    def test_club_leader_can_update_only_assigned_clubs(self):
        self.create_club()
        leader = {"email": "leader@mergington.edu", "role": "club_leader"}
        other_leader = {"email": "other@mergington.edu", "role": "club_leader"}
        update = school_app.ClubUpdate(description="Weekly chess games")

        result = school_app.update_club("Chess Club", update, leader)
        self.assertEqual(result["description"], "Weekly chess games")

        with self.assertRaises(HTTPException) as error:
            school_app.update_club("Chess Club", update, other_leader)
        self.assertEqual(error.exception.status_code, 403)

        with self.assertRaises(HTTPException) as error:
            school_app.update_club(
                "Chess Club",
                school_app.ClubUpdate(leaders=["other@mergington.edu"]),
                leader,
            )
        self.assertEqual(error.exception.status_code, 403)

    def test_student_request_requires_club_leader_approval(self):
        self.create_club()
        student = {"email": "student@mergington.edu", "role": "student"}
        leader = {"email": "leader@mergington.edu", "role": "club_leader"}
        self.assertIn(
            "Membership request submitted",
            school_app.request_club_membership("Chess Club", student)["message"],
        )

        with self.assertRaises(HTTPException) as error:
            school_app.decide_membership_request(
                "Chess Club",
                student["email"],
                school_app.MembershipDecision(decision="approve"),
                student,
            )
        self.assertEqual(error.exception.status_code, 403)

        school_app.decide_membership_request(
            "Chess Club",
            student["email"],
            school_app.MembershipDecision(decision="approve"),
            leader,
        )
        self.assertEqual(school_app.clubs["Chess Club"]["members"], [student["email"]])
        self.assertEqual(school_app.clubs["Chess Club"]["pending_members"], [])

    def test_public_club_discovery_does_not_expose_membership_records(self):
        self.create_club()
        school_app.clubs["Chess Club"]["members"] = ["student@mergington.edu"]
        public_club = school_app.get_clubs()[0]

        self.assertEqual(public_club["name"], "Chess Club")
        self.assertNotIn("members", public_club)
        self.assertNotIn("pending_members", public_club)

    def test_basic_auth_uses_configured_server_role(self):
        user = school_app.get_current_user(
            HTTPBasicCredentials(
                username="LEADER@mergington.edu",
                password="leader-pass",
            )
        )
        self.assertEqual(user, {
            "email": "leader@mergington.edu",
            "role": "club_leader",
        })

        with self.assertRaises(HTTPException) as error:
            school_app.get_current_user(
                HTTPBasicCredentials(
                    username="leader@mergington.edu",
                    password="incorrect",
                )
            )
        self.assertEqual(error.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()

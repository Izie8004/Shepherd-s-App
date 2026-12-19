"""Optional sample records so the pastor can explore every screen before entering real data."""

from datetime import datetime, time, timedelta

from .models import now_local


def _next_weekday(now, weekday, hour, minute=0):
    days_ahead = (weekday - now.weekday()) % 7
    candidate = datetime.combine(now.date() + timedelta(days=days_ahead), time(hour, minute))
    if candidate <= now:
        candidate += timedelta(days=7)
    return candidate


def seed_sample_data(db):
    now = now_local()
    today = now.date()
    month_start = today.replace(day=1)
    last_month_start = (month_start - timedelta(days=1)).replace(day=1)

    def this_month_day(days_back):
        return max(month_start, today - timedelta(days=days_back))

    def last_month_day(day):
        return last_month_start.replace(day=min(day, 28))

    db.update_settings({"pastor_name": "Pastor John", "church_name": "Grace Chapel", "currency": "$"})

    grace = db.create_member({
        "full_name": "Grace Adeyemi", "phone": "0803 555 0142", "email": "grace.adeyemi@example.com",
        "address": "14 Palm Grove, Ibadan", "status": "New Convert",
        "joined_date": today - timedelta(days=18),
        "notes": "Accepted Christ during the community outreach. Loves singing and children's ministry.",
    })
    daniel = db.create_member({
        "full_name": "Daniel Okoro", "phone": "0806 555 0188", "email": "daniel.okoro@example.com",
        "address": "22 Unity Road, Ibadan", "status": "Member",
        "joined_date": today - timedelta(days=220), "birthday": "1984-03-12",
        "notes": "Serves on the ushering team. Wife: Ngozi. Three children.",
    })
    miriam = db.create_member({
        "full_name": "Miriam Balogun", "phone": "0812 555 0110", "email": "miriam.b@example.com",
        "address": "8 Olive Street, Ibadan", "status": "Member",
        "joined_date": today - timedelta(days=410), "birthday": "1990-07-24",
        "notes": "Leads the women's prayer circle. Recently started a new job.",
    })
    samuel = db.create_member({
        "full_name": "Samuel Nwosu", "phone": "0705 555 0164", "email": "samuel.nwosu@example.com",
        "address": "3 Hope Close, Ibadan", "status": "New Convert",
        "joined_date": today - timedelta(days=5),
        "notes": "Joined after the youth vigil. Works night shifts on weekdays.",
    })
    esther = db.create_member({
        "full_name": "Esther Mensah", "phone": "0818 555 0139", "email": "esther.mensah@example.com",
        "address": "40 Cedar Avenue, Ibadan", "status": "Member",
        "joined_date": today - timedelta(days=730), "birthday": "1978-11-02",
        "notes": "Coordinates the hospitality team. Grandmother of five.",
    })
    peter = db.create_member({
        "full_name": "Peter Adebayo", "phone": "0902 555 0176", "email": "peter.adebayo@example.com",
        "address": "11 Faith Lane, Ibadan", "status": "Visitor",
        "joined_date": today - timedelta(days=10),
        "notes": "Visited with his neighbour two Sundays ago. Open to joining a small group.",
    })
    rebecca = db.create_member({
        "full_name": "Rebecca Ibrahim", "phone": "0810 555 0125", "email": "rebecca.i@example.com",
        "address": "5 Peace Street, Ibadan", "status": "Member",
        "joined_date": today - timedelta(days=65), "birthday": "1995-05-17",
        "notes": "New mother. Appreciates calls and short visits.",
    })
    david = db.create_member({
        "full_name": "David Osei", "phone": "0703 555 0193", "email": "david.osei@example.com",
        "address": "18 Grace Road, Ibadan", "status": "Member",
        "joined_date": today - timedelta(days=300), "birthday": "1988-09-09",
        "notes": "Plays keyboard during worship. Studying for professional exams.",
    })

    # Care history ----------------------------------------------------------
    db.add_care(grace, "Prayer", now - timedelta(days=4, hours=2), "Prayed for her new walk of faith and her family.")
    db.add_care(miriam, "Visitation", now - timedelta(days=12), "Shared tea and prayed about her new job. She is encouraged.")
    db.add_care(miriam, "Check-up", now - timedelta(days=45), "Health is stable. She thanked God for strength.")
    db.add_care(daniel, "Check-up", now - timedelta(days=40), "Annual check-up call. Doing well and growing in the Word.")
    db.add_care(daniel, "Visitation", now - timedelta(days=70), "Prayed with the family at home. They asked for prayer over the children's school fees.")
    db.add_care(esther, "Visitation", now - timedelta(days=20), "Delivered a meal and prayed together. She sends greetings to the church.")
    db.add_care(esther, "Check-up", now - timedelta(days=100), "Good chat after service. Encouraged her to rest well.")
    db.add_care(samuel, "Check-up", now - timedelta(days=2), "First check-up. Joyful and settling in well. Needs prayer for his work schedule.")
    db.add_care(david, "Visitation", now - timedelta(days=3), "Encouraged him after the Bible study. Exams are going well.")
    db.add_care(david, "Check-up", now - timedelta(days=60), "All is well. Asked for prayer for wisdom at work.")
    db.add_care(rebecca, "Visitation", now - timedelta(days=65), "First home visit. Prayed for her and the baby.")
    db.add_care(samuel, "Call / Text", now - timedelta(days=1), "Sent an encouraging Bible verse and checked that he found a small group.")

    # Attendance ------------------------------------------------------------
    days_since_sunday = (today.weekday() + 1) % 7
    if days_since_sunday == 0:
        days_since_sunday = 7
    last_sunday = today - timedelta(days=days_since_sunday)
    db.save_attendance(None, last_sunday, "Sunday Service", 3, "Theme: The Good Shepherd",
                       [grace, daniel, miriam, samuel, esther, peter, david])
    db.save_attendance(None, last_sunday - timedelta(days=7), "Sunday Service", 2, "Guest preacher: Rev. Musa",
                       [grace, daniel, miriam, esther, rebecca, david])
    db.save_attendance(None, last_sunday - timedelta(days=4), "Prayer Meeting", 0, "Hour of intercession",
                       [daniel, miriam, esther, david, samuel])
    db.save_attendance(None, last_sunday - timedelta(days=14), "Sunday Service", 4, "Harvest Sunday",
                       [grace, daniel, miriam, esther, rebecca, david, samuel])
    db.save_attendance(None, last_sunday - timedelta(days=21), "Sunday Service", 1, "Communion service",
                       [daniel, miriam, esther, rebecca, david])

    # Giving ----------------------------------------------------------------
    db.add_tithe(grace, 120, this_month_day(3), "Tithe", "Cash", "First fruit after joining.")
    db.add_tithe(daniel, 350, this_month_day(5), "Tithe", "Bank Transfer", "")
    db.add_tithe(miriam, 500, this_month_day(7), "Tithe", "Bank Transfer", "Thanksgiving for the new job.")
    db.add_tithe(miriam, 100, this_month_day(7), "Offering", "Cash", "")
    db.add_tithe(samuel, 80, this_month_day(2), "Tithe", "Mobile Money", "")
    db.add_tithe(None, 240, this_month_day(4), "Offering", "Cash", "Combined Sunday offering.")
    db.add_tithe(esther, 600, this_month_day(10), "Tithe", "Cash", "")
    db.add_tithe(daniel, 400, last_month_day(9), "Tithe", "Bank Transfer", "")
    db.add_tithe(miriam, 550, last_month_day(14), "Tithe", "Bank Transfer", "")
    db.add_tithe(esther, 300, last_month_day(21), "Building Fund", "Cash", "Roof repair pledge.")

    # Reminders -------------------------------------------------------------
    tomorrow = today + timedelta(days=1)
    today_10 = datetime.combine(today, time(10, 0))
    today_15 = datetime.combine(today, time(15, 0))
    today_16 = datetime.combine(today, time(16, 0))
    if today_15 <= now:
        today_15 = now + timedelta(hours=2)
    if today_16 <= now:
        today_16 = now + timedelta(hours=3)
    if today_10 <= now:
        today_10 = now + timedelta(hours=1)

    db.create_reminder({
        "title": "First check-up with Grace", "notes": "Ask about her new faith, family, and joining a small group.",
        "category": "Check-up", "due_at": today_10, "repeat": "none", "member_id": grace,
    })
    db.create_reminder({
        "title": "Visit Daniel and family", "notes": "Bring the prayer guide and ask about the children's school fees.",
        "category": "Visitation", "due_at": today_15, "repeat": "none", "member_id": daniel,
    })
    db.create_reminder({
        "title": "Thank Peter for visiting", "notes": "Thank him for worshiping with us and invite him to the next small group.",
        "category": "Follow-up", "due_at": today_16, "repeat": "none", "member_id": peter,
    })
    db.create_reminder({
        "title": "Call Rebecca about hospital visit", "notes": "Arrange a convenient time for a short visit and prayer.",
        "category": "Visitation", "due_at": datetime.combine(today - timedelta(days=1), time(11, 0)),
        "repeat": "none", "member_id": rebecca,
    })
    db.create_reminder({
        "title": "Prepare for Sunday service", "notes": "Finalize the order of service and confirm the volunteers.",
        "category": "Service", "due_at": _next_weekday(now, 5, 17, 0), "repeat": "weekly", "member_id": None,
    })
    db.create_reminder({
        "title": "Midweek prayer meeting", "notes": "Lead intercession for families and new converts.",
        "category": "Service", "due_at": _next_weekday(now, 2, 18, 0), "repeat": "weekly", "member_id": None,
    })
    db.create_reminder({
        "title": "Weekly ministry team meeting", "notes": "Review the care list and plan follow-ups together.",
        "category": "Meeting", "due_at": _next_weekday(now, 0, 9, 0), "repeat": "weekly", "member_id": None,
    })
    next_month = (month_start + timedelta(days=32)).replace(day=1)
    db.create_reminder({
        "title": "Review monthly giving records", "notes": "Reconcile tithes and offerings with the treasurer.",
        "category": "Admin", "due_at": datetime.combine(next_month, time(10, 0)), "repeat": "monthly", "member_id": None,
    })

    done_one = db.create_reminder({
        "title": "Pray for Miriam's job interview", "notes": "",
        "category": "Follow-up", "due_at": now - timedelta(days=2, hours=3), "repeat": "none", "member_id": miriam,
    })
    db.complete_reminder(done_one, when=now - timedelta(days=2, hours=1))
    done_two = db.create_reminder({
        "title": "Send encouragement to Esther", "notes": "",
        "category": "Follow-up", "due_at": now - timedelta(days=4, hours=4), "repeat": "none", "member_id": esther,
    })
    db.complete_reminder(done_two, when=now - timedelta(days=4, hours=2))
    return True

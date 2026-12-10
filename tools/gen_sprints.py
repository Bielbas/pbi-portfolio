"""Synthetic data for the sprint / support statistics report.

Tables: People, Sprints, Tasks, BugsSupport, Comments.
All people, tickets and comments are invented.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from common import ANCHOR, RawDatabase, at, guid, make_rng, weighted

FOLDER = "sprint-statistics"

CURRENT_SPRINT = 100          # sprint that contains the anchor date
PLANNED_SPRINT = 101          # already created, not started
FIRST_SPRINT = 84
SPRINT_DAYS = 14

DEVELOPERS = ["Marta", "Tomas", "Victor", "Daniel", "Sofia", "Pablo"]
REPORTERS = ["Elena", "Irene", "Marta", "Tomas", "Victor", "Daniel", "Sofia", "Pablo"]
OWNERS = ["Elena", "Irene", "Marta", "Victor"]

TASK_SUMMARIES = [
    "Add export to CSV on the patient list", "Refactor notification scheduler", "Glucose chart: weekly view",
    "Fix timezone handling in reminders", "Onboarding flow: step 3 copy changes", "Cache lab results endpoint",
    "Upgrade charting library", "Add pagination to audit log", "Meal photo upload: retry on failure",
    "Dark mode for settings screen", "Sync weights from connected scale", "Doctor notes: rich text editor",
    "Migrate push notifications to new provider", "Improve login error messages", "Add Spanish translations for reports",
    "Appointment reminders by SMS", "Reduce app start time", "Dashboard: plan status filter",
    "Health journey: stage 4 content", "Blood pressure trends widget", "Add unit tests for BMI calculations",
    "Clean up unused feature flags", "Role based access for coaches", "Weekly summary e-mail",
    "Accessibility pass on forms", "Rate limiting for public API", "Device pairing wizard",
    "Lab test OCR: handle rotated scans", "Data retention job", "Survey after teleconsultation",
    "Search patients by national id", "Sort tasks by due date", "Add loading skeletons",
    "Document deployment checklist", "Rework empty states", "Add steps goal setting",
    "Password reset by magic link", "Mood tracking: monthly view", "Coach chat: unread badge",
    "Fix flaky integration tests", "Backfill missing plan periods", "Improve query for activity feed",
    "Introduce feature toggles service", "Company hierarchy in filters", "Add audit trail to habits",
    "Release notes page", "Monitor background sync errors", "Limit photo size before upload",
    "Add habit streaks", "Consent screen update", "Archive inactive companies", "Recalculate age bins nightly",
    "Speed up report rendering", "Validate phone numbers", "Extend session timeout", "Add health insurance field",
]
BUG_SUMMARIES = [
    "Chart shows duplicated points after sync", "Weight entry saved with wrong unit", "Reminder sent twice",
    "Login loop on older Android", "Lab test date shifted by one day", "Export fails for long names",
    "Blank screen after photo upload", "Filter resets when changing page", "Wrong total on plan summary",
    "Push notification opens wrong screen", "Glucose range colours inverted", "Crash when device is unpaired",
    "Appointment shown in wrong timezone", "Search ignores accents", "Coach cannot reassign task",
    "Translated label missing on stage 5", "Report totals differ from list", "Password rule message unclear",
    "Slow loading of patient profile", "Duplicate contact created on signup", "Steps not counted after midnight",
    "Mood icon not updated", "Cannot delete draft prescription", "Session expires during upload",
]
SUPPORT_SUMMARIES = [
    "Change company for a group of users", "Restore access for a coach account", "Explain difference in monthly numbers",
    "Add new clinic to the hierarchy", "Bulk update of plan end dates", "Merge duplicated patient profiles",
    "Provide list of inactive users", "Reset two factor authentication", "Correct lab result entered by mistake",
    "Extend plan for a pilot group", "New dashboard access request", "Remove test accounts from statistics",
    "Update contact e-mail for a patient", "Recalculate report for last quarter", "Enable language for a company",
    "Question about glucose ranges", "Deactivate users who left the program", "Data export for an audit",
]
CATEGORIES = {"Dashboard": 5, "AI tools": 3, "Data changes": 4, "UI/UX": 3, "Release Report": 1, "Old App": 2, "Other": 3, None: 2}
PRIORITIES = {"Highest": 1, "High": 3, "Medium": 6, "Low": 4, "Lowest": 1}
PRIORITY_ORDER = {"lowest": 1, "low": 2, "medium": 3, "high": 4, "highest": 5}
STATUS_ORDER = {"to do": 1, "in progress": 2, "in review": 3, "waiting for deployment": 4, "blocked": 5}

COMMENT_OPENERS = [
    "@{to} could you take a look at this one?", "@{to} can you confirm the expected behaviour?",
    "@{to} I need the account id to reproduce it.", "@{to} is this still happening after the last release?",
    "@{to} please check the attached screenshot.", "@{to} which environment was it?",
]
COMMENT_REPLIES = [
    "Looking into it now.", "Reproduced, working on a fix.", "Fixed on the dev branch, waiting for review.",
    "This is expected, the value is rounded.", "Deployed, please verify.", "Done on my side.",
    "I could not reproduce it, need more details.", "Added to the current sprint.",
]


def sprint_start(number: int) -> datetime:
    """Sprint 100 starts on the Monday ten days before the anchor."""
    start_current = at(ANCHOR - timedelta(days=10), 9, 0)
    return start_current + timedelta(days=SPRINT_DAYS * (number - CURRENT_SPRINT))


def sprint_of(moment: datetime | None) -> int | None:
    if moment is None:
        return None
    best = None
    for number in range(FIRST_SPRINT, PLANNED_SPRINT + 1):
        if sprint_start(number) <= moment:
            best = number
    return best


def build_people(rng):
    names = sorted(set(DEVELOPERS + REPORTERS + OWNERS))
    return [{"Id": f"712020:{guid(rng, upper=False)}", "Name": n} for n in names]


def build_sprints():
    rows = []
    for number in range(FIRST_SPRINT, PLANNED_SPRINT + 1):
        start = sprint_start(number)
        rows.append({
            "SprintText": f"DEV Sprint {number}",
            "StartDate": start,
            "EndDate": start + timedelta(days=11, hours=8),
            "SprintNumber": number,
        })
    return rows


def build_tasks(rng):
    """One row per task per sprint it was planned in (only the two latest sprints)."""
    rows = []
    summaries = TASK_SUMMARIES[:]
    rng.shuffle(summaries)
    key_no = 2300
    previous, current = CURRENT_SPRINT - 1, CURRENT_SPRINT

    def task_row(key, sprint, first_sprint, finished, in_deploy, issue_type, status, assignee, owner, summary):
        return {
            "Key": key,
            "SprintFormatted": f"Sprint {sprint}",
            "SprintNumber": sprint,
            "Finished": float(finished) if finished is not None else None,
            "Origin": "New" if first_sprint == sprint else "Old",
            "SprintsAge": sprint - first_sprint,
            "IsCurrentSprint": "Yes" if sprint == current else "No",
            "IsPreviousSprint": "Yes" if sprint == previous else "No",
            "Issue Type": issue_type,
            "Status": status,
            "Assignee": assignee,
            "Task owner": owner,
            "Summary": summary,
            "AssigneeEquelsOwner": "TRUE" if assignee == owner else "FALSE",
            "InDeploymentSprint": in_deploy,
        }

    for i, summary in enumerate(summaries):
        key_no += rng.randint(1, 4)
        key = f"DEV-{key_no}"
        issue_type = weighted(rng, {"Task": 5, "Story": 3, "Sub-task": 3, "Bug": 2})
        assignee = rng.choice(DEVELOPERS)
        owner = assignee if rng.random() < 0.35 else rng.choice(OWNERS)
        # where did the task start?
        scenario = weighted(rng, {
            "prev_done": 16, "prev_carried_done": 6, "prev_carried_open": 5,
            "old_done_prev": 4, "old_carried_open": 3, "cur_done": 11, "cur_open": 13,
        })
        if scenario == "prev_done":
            rows.append(task_row(key, previous, previous, previous, previous if rng.random() < 0.3 else None,
                                 issue_type, "Done", assignee, owner, summary))
        elif scenario == "prev_carried_done":
            for s in (previous, current):
                rows.append(task_row(key, s, previous, current, current if rng.random() < 0.4 else None,
                                     issue_type, "Done", assignee, owner, summary))
        elif scenario == "prev_carried_open":
            status = weighted(rng, {"In Progress": 4, "In Review": 3, "Blocked": 1, "Waiting for deployment": 2})
            in_deploy = current if status == "Waiting for deployment" else None
            for s in (previous, current):
                rows.append(task_row(key, s, previous, None, in_deploy, issue_type, status, assignee, owner, summary))
        elif scenario == "old_done_prev":
            first = previous - rng.randint(1, 3)
            rows.append(task_row(key, previous, first, previous, None, issue_type,
                                 weighted(rng, {"Done": 5, "Won't do": 1}), assignee, owner, summary))
        elif scenario == "old_carried_open":
            first = previous - rng.randint(1, 4)
            status = weighted(rng, {"In Progress": 3, "Blocked": 2, "To Do": 2})
            for s in (previous, current):
                rows.append(task_row(key, s, first, None, None, issue_type, status, assignee, owner, summary))
        elif scenario == "cur_done":
            rows.append(task_row(key, current, current, current, current if rng.random() < 0.3 else None,
                                 issue_type, weighted(rng, {"Done": 9, "Won't do": 1}), assignee, owner, summary))
        else:
            status = weighted(rng, {"To Do": 4, "In Progress": 5, "In Review": 3, "Waiting for deployment": 2, "Blocked": 1})
            in_deploy = current if status == "Waiting for deployment" else None
            rows.append(task_row(key, current, current, None, in_deploy, issue_type, status, assignee, owner, summary))
    rows.sort(key=lambda r: (r["SprintNumber"], r["Key"]))
    return rows


def build_bugs_and_comments(rng):
    bugs, comments = [], []
    now = at(ANCHOR, 11, 30)
    window_start = sprint_start(CURRENT_SPRINT - 1)
    key_no = 800
    plan = [("Bug", s) for s in BUG_SUMMARIES] + [("Support", s) for s in SUPPORT_SUMMARIES]
    plan += [("Bug", s + " (regression)") for s in BUG_SUMMARIES[:10]] + [("Support", s + " - follow up") for s in SUPPORT_SUMMARIES[:8]]
    rng.shuffle(plan)

    for issue_type, summary in plan:
        key_no += rng.randint(1, 5)
        key = f"SUP-{key_no}"
        priority = weighted(rng, PRIORITIES)
        assignee = rng.choice(DEVELOPERS)
        reporter = assignee if rng.random() < 0.08 else rng.choice([r for r in REPORTERS if r != assignee])
        outcome = weighted(rng, {"done": 10, "wont": 2, "open": 7})
        if outcome == "open":
            created = now - timedelta(days=rng.choice([0, 1, 1, 2, 3, 4, 6, 8, 11, 15, 22, 30]), hours=rng.randint(1, 9))
        else:
            created = window_start + timedelta(hours=rng.randint(-200, 24 * 24))
        created = min(created, now - timedelta(hours=2))
        created = created.replace(minute=rng.randint(0, 59), second=0)

        in_progress = done = wont_do = None
        if outcome != "open" or rng.random() < 0.6:
            in_progress = created + timedelta(hours=rng.choice([1, 2, 4, 8, 20, 30, 50, 80]))
            if in_progress > now:
                in_progress = None
        if outcome == "done":
            base = in_progress or created
            done = base + timedelta(hours=rng.choice([3, 6, 20, 26, 48, 72, 100, 160, 240]))
            done = max(done, window_start + timedelta(hours=3))
            if done > now:
                done = now - timedelta(hours=rng.randint(1, 30))
            if in_progress and in_progress > done:
                in_progress = created + (done - created) / 2
            status = "Done"
        elif outcome == "wont":
            wont_do = created + timedelta(hours=rng.choice([5, 24, 50, 90]))
            wont_do = max(wont_do, window_start + timedelta(hours=5))
            if wont_do > now:
                wont_do = now - timedelta(hours=rng.randint(1, 20))
            if in_progress and in_progress > wont_do:
                in_progress = None
            status = "Won't do"
        else:
            status = weighted(rng, {"In Progress": 5, "In Review": 3, "Blocked": 2, "Waiting for deployment": 2, "To Do": 3}) \
                if in_progress else "To Do"

        done_sprint, wont_sprint = sprint_of(done), sprint_of(wont_do)
        category = weighted(rng, CATEGORIES) or "N/A"
        bugs.append({
            "Key": key, "Priority": priority, "Issue Type": issue_type, "Status": status,
            "Assignee": assignee, "Task category": category, "Reporter": reporter,
            "Created": created, "CreatedSprint": sprint_of(created),
            "In Progress": in_progress, "InProgressSprint": sprint_of(in_progress),
            "Done": done, "DoneSprint": done_sprint,
            "Won't do": wont_do, "WontDoSprint": wont_sprint,
            "PriorityOrder": PRIORITY_ORDER.get(priority.lower(), 6),
            "StatusOrder": STATUS_ORDER.get(status.lower(), 6),
            "Summary": summary,
            "Resolved": float(done_sprint if done_sprint is not None else wont_sprint) if (done_sprint or wont_sprint) else None,
        })

        # --- comments -------------------------------------------------------
        end = done or wont_do or now
        thread = []
        if rng.random() < 0.82 and reporter != assignee:
            # reporter mentions the assignee, the assignee usually answers
            t0 = created + timedelta(minutes=rng.randint(3, 90))
            thread.append((t0, reporter, rng.choice(COMMENT_OPENERS).format(to=assignee)))
            answered = outcome != "open" or rng.random() < 0.6
            if answered:
                limit = {"Highest": 2, "High": 8, "Medium": 24, "Low": 48, "Lowest": 48}[priority]
                late = rng.random() < 0.25
                hours = rng.uniform(limit * 1.2, limit * 3 + 6) if late else rng.uniform(0.3, max(1.0, limit * 0.8))
                t1 = created + timedelta(hours=hours)
                if t1 < end and t1 < now:
                    thread.append((t1, assignee, rng.choice(COMMENT_REPLIES)))
                    if rng.random() < 0.45:
                        # assignee asks back, reporter may or may not reply
                        t2 = t1 + timedelta(hours=rng.uniform(0.5, 20))
                        if t2 < now:
                            thread.append((t2, assignee, rng.choice(COMMENT_OPENERS).format(to=reporter)))
                            if outcome != "open" or rng.random() < 0.5:
                                t3 = t2 + timedelta(hours=rng.uniform(1, 60))
                                if t3 < now:
                                    thread.append((t3, reporter, rng.choice(COMMENT_REPLIES)))
        elif rng.random() < 0.5:
            t0 = created + timedelta(hours=rng.uniform(1, 30))
            if t0 < now:
                thread.append((t0, assignee, rng.choice(COMMENT_REPLIES)))
        for created_at, author, text in sorted(thread):
            comments.append({"Key": key, "Created": created_at.replace(microsecond=0), "Author": author, "Text": text})

    order = {"To Do": 1}
    bugs.sort(key=lambda r: (r["PriorityOrder"], r["StatusOrder"], r["Key"]))
    return bugs, comments


# People as they appear in the tracker export (display names); the report shortens them to first names.
FULL_NAMES = {"Marta": "Marta Salinas", "Tomas": "Tomas Herrero", "Victor": "Victor Lagos", "Daniel": "Daniel Ortega",
              "Sofia": "Sofia Ramirez", "Pablo": "Pablo Nunez", "Elena": "Dr. Elena Vidal", "Irene": "Irene Campos"}
OTHER_TEAM = ["Bruno Tapia", "Nadia Ferrer", "Hugo Paredes"]      # work of other teams, filtered out by the report
SPRINT_LABEL = "DEV Sprint {}"


def display(first_name, rng, title=True):
    """Display name with the casing noise a manual export has."""
    if first_name is None:
        return None
    full = FULL_NAMES[first_name]
    if not title:
        full = full.removeprefix("Dr. ")
    return full.lower() if rng.random() < 0.15 and not full.startswith("Dr") else full


def moment_in_sprint(number, rng, now):
    start = sprint_start(number)
    latest = min(start + timedelta(days=11), now - timedelta(hours=1))
    return (start + timedelta(seconds=rng.randint(3600, max(7200, int((latest - start).total_seconds()))))).replace(microsecond=0)


def write_raw(rng, people, sprints, tasks, bugs, comments):
    """Write the data the way it arrives: one workbook sheet per export, one row per status transition."""
    db = RawDatabase(FOLDER)
    now = at(ANCHOR, 11, 30)

    # --- People sheet: repeated on every ticket they reported
    sheet = []
    for p in people:
        for _ in range(rng.randint(1, 4)):
            sheet.append({"Reporter.accountId": p["Id"], "Reporter.displayName": display(p["Name"], rng)})
    rng.shuffle(sheet)
    db.table("Jira", "People", {"Reporter.accountId": "text", "Reporter.displayName": "text"}, sheet)

    # --- SPRINTS sheet: taken from the sprint field of tickets, so it repeats and holds multi-sprint values
    sheet = []
    for s in sprints:
        for _ in range(rng.randint(1, 3)):
            sheet.append({"Sprint": s["SprintText"], "Sprint.startDate": s["StartDate"], "Sprint.endDate": s["EndDate"]})
    for a, b in zip(sprints[-5:], sprints[-4:]):
        sheet.append({"Sprint": f'{a["SprintText"]};{b["SprintText"]}', "Sprint.startDate": None, "Sprint.endDate": None})
    sheet += [{"Sprint": None, "Sprint.startDate": None, "Sprint.endDate": None}] * 3
    rng.shuffle(sheet)
    db.table("Jira", "SPRINTS", {"Sprint": "text", "Sprint.startDate": "datetime*", "Sprint.endDate": "datetime*"}, sheet)

    # --- TASKS sheet
    by_key = {}
    for row in tasks:
        by_key.setdefault(row["Key"], []).append(row)
    owners = sorted({r["Task owner"] for r in tasks})
    epic = {owner: f"DEV-21{n:02d}" for n, owner in enumerate(owners, start=10)}
    sheet = []

    def task_rows(static, transitions):
        for to, when in transitions or [(None, None)]:
            sheet.append({**static, "Status Transition.to": to, "Status Transition.date": when})

    for owner, key in epic.items():           # parent items: they only pass their owner on to sub-tasks
        task_rows({"Key": key, "Parent": None, "Sprint": None, "Issue Type": "Epic", "Status": "In Progress", "Assignee": None,
                   "Task owner": display(owner, rng, False), "Summary": f"Workstream {owner}", "Created": sprint_start(FIRST_SPRINT)}, None)
    for key, rows in by_key.items():
        r = rows[0]
        first = min(x["SprintNumber"] - x["SprintsAge"] for x in rows)
        last = max(x["SprintNumber"] for x in rows)
        created = sprint_start(first) - timedelta(days=rng.randint(1, 6), hours=rng.randint(0, 5))
        inherit = r["Issue Type"] == "Sub-task" and rng.random() < 0.6
        static = {"Key": key, "Parent": epic[r["Task owner"]] if r["Issue Type"] == "Sub-task" else None,
                  "Sprint": ";".join(SPRINT_LABEL.format(n) for n in range(first, last + 1)), "Issue Type": r["Issue Type"],
                  "Status": r["Status"], "Assignee": display(r["Assignee"], rng, False),
                  "Task owner": None if inherit else display(r["Task owner"], rng, False), "Summary": r["Summary"], "Created": created}
        transitions = [("In Progress", sprint_start(first) + timedelta(hours=rng.randint(2, 40)))] if r["Status"] != "To Do" else []
        if r["InDeploymentSprint"] is not None:
            transitions.append(("Waiting for deployment", moment_in_sprint(r["InDeploymentSprint"], rng, now)))
        if r["Finished"] is not None:
            transitions.append((r["Status"], moment_in_sprint(int(r["Finished"]), rng, now)))
        task_rows(static, transitions)
    n = 2900
    for person in OTHER_TEAM * 2 + [None, None]:                 # other teams' work and unassigned items
        n += rng.randint(1, 5)
        task_rows({"Key": f"DEV-{n}", "Parent": None, "Sprint": SPRINT_LABEL.format(CURRENT_SPRINT), "Issue Type": "Task",
                   "Status": "In Progress", "Assignee": person, "Task owner": display("Irene", rng, False), "Summary": "Platform maintenance",
                   "Created": sprint_start(CURRENT_SPRINT) - timedelta(days=2)}, None)
    for i in range(6):                                           # finished long ago: outside the two reported sprints
        n += rng.randint(1, 5)
        old = CURRENT_SPRINT - rng.randint(4, 9)
        task_rows({"Key": f"DEV-{n}", "Parent": None, "Sprint": SPRINT_LABEL.format(old), "Issue Type": "Task", "Status": "Done",
                   "Assignee": display(rng.choice(DEVELOPERS), rng), "Task owner": display(rng.choice(OWNERS), rng, False),
                   "Summary": "Archived work item", "Created": sprint_start(old) - timedelta(days=3)},
                  [("Done", sprint_start(old) + timedelta(days=rng.randint(1, 9)))])
    db.table("Jira", "TASKS", {"Key": "text", "Parent": "text", "Sprint": "text", "Issue Type": "text", "Status": "text",
                               "Assignee": "text", "Task owner": "text", "Summary": "text", "Created": "datetime*",
                               "Status Transition.to": "text", "Status Transition.date": "datetime*"}, sheet)

    # --- BugsSupport sheet
    sheet = []

    def bug_rows(static, transitions):
        for to, when in transitions:
            sheet.append({**static, "Status Transition.to": to, "Status Transition.date": when})

    for b in bugs:
        static = {"Key": b["Key"], "Issue Type": b["Issue Type"], "Priority": b["Priority"], "Status": b["Status"],
                  "Assignee": display(b["Assignee"], rng), "Reporter": display(b["Reporter"], rng), "Created": b["Created"],
                  "Summary": b["Summary"], "Task category": None if b["Task category"] == "N/A" else b["Task category"]}
        transitions = [("To Do", b["Created"])]
        if b["In Progress"]:
            transitions.append(("In Progress", b["In Progress"]))
            if b["Done"] and rng.random() < 0.5:
                transitions.append(("In Review", b["In Progress"] + (b["Done"] - b["In Progress"]) / 2))
        if b["Done"]:
            transitions.append(("Done", b["Done"]))
        if b["Won't do"]:
            transitions.append(("Won't do", b["Won't do"]))
        bug_rows(static, transitions)
    n = 700
    for i in range(10):                                          # solved long ago, or handled by another team
        n += rng.randint(1, 6)
        long_ago = i < 6
        created = sprint_start(CURRENT_SPRINT - (6 if long_ago else 1)) + timedelta(hours=rng.randint(1, 200))
        static = {"Key": f"SUP-{n}", "Issue Type": rng.choice(["Bug", "Support"]), "Priority": "Medium",
                  "Status": "Done" if long_ago else "In Progress",
                  "Assignee": display(rng.choice(DEVELOPERS), rng) if long_ago else rng.choice(OTHER_TEAM),
                  "Reporter": display(rng.choice(REPORTERS), rng), "Created": created, "Summary": "Archived ticket", "Task category": "Other"}
        bug_rows(static, [("To Do", created), ("Done", created + timedelta(hours=30))] if long_ago else [("To Do", created)])
    db.table("Jira", "BugsSupport", {"Key": "text", "Issue Type": "text", "Priority": "text", "Status": "text", "Assignee": "text",
                                     "Reporter": "text", "Created": "datetime*", "Summary": "text", "Status Transition.date": "datetime*",
                                     "Status Transition.to": "text", "Task category": "text"}, sheet)

    # --- BSComments sheet: mentions are stored as account ids
    account = {p["Name"]: p["Id"] for p in people}
    sheet = []
    for c in comments:
        text = c["Text"]
        for name in sorted(account, key=len, reverse=True):
            text = text.replace("@" + name, f"[~accountid:{account[name]}]")
        sheet.append({"Key": c["Key"], "Comment.created": c["Created"], "Comment.authorDisplayName": display(c["Author"], rng),
                      "Comment.text": text})
    db.table("Jira", "BSComments", {"Key": "text", "Comment.created": "datetime*", "Comment.authorDisplayName": "text",
                                    "Comment.text": "text"}, sheet)
    db.write_schema()


def main():
    rng = make_rng(20261)
    print("Sprint statistics")
    people, sprints, tasks = build_people(rng), build_sprints(), build_tasks(rng)
    bugs, comments = build_bugs_and_comments(rng)
    write_raw(rng, people, sprints, tasks, bugs, comments)


if __name__ == "__main__":
    main()

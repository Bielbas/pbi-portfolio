"""Synthetic data for the corporate health-programme insights report.

A fictional digital health provider runs programmes (diabetes, weight loss,
cardiovascular, prevention) for the employees of fictional client companies.
All companies, people, measurements and identifiers are invented.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from common import (ANCHOR, FIRST_NAMES_F, FIRST_NAMES_M, LAST_NAMES, at, clamp, guid, make_rng,
                    rand_time, weighted, RawDatabase)

FOLDER = "companies-insights"

# Fixed identifiers that the model's DAX and the report filters refer to.
ROLE_PATIENT = "5E0B7C1A-2D94-4F6B-8A31-C7E90D4B6F12"
ROLE_TESTER = "A93F2D60-7B18-4C5E-9D02-1F6E8B3A4C75"
ROLE_PROFESSIONAL = "1C7D4E8F-5A26-4B93-B0E1-6D2F9A8C3B47"
ROLE_ADMIN = "E2A6B9D3-8F41-4C07-A5D8-3B1C7E9F0A64"
DEVICE_TYPE_GLUCOMETER = "8B4E1F7C-6A39-4D25-90CB-2E5A7D1F3C86"
EXCLUDED_TEST_EMAIL = "qa.account@example.com"

COMPANY_TREE = {
    "ASEGURA": {
        "Cobrex": ["Division Norte", "Division Centro", "Fundicion Costa", "Casa Matriz"],
        "Portuaria Austral": [],
        "Lactosur": ["Planta Osorno", "Planta Los Lagos"],
    },
    "MEDISUR": {},
    "Banco Meridional": {"Sucursales Norte": [], "Sucursales Sur": [], "Casa Central": []},
    "TecnoAndes": {},
    "Aguas del Valle": {"Operaciones": [], "Administracion": []},
}
HABIT_SMOKES = "B7C3D915-4E62-4A08-9F1D-2A6E8C0B5D73"
HABIT_DRINKS = "D1F8A264-9B37-4C5E-8A20-6E3B7F9C1D48"
HABIT_OTHER = "0A5E9C31-7D24-4B86-B3F7-9C1D2E4A6B50"
DIABETES_TYPE_1 = "4C9E2B70-A1D5-4F38-8E06-7B3A5D9C1F24"
DIABETES_TYPE_2 = "9A1D6F35-2C84-4E7B-B5C0-1E8F3A7D4B69"
DIABETES_NONE = "E3B7C0A9-5F16-4D82-9A4E-8C2D6B1F7035"
DIABETES_GESTATIONAL = "2F6A8D14-C7B3-4950-A1E9-5D0C3B7F8E26"
DIABETES_OTHER = ["7D0B4E92-3A6C-4F15-8B27-C9E1A5D3F604", "B5E2C7A1-8D49-4036-9F7C-0A3D6E1B4C85", "1E9F3B6D-0C57-4A82-B4D1-7F2A8C5E3091",
                  "C8A4D0F7-6B21-4E93-A5B8-3D7E9C1F2A46"]
FREE_PLAN_TERM = "6E2A9C47-1B58-4D03-A7F6-3C9D0E5B8A21"   # members on this plan term are shown as the free tier
FREE_TIER = "Retalia - Free"            # virtual company added under ASEGURA
TEST_COMPANY = "Medora Test"
POPULATION = {                           # leaf path -> number of members
    "ASEGURA|Cobrex|Division Norte": 330, "ASEGURA|Cobrex|Division Centro": 270,
    "ASEGURA|Cobrex|Fundicion Costa": 190, "ASEGURA|Cobrex|Casa Matriz": 150,
    "ASEGURA|Portuaria Austral": 170, "ASEGURA|Lactosur|Planta Osorno": 120,
    "ASEGURA|Lactosur|Planta Los Lagos": 90, f"ASEGURA|{FREE_TIER}": 110,
    "MEDISUR": 70, "Banco Meridional|Sucursales Norte": 140, "Banco Meridional|Sucursales Sur": 120,
    "Banco Meridional|Casa Central": 160, "TecnoAndes": 230, "Aguas del Valle|Operaciones": 130,
    "Aguas del Valle|Administracion": 80, "B2C": 240, TEST_COMPANY: 18,
}
PLANS = [
    ("Diabetes Care", 30), ("Diabetes Care Asynchronous", 12), ("Weight Loss Programme", 18),
    ("Cardiovascular Health", 12), ("Prevention Plus", 14), ("Full Health", 6), ("FSL Sensor Plan", 5),
    ("Plan Básico", 6), ("Plan MEDISUR", 0), ("Coastal pilot", 3),
]
INSURERS = ["Salud Andina", "Previsora del Sur", "Fondo Nacional", "Vida Plena", "Cruz Verde Seguros"]
STAFF = ["Laura Benavides", "Camila Rojas", "System Admin", "Andrea Molina", "Marta Kowal", "Piotr Lis",
         "Billing Service", "Renewal Job"]
DEACTIVATING_STAFF = STAFF[:6]           # the names listed in the UsersDeactivated measure
ACTIVITY_TYPES = ["Login", "Open dashboard", "View lab results", "Open chat", "Update profile"]
MOODS = ["Malo", "Promedio", "Bueno"]
HYPERTENSION_CODES = ["BA00.Z", "BA00.0", "BA00.1", "BA04.Z", "BA00.Y"]
OTHER_CODES = ["5B81.0", "5C80.0", "CA23.0", "DA42.Z", "7A00", "ME84.2"]
STAGE_MESSAGES = {1: "1 week", 2: "2 weeks", 3: "2 weeks", 4: "3 weeks", 5: "1 month", 6: "1 month", 7: "6 weeks", 8: "2 months"}


def plan_type(name: str) -> str:
    n = name.lower()
    if "weight" in n or "perdida" in n:
        return "weight loss"
    for key in ("cardiovascular", "diabetes", "prevention", "full"):
        if key in n:
            return key
    if "fsl" in n:
        return "FSL"
    if "básico" in n:
        return "basic"
    if "medisur" in n:
        return "MEDISUR"
    return "Coastal pilot"


def age_on(birth: date, today: date) -> int:
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def age_bin(age) -> str:
    if age is None:
        return "Not specified"
    for limit, label in [(20, "18-20"), (30, "21-30"), (40, "31-40"), (50, "41-50"), (60, "51-60"),
                         (70, "61-70"), (80, "71-80"), (90, "81-90")]:
        if age <= limit:
            return label
    return "91+"


def main():
    rng = make_rng(20263)
    print("Companies insights")
    now = at(ANCHOR, 12, 0)

    # ---------------------------------------------------------------- companies
    companies, by_path = [], {}

    def add_company(name, path, cid=None, doctors=False):
        parts = path.split("|")
        special = parts[0] in ("B2C", TEST_COMPANY)
        if special and len(parts) == 1:
            levels = [parts[0], parts[0], "---"]
        else:
            levels = [parts[i] if i < len(parts) else "---" for i in range(3)]
        row = {"Id": cid or guid(rng), "Name": name, "FullPath": path, "Level1": levels[0], "Level2": levels[1],
               "Level3": levels[2], "UseMedoraDoctors": doctors}
        companies.append(row)
        by_path[path] = row["Id"]

    for l1, children in COMPANY_TREE.items():
        add_company(l1, l1, doctors=l1 in ("ASEGURA", "TecnoAndes"))
        for l2, leaves in children.items():
            add_company(l2, f"{l1}|{l2}", doctors=l1 == "ASEGURA")
            for l3 in leaves:
                add_company(l3, f"{l1}|{l2}|{l3}", doctors=l1 == "ASEGURA")
    add_company(FREE_TIER, f"ASEGURA|{FREE_TIER}", cid=FREE_TIER)
    add_company("B2C", "B2C", cid="B2C")
    add_company(TEST_COMPANY, TEST_COMPANY)
    companies.sort(key=lambda r: r["Name"])

    # ---------------------------------------------------------------- reference tables
    plans = [{"Id": guid(rng), "Name": name} for name, _ in PLANS]
    plan_periods_ref = []
    for plan, (name, weight) in zip(plans, PLANS):
        for months in (3, 6, 12):
            plan_periods_ref.append({
                "Id": guid(rng), "TermId": guid(rng), "PlanId": plan["Id"], "PlanName": name,
                "PlanNameClean": "async" if "asynchronous" in name.lower() else "sync",
                "PlanType": plan_type(name), "_months": months, "_weight": weight})
    next(pp for pp in plan_periods_ref if pp["PlanType"] == "basic")["Id"] = FREE_PLAN_TERM
    stages_ref = [{"Id": guid(rng), "Number": n} for n in range(1, 9)]
    device_types = [{"Id": DEVICE_TYPE_GLUCOMETER, "ShortName": "gluGo"},
                    {"Id": guid(rng), "ShortName": "Glucose Manual"},
                    {"Id": guid(rng), "ShortName": "Dash Glucose Manual"},
                    {"Id": guid(rng), "ShortName": "freeStyle"}]
    device_weights = {"gluGo": 55, "Glucose Manual": 25, "Dash Glucose Manual": 8, "freeStyle": 12}
    moods_ref = [{"Id": guid(rng), "Name": m} for m in MOODS]
    diseases_ref = [{"Id": guid(rng), "StandardName": n} for n in
                    ["arterial hypertension", "dyslipidemia", "hypothyroidism", "asthma", "fatty liver"]]
    insurers_ref = [{"Id": guid(rng), "Name": n} for n in INSURERS]
    activity_types_ref = [{"Id": guid(rng), "Name": n} for n in ACTIVITY_TYPES]
    activity_levels = [guid(rng) for _ in range(4)]

    # ---------------------------------------------------------------- output buffers
    T = {name: [] for name in [
        "crm", "users", "user_roles", "contacts_health", "plan_periods", "onboarding", "journey", "lab_tests",
        "ai_tests", "ai_items", "ai_params", "diabetes", "diagnoses", "diseases", "devices", "measures", "weights",
        "pressures", "foods", "moods", "steps", "habits", "audit", "audit_details", "audit_login",
        "audit_login_details", "tasks", "task_participants", "helpdesks", "activities"]}
    used_gov, used_email = set(), set()

    def new_gov():
        while True:
            g = f"{rng.randint(6_000_000, 25_999_999)}{rng.choice('0123456789K')}"
            if g not in used_gov:
                used_gov.add(g)
                return g

    # staff users (coaches / doctors / system accounts)
    staff_users = {}
    for name in STAFF:
        uid = guid(rng)
        staff_users[name] = uid
        T["users"].append({"Id": uid, "PersonId": guid(rng), "LastLoginOnUTC": rand_time(rng, ANCHOR - timedelta(days=rng.randint(0, 6))),
                           "FirstEverLogin": None, "Name": name})
        T["user_roles"].append({"Id": guid(rng), "UserId": uid,
                                "RoleId": ROLE_ADMIN if "Admin" in name or "Job" in name or "Service" in name else ROLE_PROFESSIONAL})

    # ---------------------------------------------------------------- members
    for path, count in POPULATION.items():
        company_id = by_path[path]
        is_test = path == TEST_COMPANY
        is_free = FREE_TIER in path
        maturity = rng.uniform(0.75, 1.15)             # how engaged this client is overall
        for i in range(count):
            gender = weighted(rng, {"Male": 52, "Female": 44, "Not specified": 4})
            first = rng.choice(FIRST_NAMES_F if gender == "Female" else FIRST_NAMES_M)
            last, last2 = rng.choice(LAST_NAMES), rng.choice(LAST_NAMES)
            birth = None if rng.random() < 0.03 else date(ANCHOR.year - int(clamp(rng.gauss(44, 11), 19, 78)), rng.randint(1, 12), rng.randint(1, 28))
            age = None if birth is None else age_on(birth, ANCHOR)
            contact_id, user_id, ch_id = guid(rng), guid(rng), guid(rng)
            while True:
                email = f"{first}.{last}{rng.randint(1, 999)}@example.com".lower()
                if email not in used_email:
                    used_email.add(email)
                    break
            if is_test and i == 0:
                email = EXCLUDED_TEST_EMAIL
            gov = new_gov()

            # --- plan ------------------------------------------------------
            weights_by_plan = [(pp, pp["_weight"]) for pp in plan_periods_ref if pp["Id"] != FREE_PLAN_TERM]
            if path == "MEDISUR":
                pool = [pp for pp in plan_periods_ref if pp["PlanType"] == "MEDISUR"]
            elif is_free:
                pool = [pp for pp in plan_periods_ref if pp["Id"] == FREE_PLAN_TERM]
            else:
                pool = None
            ref = rng.choice(pool) if pool else rng.choices([p for p, _ in weights_by_plan], weights=[w for _, w in weights_by_plan])[0]
            ptype = ref["PlanType"]
            joined_days_ago = int(clamp(rng.expovariate(1 / 210), 3, 640))
            start_day = ANCHOR - timedelta(days=joined_days_ago)
            fate = weighted(rng, {"active": 74, "expired": 10, "deactivated": 9, "former": 5, "pending": 2})
            if fate == "active":
                due_day = ANCHOR + timedelta(days=rng.randint(25, 30 * ref["_months"]))
                state, status = 0, 1
            elif fate == "pending":
                start_day = ANCHOR - timedelta(days=rng.randint(0, 12))
                due_day = start_day + timedelta(days=30 * ref["_months"])
                state, status = 0, 0
            elif fate == "expired":
                due_day = ANCHOR - timedelta(days=rng.randint(2, 90))
                start_day = min(start_day, due_day - timedelta(days=30 * ref["_months"]))
                state, status = 0, 1
            elif fate == "deactivated":
                length = rng.choice([8, 15, 25, 40, 55, 75, 120])
                due_day = min(start_day + timedelta(days=length), ANCHOR - timedelta(days=1))
                start_day = due_day - timedelta(days=length)
                state, status = 1, 2
            else:
                due_day = ANCHOR - timedelta(days=rng.randint(5, 200))
                start_day = min(start_day, due_day - timedelta(days=90))
                state, status = 1, 4
            joined_days_ago = (ANCHOR - start_day).days
            modifier = rng.choice(DEACTIVATING_STAFF) if fate == "deactivated" and rng.random() < 0.8 else \
                weighted(rng, {"System Admin": 4, "Renewal Job": 5, "Billing Service": 3, "Laura Benavides": 1, "Camila Rojas": 1})
            T["plan_periods"].append({"Id": guid(rng), "DueOnUTC": at(due_day, 23, 59), "StartsOnUTC": at(start_day),
                                      "PlanTermId": ref["Id"], "PatientId": ch_id, "StateCode": state,
                                      "StatusCode": status, "Name": modifier})

            # --- onboarding & login ------------------------------------------
            onboarded = fate != "pending" and rng.random() < (0.93 if fate == "active" else 0.8)
            engagement = weighted(rng, {"low": 30, "mid": 45, "high": 25})
            if not onboarded:
                engagement = "none"
            intensity = {"none": 0.0, "low": 0.35, "mid": 1.0, "high": 1.9}[engagement] * maturity
            active_until = min(ANCHOR, due_day) if fate != "active" else ANCHOR
            active_days = max(1, (active_until - start_day).days)
            first_login = last_login = None
            if onboarded:
                first_login = rand_time(rng, start_day + timedelta(days=min(active_days, rng.choice([0, 0, 1, 2, 4, 9]))), 7, 22)
                quiet = {"low": rng.randint(8, 120), "mid": rng.randint(0, 25), "high": rng.randint(0, 5)}[engagement]
                last_login = max(first_login, rand_time(rng, active_until - timedelta(days=min(quiet, active_days)), 6, 23))
                last_login = min(last_login, now)
                log_id = guid(rng)
                T["audit_login"].append({"Id": log_id, "CreatedOnUTC": first_login, "RegardingEntityId": user_id,
                                         "NewValue": first_login.strftime("%Y-%m-%dT%H:%M:%S")})
                T["audit_login_details"].append({"Id": guid(rng), "NewValue": first_login.strftime("%Y-%m-%dT%H:%M:%S"), "ChangeLogId": log_id})
                # app activity
                n_logins = int(active_days * {"low": 0.04, "mid": 0.16, "high": 0.45}[engagement] * maturity) + 1
                days = {(first_login.date() - start_day).days, (last_login.date() - start_day).days}
                while len(days) < min(n_logins, active_days + 1):
                    days.add(rng.randint(0, active_days))
                for d in sorted(days):
                    day = start_day + timedelta(days=d)
                    if day > ANCHOR:
                        continue
                    T["activities"].append({"Id": guid(rng), "CreatedOnUTC": day, "UserId": user_id, "Type": "Login"})
                    if rng.random() < 0.35:
                        T["activities"].append({"Id": guid(rng), "CreatedOnUTC": day, "UserId": user_id,
                                                "Type": rng.choice(ACTIVITY_TYPES[1:])})

            # onboarding control records (invitations)
            if rng.random() < 0.55:
                T["onboarding"].append({"Id": guid(rng), "StatusCode": 1 if onboarded else 0, "CompanyId": None if company_id == "B2C" else company_id,
                                        "PlanTermId": ref["Id"], "CreatedOnUTC": start_day - timedelta(days=rng.randint(0, 20)),
                                        "GovernmentId": gov, "StateCode": 1 if onboarded else 0})

            # --- person records ----------------------------------------------
            is_m = gender == "Male"
            height = int(clamp(rng.gauss(173 if is_m else 160, 7), 145, 200))
            start_bmi = clamp(rng.gauss(30.5 if ptype in ("weight loss", "diabetes") else 27.5, 4.6), 18.0, 48)
            start_weight = round(start_bmi * (height / 100) ** 2, 1)
            T["crm"].append({"Id": contact_id, "Birthdate": birth, "PrimaryEmailAddress": email, "CompanyId": company_id,
                             "Age": age, "AgeBins": age_bin(age), "GovernmentId": gov,
                             "MobilePhone": f"+00 9 5550 {rng.randint(1000, 9999)}" if rng.random() > 0.12 else "--",
                             "Name": f"{first} {last} {last2}"})
            T["users"].append({"Id": user_id, "PersonId": contact_id, "LastLoginOnUTC": last_login,
                               "FirstEverLogin": first_login, "Name": f"{first} {last}"})
            T["user_roles"].append({"Id": guid(rng), "UserId": user_id, "RoleId": ROLE_PATIENT})
            if is_test:
                T["user_roles"].append({"Id": guid(rng), "UserId": user_id, "RoleId": ROLE_TESTER})
            T["contacts_health"].append({
                "Id": ch_id, "Waist": str(int(clamp(start_bmi * 3.1 + rng.gauss(0, 6), 62, 150))) if rng.random() > 0.3 else None,
                "Height": str(height) if rng.random() > 0.03 else None,
                "Weight": str(start_weight) if rng.random() > 0.03 else None,
                "PersonId": contact_id, "Gender": gender, "ActivityLevelId": rng.choice(activity_levels),
                "Insurance": rng.choice(INSURERS) if rng.random() > 0.2 else None,
                "BedTime": datetime(2000, 1, 1, rng.choice([21, 22, 22, 23, 23]), rng.choice([0, 15, 30, 45])),
                "WakeUpTime": datetime(2000, 1, 1, rng.choice([5, 6, 6, 7, 7, 8]), rng.choice([0, 15, 30, 45])),
                "MedisurEnrollmentCheckedOnUTC": rand_time(rng, start_day, 8, 18) if path == "MEDISUR" else None,
                "MedisurEnrollmentStatus": 1 if path == "MEDISUR" else None,
                "MedisurSucursalId": rng.randint(101, 140) if path == "MEDISUR" else None})

            # --- conditions ---------------------------------------------------
            diabetic = rng.random() < {"diabetes": 0.9, "FSL": 0.95, "full": 0.3, "cardiovascular": 0.22}.get(ptype, 0.09)
            hypertensive = rng.random() < {"cardiovascular": 0.7, "diabetes": 0.38, "full": 0.3}.get(ptype, 0.16)
            if diabetic and rng.random() < 0.8:
                T["diabetes"].append({"Id": guid(rng), "PatientId": ch_id,
                                      "DiabetesDiagnosisId": weighted(rng, {"Type II": 80, "Type I": 12, "Gestational": 3, "Other": 5})})
            elif rng.random() < 0.02:
                T["diabetes"].append({"Id": guid(rng), "PatientId": ch_id, "DiabetesDiagnosisId": "Other"})
            if diabetic and rng.random() < 0.75:
                code = weighted(rng, {"5A11": 70, "5A11.0": 14, "5A10": 12, "5A10.Z": 4})
                T["diagnoses"].append({"Id": guid(rng), "PatientId": ch_id, "DiseaseCodeICD": code,
                                       "StatusCode": 0 if rng.random() < 0.92 else 1})
            if hypertensive:
                if rng.random() < 0.7:
                    T["diagnoses"].append({"Id": guid(rng), "PatientId": ch_id,
                                           "DiseaseCodeICD": rng.choice(HYPERTENSION_CODES), "StatusCode": 0})
                if rng.random() < 0.6:
                    T["diseases"].append({"Id": guid(rng), "PatientId": ch_id, "Hypertension": "arterial hypertension"})
            if rng.random() < 0.2:
                T["diagnoses"].append({"Id": guid(rng), "PatientId": ch_id, "DiseaseCodeICD": rng.choice(OTHER_CODES),
                                       "StatusCode": 0 if rng.random() < 0.85 else 2})

            # habits with their audit trail (so "before vs now" can be compared)
            for habit, base_rate in (("smokes", 0.24), ("drinks", 0.42)):
                if rng.random() < 0.85:
                    had = rng.random() < base_rate
                    quit_it = had and onboarded and rng.random() < 0.3 * min(1.5, intensity + 0.3)
                    habit_id = guid(rng)
                    T["habits"].append({"Id": habit_id, "PatientId": ch_id, "Name": habit, "HasHabit": had and not quit_it})
                    added = guid(rng)
                    T["audit"].append({"Id": added, "CreatedOnUTC": start_day, "Action": "Added", "RegardingEntityId": habit_id})
                    T["audit_details"].append({"Id": guid(rng), "ChangeLogId": added, "OldValue": None, "NewValue": "True" if had else "False"})
                    if quit_it:
                        modified = guid(rng)
                        T["audit"].append({"Id": modified, "CreatedOnUTC": start_day + timedelta(days=rng.randint(10, max(11, active_days))),
                                           "Action": "Modified", "RegardingEntityId": habit_id})
                        T["audit_details"].append({"Id": guid(rng), "ChangeLogId": modified, "OldValue": "True", "NewValue": "False"})

            if not onboarded:
                continue

            # --- programme journey -----------------------------------------
            stage_day = start_day
            for ref_stage in stages_ref:
                if stage_day > active_until:
                    break
                T["journey"].append({"PatientId": ch_id, "ProgramStageId": ref_stage["Id"], "StageNumber": ref_stage["Number"],
                                     "CreatedOnUTC": stage_day, "Id": guid(rng),
                                     "EstimateTimeDays": [7, 14, 14, 21, 30, 30, 42, 60][ref_stage["Number"] - 1],
                                     "EstimateTimeMessage": STAGE_MESSAGES[ref_stage["Number"]]})
                stage_day = stage_day + timedelta(days=int(rng.choice([6, 9, 14, 20, 28, 40, 60]) / max(0.5, intensity)))

            # --- lab tests ----------------------------------------------------
            n_tests = rng.choice([0, 1, 1, 2, 2, 3, 4]) if (diabetic or ptype in ("cardiovascular", "full")) else rng.choice([0, 0, 1, 1, 2])
            hba = clamp(rng.gauss(7.9, 1.2), 6.3, 12.5) if diabetic else clamp(rng.gauss(5.5, 0.35), 4.6, 6.4)
            chol = clamp(rng.gauss(212, 34), 130, 320)
            for k in range(n_tests):
                day = start_day + timedelta(days=int(k * rng.uniform(75, 120)) + rng.randint(0, 20))
                if day > active_until:
                    break
                if k:
                    hba = clamp(hba - rng.gauss(0.45, 0.35) * min(1.6, intensity + 0.2), 4.8 if not diabetic else 5.6, 13)
                    chol = clamp(chol - rng.gauss(9, 10) * min(1.6, intensity + 0.2), 120, 330)
                test_id = guid(rng)
                hdl = round(clamp(rng.gauss(46 if is_m else 55, 11), 24, 95))
                trig = round(clamp(rng.lognormvariate(4.95, 0.4), 50, 560))
                manual = rng.random() < 0.55
                has_ai = (not manual) or rng.random() < 0.5
                row = {"Id": test_id, "PatientId": ch_id, "LabTestDate": day,
                       "Hba1c": round(hba, 1) if manual else None, "Hba1cLabTest": None,
                       "CholesterolTotal": None, "HDL": None, "Triglycerides": None}
                if has_ai:
                    ai_id = guid(rng)
                    ai_vals = {"Hba1c": round(hba, 1) if rng.random() < 0.9 else None,
                               "CholesterolTotal": float(round(chol)) if rng.random() < 0.85 else None,
                               "HDL": float(hdl) if rng.random() < 0.8 else None,
                               "Triglycerides": float(trig) if rng.random() < 0.8 else None}
                    row.update({"Hba1cLabTest": ai_vals["Hba1c"], "CholesterolTotal": ai_vals["CholesterolTotal"],
                                "HDL": ai_vals["HDL"], "Triglycerides": ai_vals["Triglycerides"]})
                    T["ai_tests"].append({"Id": ai_id, "PatientLabTestId": test_id,
                                          "Docs LabReportItem.Hba1c": ai_vals["Hba1c"],
                                          "Docs LabReportItem.CholesterolTotal": ai_vals["CholesterolTotal"],
                                          "Docs LabReportItem.HDL": ai_vals["HDL"], "Docs LabReportItem.Triglycerides": ai_vals["Triglycerides"]})
                    T["ai_items"].append({"LabReportId": ai_id, **ai_vals})
                    for unit, value in (("%", ai_vals["Hba1c"]), ("mg/dL", ai_vals["CholesterolTotal"]),
                                        ("mg/dL", ai_vals["HDL"]), ("mg/dL", ai_vals["Triglycerides"])):
                        if value is not None:
                            T["ai_params"].append({"LabReportItemId": guid(rng), "Unit": unit, "Result": str(value)})
                T["lab_tests"].append(row)

            # --- glucose devices -------------------------------------------
            if diabetic and rng.random() < 0.85 or rng.random() < 0.04:
                dname = "freeStyle" if ptype == "FSL" else weighted(rng, device_weights)
                dtype = next(d["Id"] for d in device_types if d["ShortName"] == dname)
                dev_id = guid(rng)
                T["devices"].append({"Id": dev_id, "PatientId": ch_id, "DeviceTypeId": dtype, "DeviceName": dname})
                base = clamp(28.7 * hba - 46.7 + 25, 95, 300)
                if dname == "freeStyle":
                    span = min(active_days, 45)
                    for d in range(span):
                        day = active_until - timedelta(days=d)
                        for _ in range(rng.randint(5, 9)):
                            T["measures"].append({"Id": guid(rng), "PatientDeviceId": dev_id, "MeasureDate": day,
                                                  "Measure": float(int(clamp(rng.gauss(base, 42), 42, 390)))})
                else:
                    n = int(active_days * rng.choice([0.05, 0.15, 0.4, 0.9]) * min(1.6, intensity)) + rng.randint(0, 2)
                    for _ in range(n):
                        d = rng.randint(0, active_days)
                        drift = -0.10 * d * min(1.5, intensity)
                        T["measures"].append({"Id": guid(rng), "PatientDeviceId": dev_id, "MeasureDate": start_day + timedelta(days=d),
                                              "Measure": float(int(clamp(rng.gauss(base + 18 + drift, 34), 45, 380)))})

            # --- weights -----------------------------------------------------
            if rng.random() < 0.82:
                per_month = rng.choice([0.5, 1, 1.5, 2.5, 4, 6]) * min(1.5, intensity + 0.2)
                n = max(1, int(active_days / 30 * per_month))
                days = sorted({rng.randint(0, active_days) for _ in range(n)} | ({0} if rng.random() < 0.6 else set()))
                trend = rng.gauss(-0.018, 0.012) * (1.4 if ptype == "weight loss" else 1.0) * min(1.6, intensity + 0.3)
                for d in days:
                    w = clamp(start_weight + trend * d + rng.gauss(0, 0.6), 40, 190)
                    T["weights"].append({"Id": guid(rng), "PatientId": ch_id, "WeightOnUTC": start_day + timedelta(days=d),
                                         "Weight": round(w, 1), "Impedance": float(rng.randint(380, 620)) if rng.random() < 0.4 else None})

            # --- blood pressure ----------------------------------------------
            if rng.random() < (0.75 if hypertensive else 0.3):
                sys0 = clamp(rng.gauss(142 if hypertensive else 121, 11), 98, 185)
                days = sorted({rng.randint(0, active_days) for _ in range(int(rng.choice([1, 2, 4, 8, 14]) * min(1.5, intensity + 0.3)) + 1)})
                for d in days:
                    systolic = int(clamp(sys0 - 0.05 * d * min(1.5, intensity) + rng.gauss(0, 6), 92, 190))
                    T["pressures"].append({"Id": guid(rng), "PatientId": ch_id, "Diastolic": float(int(clamp(systolic * 0.63 + rng.gauss(0, 5), 55, 118))),
                                           "Systolic": float(systolic), "BloodPressureOnUTC": start_day + timedelta(days=d)})

            # --- meals, moods, steps, tasks, chat -----------------------------
            if rng.random() < 0.7:
                per_month = rng.choice([2, 6, 12, 20, 35, 55]) * min(1.5, intensity)
                for _ in range(int(min(active_days, 240) / 30 * per_month)):
                    d = active_until - timedelta(days=rng.randint(0, min(active_days, 240)))
                    carbs, fat, protein = rng.uniform(12, 95), rng.uniform(4, 42), rng.uniform(6, 52)
                    T["foods"].append({"Id": guid(rng), "PatientId": ch_id, "FoodDate": d,
                                       "TotalCalories": float(round(carbs * 4 + fat * 9 + protein * 4)), "Carbohydrate": round(carbs, 1),
                                       "Fat": round(fat, 1), "Fiber": round(rng.uniform(0.5, 13), 1), "Protein": round(protein, 1)})
            if rng.random() < 0.55:
                per_month = rng.choice([1, 3, 6, 12, 22]) * min(1.5, intensity)
                mood_bias = rng.uniform(-0.6, 0.9)
                for _ in range(int(min(active_days, 240) / 30 * per_month)):
                    d = active_until - timedelta(days=rng.randint(0, min(active_days, 240)))
                    mood = MOODS[int(clamp(round(1 + mood_bias + rng.gauss(0, 0.75)), 0, 2))]
                    T["moods"].append({"Id": guid(rng), "CreatedOnUTC": d, "PatientId": ch_id, "Mood": mood,
                                       "MoodSort": str(MOODS.index(mood) + 1)})
            if rng.random() < 0.32:
                span = min(active_days, rng.choice([30, 60, 90, 150]))
                level = clamp(rng.gauss(6400, 2200), 1500, 14000)
                for d in range(span + 1):
                    day = active_until - timedelta(days=span - d)
                    worn = rng.random() < 0.86
                    growth = 1 + 0.0016 * d * min(1.4, intensity)
                    weekend = 0.82 if day.weekday() >= 5 else 1.0
                    T["steps"].append({"PatientId": ch_id, "ActivityDate": day,
                                       "Steps": float(int(clamp(rng.gauss(level * growth * weekend, 1700), 0, 26000))) if worn else 0.0})
            for _ in range(int(rng.choice([0, 1, 2, 3, 5, 7]) * min(1.5, intensity + 0.3))):
                d = start_day + timedelta(days=rng.randint(0, active_days + 20))
                done = d <= ANCHOR
                status = weighted(rng, {3: 78, 4: 12, 5: 10}) if done else weighted(rng, {1: 6, 2: 4})
                T["tasks"].append({"Id": guid(rng), "PatientId": ch_id, "StartsOnUTC": d, "DueOnUTC": d,
                                   "TaskType": weighted(rng, {1: 5, 2: 4, 3: 2, 4: 1}), "StatusCode": status})
            if rng.random() < 0.3:
                for _ in range(rng.choice([1, 1, 2, 3, 5])):
                    T["task_participants"].append({"Id": guid(rng), "PatientTaskId": guid(rng), "PatientId": ch_id,
                                                   "StatusCode": weighted(rng, {3: 80, 4: 10, 5: 10})})
            for _ in range(int(rng.choice([0, 0, 1, 2, 4, 7, 12]) * min(1.5, intensity))):
                T["helpdesks"].append({"Id": guid(rng), "MessageOnUTC": start_day + timedelta(days=rng.randint(0, active_days)),
                                       "PatientId": ch_id})

    # people who were invited but have not created an account yet
    for path, count in POPULATION.items():
        if path in ("B2C", TEST_COMPANY):
            continue
        for _ in range(int(count * rng.uniform(0.08, 0.3))):
            T["onboarding"].append({"Id": guid(rng), "StatusCode": weighted(rng, {0: 80, 3: 10, 4: 10}), "CompanyId": by_path[path],
                                    "PlanTermId": rng.choice(plan_periods_ref)["Id"],
                                    "CreatedOnUTC": ANCHOR - timedelta(days=rng.randint(0, 150)),
                                    "GovernmentId": new_gov(), "StateCode": 0})

    rls = [{"Company": "ASEGURA", "Email": "manager.asegura@example.com", "Language": "es"},
           {"Company": "Cobrex", "Email": "health.cobrex@example.com", "Language": "es"},
           {"Company": "Division Norte", "Email": "site.norte@example.com", "Language": "es"},
           {"Company": "Banco Meridional", "Email": "wellbeing.banco@example.com", "Language": "en"},
           {"Company": "TecnoAndes", "Email": "people.tecnoandes@example.com", "Language": "en"},
           {"Company": "Aguas del Valle", "Email": "rrhh.aguas@example.com", "Language": "es"}]

    for name in ("activities", "steps", "measures", "foods", "weights", "moods"):
        key = {"activities": "CreatedOnUTC", "steps": "ActivityDate", "measures": "MeasureDate", "foods": "FoodDate",
               "weights": "WeightOnUTC", "moods": "CreatedOnUTC"}[name]
        T[name].sort(key=lambda r: r[key])

    # ---------------------------------------------------------------- write (source-database shape)
    db = RawDatabase(FOLDER)
    setup = at(ANCHOR - timedelta(days=900), 9, 0)
    LITE = {"CreatedOnUTC": "datetime*", "ModifiedOnUTC": "datetime*", "StateCode": "int", "StatusCode": "int", "TenantId": "int"}
    STD = {"Name": "text", "ShortName": "text", "CreatedById": "text", "CreatedOnUTC": "datetime*", "ModifiedById": "text",
           "ModifiedOnUTC": "datetime*", "OwnerId": "text", "AssignedOnUTC": "datetime*", "CreatedOnDateTimeOffset": "number",
           "ModifiedOnDateTimeOffset": "number", "AssignedOnDateTimeOffset": "number", "StateCode": "int", "StatusCode": "int",
           "TenantId": "int"}

    def lite(created=setup):
        return {"CreatedOnUTC": created, "ModifiedOnUTC": created, "StateCode": 0, "StatusCode": 0, "TenantId": 1}

    def ref_table(schema, item, rows, columns):
        db.table(schema, item, {**columns, "Description": "text", **LITE}, [{**lite(), **r, "Description": None} for r in rows])

    # companies: the virtual rows (B2C, free tier) are added by the report query, not stored in the source
    path_id = {c["FullPath"]: c["Id"] for c in companies}
    db.table("Core", "Companies",
             {"Id": "text", "ParentCompanyId": "text", "Name": "text", "ShortName": "text", "UseMedoraDoctors": "logical", **LITE},
             [{**lite(), "Id": c["Id"], "ParentCompanyId": path_id.get(c["FullPath"].rpartition("|")[0]), "Name": c["Name"],
               "ShortName": c["Name"], "UseMedoraDoctors": c["UseMedoraDoctors"]}
              for c in companies if c["Id"] not in ("B2C", FREE_TIER)])
    asegura_id = path_id["ASEGURA"]

    db.table("Core", "Users", {"Id": "text", "PersonId": "text", "LastLoginOnUTC": "datetime*", "Name": "text", "IsActive": "logical",
                               "LanguageCode": "text", **LITE},
             [{**lite(), "Id": u["Id"], "PersonId": u["PersonId"], "LastLoginOnUTC": u["LastLoginOnUTC"], "Name": u["Name"],
               "IsActive": True, "LanguageCode": "es"} for u in T["users"]])
    db.table("Core", "UserRoles", {"Id": "text", "UserId": "text", "RoleId": "text", **LITE}, [{**lite(), **r} for r in T["user_roles"]])
    ref_table("Core", "UserEventTypes", activity_types_ref, {"Id": "text", "Name": "text"})
    type_id = {a["Name"]: a["Id"] for a in activity_types_ref}
    db.table("Core", "UserEvents", {"Id": "text", "CreatedOnUTC": "datetime*", "UserId": "text", "EventTypeId": "text",
                                    "DeviceInfo": "text", "StatusCode": "int", "TenantId": "int"},
             [{"Id": a["Id"], "CreatedOnUTC": a["CreatedOnUTC"], "UserId": a["UserId"], "EventTypeId": type_id[a["Type"]],
               "DeviceInfo": "ios" if i % 3 else "android", "StatusCode": 0, "TenantId": 1} for i, a in enumerate(T["activities"])])

    # change log: one table for every audited entity; the report reads habit changes and first logins from it
    log, details = [], []
    for a in T["audit"]:
        log.append({**a, "RegardingEntityLogicalName": "PatientHabit"})
    for a in T["audit_login"]:
        log.append({"Id": a["Id"], "CreatedOnUTC": a["CreatedOnUTC"], "Action": "Modified", "RegardingEntityId": a["RegardingEntityId"],
                    "RegardingEntityLogicalName": "User"})
    for d in T["audit_details"]:
        details.append({**d, "PropertyChanged": "HasHabit"})
    for d in T["audit_login_details"]:
        details.append({**d, "OldValue": None, "PropertyChanged": "LastLoginOnUTC"})
    for c in rng.sample(T["crm"], k=len(T["crm"]) // 6):            # audited changes the report does not use
        log_id = guid(rng)
        log.append({"Id": log_id, "CreatedOnUTC": ANCHOR - timedelta(days=rng.randint(1, 300)), "Action": "Modified",
                    "RegardingEntityId": c["Id"], "RegardingEntityLogicalName": "Person"})
        details.append({"Id": guid(rng), "ChangeLogId": log_id, "OldValue": None, "NewValue": "updated", "PropertyChanged": "MobilePhone"})
    db.table("Core", "ChangeLog", {"Id": "text", "RegardingEntityId": "text", "RegardingEntityLogicalName": "text", "Action": "text",
                                   "CreatedOnUTC": "datetime*", "ChangedByUserId": "text", "TenantId": "int"},
             [{**r, "ChangedByUserId": None, "TenantId": 1} for r in log])
    std_columns = {**STD, "CreatedOnUTC": "datetime", "ModifiedOnUTC": "datetime", "AssignedOnUTC": "datetime"}
    db.table("Core", "ChangeLogDetails", {"Id": "text", "ChangeLogId": "text", "PropertyChanged": "text", "OldValue": "text",
                                          "NewValue": "text*", **std_columns},
             [{**r, "StateCode": 0, "StatusCode": 0, "TenantId": 1} for r in details])

    def with_dash(gov):
        return f"{gov[:-1]}-{gov[-1]}" if gov and rng.random() < 0.5 else gov

    db.table("Directory", "Persons",
             {"Id": "text", "Birthdate": "date", "Gender": "text", "MobilePhone": "text", "PrimaryEmailAddress": "text", "Name": "text",
              "GovernmentId": "text", "CompanyId": "text", "AcceptedTermsAndConditions": "logical", "AllowMarketingEmails": "logical", **LITE},
             [{**lite(), "Id": c["Id"], "Birthdate": c["Birthdate"], "Gender": None,
               "MobilePhone": None if c["MobilePhone"] == "--" else c["MobilePhone"], "PrimaryEmailAddress": c["PrimaryEmailAddress"],
               "Name": c["Name"], "GovernmentId": with_dash(c["GovernmentId"]),
               "CompanyId": None if c["CompanyId"] == "B2C" else asegura_id if c["CompanyId"] == FREE_TIER else c["CompanyId"],
               "AcceptedTermsAndConditions": True, "AllowMarketingEmails": rng.random() < 0.3} for c in T["crm"]])
    db.table("Support", "EnrollmentRequests",
             {"Id": "text", "StatusCode": "int", "StateCode": "int", "CompanyId": "text", "PlanTermId": "text", "CreatedOnUTC": "datetime*",
              "GovernmentId": "text", "ModifiedOnUTC": "datetime*", "Channel": "text", "TenantId": "int"},
             [{**o, "GovernmentId": with_dash(o["GovernmentId"]), "ModifiedOnUTC": o["CreatedOnUTC"], "Channel": "web", "TenantId": 1}
              for o in T["onboarding"]])

    insurer_id = {i["Name"]: i["Id"] for i in insurers_ref}
    ref_table("Care", "Insurers", insurers_ref, {"Id": "text", "Name": "text"})
    db.table("Care", "Patients",
             {"Id": "text", "PersonId": "text", "Gender": "int", "Waist": "text", "Height": "text", "Weight": "text",
              "ActivityLevelId": "text", "InsurerId": "text", "BedTime": "datetime", "WakeUpTime": "datetime",
              "GlycosylatedHemoglobinTakenOnUTC": "datetime*", "MedisurEnrollmentCheckedOnUTC": "datetime*",
              "MedisurEnrollmentStatus": "int", "MedisurSucursalId": "int", **LITE},
             [{**lite(), **{k: v for k, v in p.items() if k != "Insurance"}, "Gender": {"Female": 1, "Male": 2}.get(p["Gender"]),
               "InsurerId": insurer_id.get(p["Insurance"]), "GlycosylatedHemoglobinTakenOnUTC": None} for p in T["contacts_health"]])

    # plan terms: full history per member; the report keeps the latest one and shows who changed it last
    terms = []
    other_terms = [pp["Id"] for pp in plan_periods_ref if pp["Id"] != FREE_PLAN_TERM]
    for p in T["plan_periods"]:
        terms.append({**p, "ModifiedById": staff_users[p["Name"]], "Name": "Plan term", "TotalAmount": 0.0, "MonthAmount": 0.0,
                      "CreatedOnUTC": p["StartsOnUTC"], "ModifiedOnUTC": p["StartsOnUTC"], "TenantId": 1})
        if p["PlanTermId"] != FREE_PLAN_TERM and rng.random() < 0.2:      # an earlier, finished term
            due = p["StartsOnUTC"] - timedelta(days=rng.randint(1, 40))
            start = due - timedelta(days=rng.choice([90, 180, 365]))
            terms.append({"Id": guid(rng), "DueOnUTC": due, "StartsOnUTC": start, "PlanTermId": rng.choice(other_terms),
                          "PatientId": p["PatientId"], "StateCode": 1, "StatusCode": 4, "ModifiedById": staff_users["Renewal Job"],
                          "Name": "Plan term", "TotalAmount": 0.0, "MonthAmount": 0.0, "CreatedOnUTC": start, "ModifiedOnUTC": due,
                          "TenantId": 1})
    db.table("Care", "PatientPlanTerms",
             {"Id": "text", "PlanTermId": "text", "PatientId": "text", "StartsOnUTC": "datetime*", "DueOnUTC": "datetime*",
              "StateCode": "int", "StatusCode": "int", "ModifiedById": "text", "TotalAmount": "number", "MonthAmount": "number",
              "Name": "text", "CreatedOnUTC": "datetime*", "ModifiedOnUTC": "datetime*", "TenantId": "int"}, terms)
    ref_table("Care", "Plans", plans, {"Id": "text", "Name": "text"})
    db.table("Care", "PlanTerms", {"Id": "text", "TermId": "text", "PlanId": "text", "DurationMonths": "int", "Price": "number", **LITE},
             [{**lite(), "Id": r["Id"], "TermId": r["TermId"], "PlanId": r["PlanId"], "DurationMonths": r["_months"], "Price": 0.0}
              for r in plan_periods_ref])

    ref_table("Care", "ProgramStages", stages_ref, {"Id": "text", "Number": "int"})
    db.table("Care", "PatientProgramStages",
             {"Id": "text", "PatientId": "text", "ProgramStageId": "text", "EstimateTimeDays": "int", "EstimateTimeMessage": "text",
              "CreatedOnUTC": "datetime*", "ModifiedOnUTC": "datetime*", "StateCode": "int", "StatusCode": "int", "TenantId": "int"},
             [{**lite(j["CreatedOnUTC"]), **{k: v for k, v in j.items() if k != "StageNumber"}} for j in T["journey"]])

    # lab tests: HbA1c typed in by hand (sometimes in mmol/mol), the rest read from the uploaded result sheet
    lab_rows = []
    for row in T["lab_tests"]:
        value = row["Hba1c"]
        if value is not None and value > 4.5 and rng.random() < 0.15:
            value = round((value - 2.152) / 0.09148, 2)                     # entered as mmol/mol
        lab_rows.append({**lite(row["LabTestDate"]), "Id": row["Id"], "PatientId": row["PatientId"], "LabTestDate": row["LabTestDate"],
                         "IsHemoglobina": row["Hba1c"] is not None, "ResultValue": None if value is None else str(value), "LabName": None})
    db.table("Care", "PatientLabTests", {"Id": "text", "PatientId": "text", "LabTestDate": "datetime*", "IsHemoglobina": "logical",
                                         "ResultValue": "text", "LabName": "text", **LITE}, lab_rows)
    db.table("Docs", "LabReport", {"Id": "text", "PatientLabTestId": "text", "Description": "text", "DocumentDate": "datetime*",
                                   "DoctorName": "text", "FileId": "text"},
             [{"Id": a["Id"], "PatientLabTestId": a["PatientLabTestId"], "Description": "Perfil metabolico", "DocumentDate": None,
               "DoctorName": None, "FileId": guid(rng)} for a in T["ai_tests"]])
    items, values = [], []

    def add_item(report_id, name, result, unit, extra=None):
        item_id = guid(rng)
        items.append({"Id": item_id, "LabReportId": report_id, "Name": name, "CreatedOnUTC": None})
        for key, value in (("result", result), ("unit", unit), (extra, "n/a")):
            if key is not None and value is not None:
                values.append({"Id": guid(rng), "LabReportItemId": item_id, "Name": key, "Value": value, "CreatedOnUTC": None})

    extras = ["Reference values", "ranges", "Missing values"]
    labels = {"Hba1c": ("Hemoglobina glicada (HbA1c)", "%"), "CholesterolTotal": ("Colesterol total", "mg/dL"),
              "HDL": ("Colesterol HDL", "mg/dL"), "Triglycerides": ("Trigliceridos", "mg/dL")}
    for n, it in enumerate(T["ai_items"]):
        for key, (label, unit) in labels.items():
            if it[key] is not None:
                number = it[key] if key == "Hba1c" else int(it[key])
                add_item(it["LabReportId"], label if n % 5 else label.upper(), str(number), unit, extras[n % 3] if n % 7 == 0 else None)
        if n % 4 == 0:                                                       # values on the sheet the report ignores
            add_item(it["LabReportId"], "Glucosa en orina", rng.choice(["Negative", "normal", "not detected"]), None)
        if n % 6 == 0:
            add_item(it["LabReportId"], "Creatinina", str(round(rng.uniform(0.6, 1.3), 2)), "mg/dL")
    db.table("Docs", "LabReportItem", {"Id": "text", "LabReportId": "text", "Name": "text", "CreatedOnUTC": "datetime"}, items)
    db.table("Docs", "LabReportValues", {"Id": "text", "LabReportItemId": "text", "Name": "text", "Value": "text", "CreatedOnUTC": "datetime"}, values)

    # diagnoses and conditions
    diabetes_ids = {"Type I": [DIABETES_TYPE_1], "Type II": [DIABETES_TYPE_2], "Gestational": [DIABETES_GESTATIONAL], "Other": DIABETES_OTHER}
    diabetes = [{**lite(), "Id": d["Id"], "PatientId": d["PatientId"], "DiabetesDiagnosisId": rng.choice(diabetes_ids[d["DiabetesDiagnosisId"]])}
                for d in T["diabetes"]]
    with_diabetes = {d["PatientId"] for d in T["diabetes"]}
    for p in T["contacts_health"]:
        if p["Id"] not in with_diabetes and rng.random() < 0.3:              # explicitly recorded as "no diabetes"
            diabetes.append({**lite(), "Id": guid(rng), "PatientId": p["Id"], "DiabetesDiagnosisId": DIABETES_NONE})
    db.table("Care", "PatientDiabetes", {"Id": "text", "PatientId": "text", "DiabetesDiagnosisId": "text", **LITE}, diabetes)
    db.table("Care", "PatientDiagnoses",
             {"Id": "text", "PatientId": "text", "DiseaseCodeICD": "text", "DiseaseId": "text", "Name": "text", "OwnerId": "text",
              "DiagnoseOnUTC": "datetime*", "Notes": "text", "CreatedOnUTC": "datetime*", "ModifiedOnUTC": "datetime*",
              "StateCode": "int", "StatusCode": "int", "TenantId": "int"},
             [{**lite(), **d, "DiseaseId": None, "Name": None, "OwnerId": None, "DiagnoseOnUTC": None, "Notes": None} for d in T["diagnoses"]])
    ref_table("Care", "Conditions", diseases_ref, {"Id": "text", "StandardName": "text"})
    condition_id = {d["StandardName"]: d["Id"] for d in diseases_ref}
    conditions = [{**lite(), "Id": d["Id"], "PatientId": d["PatientId"], "DiseaseId": condition_id[d["Hypertension"]]} for d in T["diseases"]]
    for p in rng.sample(T["contacts_health"], k=len(T["contacts_health"]) // 5):
        conditions.append({**lite(), "Id": guid(rng), "PatientId": p["Id"],
                           "DiseaseId": condition_id[rng.choice(["dyslipidemia", "hypothyroidism", "asthma", "fatty liver"])]})
    db.table("Care", "PatientConditions", {"Id": "text", "PatientId": "text", "DiseaseId": "text", **LITE}, conditions)
    habit_type = {"smokes": HABIT_SMOKES, "drinks": HABIT_DRINKS}
    habits = [{**lite(), "Id": h["Id"], "PatientId": h["PatientId"], "HealthHabitTypeId": habit_type[h["Name"]], "HasHabit": h["HasHabit"]}
              for h in T["habits"]]
    for p in rng.sample(T["contacts_health"], k=len(T["contacts_health"]) // 4):
        habits.append({**lite(), "Id": guid(rng), "PatientId": p["Id"], "HealthHabitTypeId": HABIT_OTHER, "HasHabit": rng.random() < 0.5})
    db.table("Care", "PatientHabits", {"Id": "text", "PatientId": "text", "HealthHabitTypeId": "text", "HasHabit": "logical", **LITE}, habits)

    # devices and self-tracking
    ref_table("Care", "DeviceType", device_types, {"Id": "text", "ShortName": "text"})
    db.table("Care", "PatientDevice", {"Id": "text", "PatientId": "text", "DeviceTypeId": "text", "SerialNumber": "text", **LITE},
             [{**lite(), "Id": d["Id"], "PatientId": d["PatientId"], "DeviceTypeId": d["DeviceTypeId"],
               "SerialNumber": f"SN{rng.randint(100000, 999999)}"} for d in T["devices"]])
    readings = []
    for i, m in enumerate(T["measures"]):
        readings.append({**m, "StatusCode": 0, "TenantId": 1})
        if i % 60 == 0:                                                      # a reading the member deleted
            readings.append({**m, "Id": guid(rng), "StatusCode": 1, "TenantId": 1})
    db.table("Care", "DeviceReadings", {"Id": "text", "PatientDeviceId": "text", "MeasureDate": "datetime*", "Measure": "number",
                                        "StatusCode": "int", "TenantId": "int"}, readings)
    db.table("Care", "PatientWeights", {"Id": "text", "PatientId": "text", "WeightOnUTC": "datetime*", "Weight": "number",
                                        "Impedance": "number", "Source": "text", "StatusCode": "int", "TenantId": "int"},
             [{**w, "Source": "app", "StatusCode": 0, "TenantId": 1} for w in T["weights"]])
    db.table("Care", "PatientBloodPressure", {"Id": "text", "PatientId": "text", "BloodPressureOnUTC": "datetime*", "Diastolic": "number",
                                              "Systolic": "number", "Pulse": "int", "StatusCode": "int", "TenantId": "int"},
             [{**b, "Pulse": rng.randint(56, 98), "StatusCode": 0, "TenantId": 1} for b in T["pressures"]])
    meals = []
    for i, f in enumerate(T["foods"]):
        meals.append({**f, "MealType": ("breakfast", "lunch", "dinner", "snack")[i % 4], "StatusCode": 0, "TenantId": 1})
        if i % 40 == 0:
            meals.append({**f, "Id": guid(rng), "MealType": "snack", "StatusCode": 1, "TenantId": 1})
    db.table("Care", "PatientMeals", {"Id": "text", "PatientId": "text", "FoodDate": "datetime*", "MealType": "text", "TotalCalories": "number",
                                      "Carbohydrate": "number", "Fat": "number", "Fiber": "number", "Protein": "number",
                                      "StatusCode": "int", "TenantId": "int"}, meals)
    ref_table("Care", "Moods", moods_ref, {"Id": "text", "Name": "text"})
    mood_id = {m["Name"]: m["Id"] for m in moods_ref}
    db.table("Care", "PatientMoods", {"Id": "text", "CreatedOnUTC": "datetime*", "PatientId": "text", "MoodId": "text", "Notes": "text",
                                      "StatusCode": "int", "TenantId": "int"},
             [{"Id": m["Id"], "CreatedOnUTC": m["CreatedOnUTC"], "PatientId": m["PatientId"], "MoodId": mood_id[m["Mood"]], "Notes": None,
               "StatusCode": 0, "TenantId": 1} for m in T["moods"]])
    steps = []
    for s in T["steps"]:                                                     # days without a record are filled in by the report query
        if not s["Steps"]:
            continue
        if s["Steps"] > 4000 and rng.random() < 0.15:                        # two syncs on the same day
            first = float(int(s["Steps"] * rng.uniform(0.3, 0.7)))
            steps.append({"Id": guid(rng), "PatientId": s["PatientId"], "ActivityDate": s["ActivityDate"], "Steps": first, "Source": "watch", "TenantId": 1})
            steps.append({"Id": guid(rng), "PatientId": s["PatientId"], "ActivityDate": s["ActivityDate"], "Steps": s["Steps"] - first, "Source": "phone", "TenantId": 1})
        else:
            steps.append({"Id": guid(rng), "PatientId": s["PatientId"], "ActivityDate": s["ActivityDate"], "Steps": s["Steps"], "Source": "phone", "TenantId": 1})
    db.table("Care", "PatientActivities", {"Id": "text", "PatientId": "text", "ActivityDate": "datetime*", "Steps": "number",
                                           "Source": "text", "TenantId": "int"}, steps)

    # appointments and messages
    db.table("Care", "PatientTasks", {"Id": "text", "PatientId": "text", "StartsOnUTC": "datetime*", "DueOnUTC": "datetime*", "TaskType": "int",
                                      "StatusCode": "int", "Subject": "text", "StateCode": "int", "TenantId": "int"},
             [{**k, "Subject": None, "StateCode": 0, "TenantId": 1} for k in T["tasks"]])
    db.table("Care", "PatientTaskParticipants", {"Id": "text", "PatientTaskId": "text", "PatientId": "text", "IsOrganizer": "logical", "TenantId": "int"},
             [{"Id": p["Id"], "PatientTaskId": p["PatientTaskId"], "PatientId": p["PatientId"], "IsOrganizer": False, "TenantId": 1}
              for p in T["task_participants"]])
    messages = []
    for h in T["helpdesks"]:
        messages.append({**h, "AssignedToUserId": None, "Channel": "app", "TenantId": 1})
        if rng.random() < 0.35:                                              # the reply from the care team
            messages.append({"Id": guid(rng), "MessageOnUTC": h["MessageOnUTC"], "PatientId": h["PatientId"],
                             "AssignedToUserId": staff_users[rng.choice(STAFF[:6])], "Channel": "app", "TenantId": 1})
    db.table("Care", "PatientMessages", {"Id": "text", "MessageOnUTC": "datetime*", "PatientId": "text", "AssignedToUserId": "text",
                                         "Channel": "text", "TenantId": "int"}, messages)

    # a small maintained list (a spreadsheet in the real setup): who may see which company
    db.table("Lists", "AccessCompanies", {"Company": "text", "Email": "text", "Language": "text"},
             [{**r, "Language": None if r["Language"] == "en" else r["Language"]} for r in rls] + [{"Company": None, "Email": None, "Language": None}])
    db.write_schema()

    active = sum(1 for p in T["plan_periods"] if p["StatusCode"] == 1 and p["DueOnUTC"].date() >= ANCHOR)
    print(f"  members={len(T['crm'])} active plans today={active} logged in={sum(1 for u in T['users'] if u['LastLoginOnUTC'])}")


if __name__ == "__main__":
    main()

"""Synthetic data for the public-health diabetes screening report.

A fictional health authority ("MEDISUR") screens adults for diabetes:
registration -> lab order -> lab test -> diagnosis -> diabetes programme.
All people, centres, results and identifiers are invented.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from common import (ANCHOR, FIRST_NAMES_F, FIRST_NAMES_M, LAST_NAMES, RawDatabase, at, clamp, guid, make_rng,
                    rand_time, weighted)

FOLDER = "screening-statistics"
PROGRAMME_START = date(2026, 3, 2)
N_PATIENTS = 5200
ORG = "MEDISUR"
TEST_COMPANY_ID = "7C1E5A90-3B62-4D1F-9A47-2E8D6F0B3C15"   # excluded by a report filter

NETWORKS = {
    "Red Norte": ["C.S. Los Almendros", "C.S. Mirador Alto", "C.S. Puente Viejo", "Hospital Santa Aurelia", "C.S. La Colina"],
    "Red Sur": ["C.S. Valle Claro", "C.S. Las Dunas", "Hospital San Telmo", "C.S. El Faro"],
    "Red Este": ["C.S. Tres Cerros", "C.S. Rio Manso", "C.S. Campo Verde", "Hospital del Oriente"],
    "Red Oeste": ["C.S. Bahia Serena", "C.S. Los Pinares", "C.S. Nueva Aurora", "Hospital Costa Azul", "C.S. El Molino"],
}
ROLES = ["Paciente", "Doctor", "Enfermero", "Lab", "Case Tracking", "Tester", "Admin"]
ICD = {
    "5A11": "Diabetes mellitus tipo 2",
    "5A10": "Diabetes mellitus tipo 1",
    "5A40": "Hiperglucemia intermedia",
    "BA00": "Hipertension esencial",
    "5C80": "Hiperlipoproteinemia",
    "5B81": "Obesidad",
    "5C90": "Sindrome metabolico",
    "QE13": "Uso de tabaco",
}
LAB_ITEMS = ["cholesterol_total", "cholesterol_hdl", "glucose", "cholesterol_ldl", "triglycerides", "alt",
             "creatinine", "alkaline_phosphatase", "bilirubin_direct", "ast", "bilirubin_total", "vldl"]
LAB_UNITS = {"alt": "U/L", "ast": "U/L", "alkaline_phosphatase": "U/L", "creatinine": "mg/dL",
             "bilirubin_direct": "mg/dL", "bilirubin_total": "mg/dL"}


def registration_dates(rng, n):
    """Weekly intake that ramps up, stays busy, and is still running this week."""
    days = (ANCHOR - PROGRAMME_START).days
    weights = []
    for d in range(days + 1):
        day = PROGRAMME_START + timedelta(days=d)
        ramp = min(1.0, 0.15 + d / 90)
        season = 1.0 + 0.25 * ((d // 30) % 3 == 1)
        weekday = 0.25 if day.weekday() >= 5 else 1.0
        weights.append(ramp * season * weekday)
    picks = rng.choices(range(days + 1), weights=weights, k=n)
    return sorted(PROGRAMME_START + timedelta(days=p) for p in picks)


def lab_values(rng, gender, hba1c):
    total = int(clamp(rng.gauss(198, 36), 110, 330))
    hdl = int(clamp(rng.gauss(44 if gender == "Masculino" else 53, 11), 22, 98))
    trig = int(clamp(rng.lognormvariate(4.95, 0.42), 45, 620))
    vldl = int(round(trig / 5))
    ldl = int(clamp(total - hdl - vldl, 35, 240))
    fasting = int(clamp((28.7 * hba1c - 46.7) * 0.86 + rng.gauss(0, 9), 58, 340))
    values = {
        "cholesterol_total": total, "cholesterol_hdl": hdl, "glucose": fasting, "cholesterol_ldl": ldl,
        "triglycerides": trig, "alt": round(clamp(rng.lognormvariate(3.2, 0.45), 6, 190), 1),
        "creatinine": round(clamp(rng.gauss(0.88, 0.21), 0.4, 2.6), 2),
        "alkaline_phosphatase": int(clamp(rng.gauss(86, 26), 30, 240)),
        "bilirubin_direct": round(clamp(rng.gauss(0.19, 0.09), 0.03, 0.9), 2),
        "ast": int(clamp(rng.lognormvariate(3.15, 0.38), 8, 160)),
        "bilirubin_total": round(clamp(rng.gauss(0.68, 0.27), 0.15, 2.4), 2), "vldl": vldl,
    }
    for key in values:                      # a result sheet is not always complete
        if rng.random() < 0.07:
            values[key] = None
    return values


# Fixed identifiers of the fictional source system that the report queries filter on.
LOGIN_ACTIVITY_TYPE = "00000000-0000-0000-0000-000000000000"
LAB_ORDER_PRESCRIPTION_TYPE = "3F9A6C21-8D47-4E15-B2A0-7C5E1D9F4B63"
TELECONSULT_LOG_TYPE = "9D2B7E40-1C63-4A8F-95D1-0E6F3A7B2C84"
TENANT = 1


def lite(created):
    """Bookkeeping columns every source table carries."""
    return {"CreatedOnUTC": created, "ModifiedOnUTC": created, "StateCode": 0, "StatusCode": 0, "TenantId": TENANT}


LITE = {"CreatedOnUTC": "datetime*", "ModifiedOnUTC": "datetime*", "StateCode": "int", "StatusCode": "int", "TenantId": "int"}


def write_raw(rng, g):
    """Write everything in the shape of the source database (before any Power Query step)."""
    db = RawDatabase(FOLDER)
    now = at(ANCHOR, 12, 0)
    setup = at(PROGRAMME_START - timedelta(days=120), 10, 0)
    persons, doctors = list(g["persons"]), g["doctors"]

    # --- companies: the screening organisation plus two unrelated tenants the report must filter out
    companies = [dict(c) for c in g["companies"]]
    outside = []
    for name in ("Medora Test", "TecnoAndes"):
        cid = guid(rng)
        companies.append({"Id": cid, "ParentCompanyId": None, "Name": name})
        outside.append(cid)
    db.table("Core", "Companies",
             {"Id": "text", "ParentCompanyId": "text", "Name": "text", "ShortName": "text", "UseMedoraDoctors": "logical", **LITE},
             [{**c, "ShortName": c["Name"], "UseMedoraDoctors": c["Name"] == ORG, **lite(setup)} for c in companies])

    # --- people that do not belong to the screening organisation (dropped by the inner joins)
    for i in range(24):
        gender = rng.choice(["Femenina", "Masculino"])
        reg = PROGRAMME_START + timedelta(days=rng.randint(0, 200))
        persons.append({
            "Id": guid(rng), "PersonId": guid(rng), "UserId": guid(rng),
            "CompanyId": rng.choice(outside) if i % 4 else None, "Height": str(rng.randint(150, 190)),
            "Weight": str(rng.randint(55, 105)), "Gender": gender, "LastLoginOnUTC": rand_time(rng, reg, 8, 20),
            "Email": f"outside.user{i + 1}@example.com", "Age": rng.randint(22, 64), "Role": "Paciente",
            "GovId": str(90_000_000 + i), "MedisurEnrollmentCheckedOnUTC": None, "MedisurEnrollmentStatus": None,
            "_registered": reg, "_first": rng.choice(FIRST_NAMES_F if gender == "Femenina" else FIRST_NAMES_M),
            "_last": rng.choice(LAST_NAMES), "_outside": True})

    # --- contacts, users, roles
    activity_levels = [guid(rng) for _ in range(4)]
    crm, users, health, user_roles = [], [], [], []
    role_id = {r["Name"]: r["Id"] for r in g["roles"]}
    for p in persons:
        created = rand_time(rng, p["_registered"], 8, 19)
        age = p["Age"]
        month = rng.randint(1, 11)
        birth = date(ANCHOR.year - age, month, rng.randint(1, 28))
        gov = p["GovId"]
        crm.append({"Id": p["PersonId"], "FirstName": p["_first"], "PaternalLastName": p["_last"],
                    "Name": f'{p["_first"]} {p["_last"]}', "Birthdate": birth, "PrimaryEmailAddress": p["Email"],
                    "GovernmentId": f"{gov[:2]}.{gov[2:5]}.{gov[5:]}" if rng.random() < 0.4 else gov,
                    "CompanyId": p["CompanyId"], "AcceptedTermsAndConditions": True,
                    "AllowMarketingEmails": rng.random() < 0.3, **lite(created)})
        users.append({"Id": p["UserId"], "PersonId": p["PersonId"], "LastLoginOnUTC": p["LastLoginOnUTC"],
                      "IsActive": True, "LanguageCode": "es", **lite(created)})
        health.append({"Id": p["Id"], "PersonId": p["PersonId"],
                       "Waist": str(rng.randint(68, 128)) if rng.random() < 0.5 else None,
                       "Height": p["Height"], "Weight": p["Weight"],
                       "Gender": {"Femenina": 1, "Masculino": 2}.get(p["Gender"]),
                       "ActivityLevelId": rng.choice(activity_levels), "Insurance": "SIS" if rng.random() < 0.8 else None,
                       "MedisurEnrollmentCheckedOnUTC": p["MedisurEnrollmentCheckedOnUTC"],
                       "MedisurEnrollmentStatus": p["MedisurEnrollmentStatus"],
                       "MedisurSucursalId": rng.randint(101, 140), **lite(created)})
        names = {"Tester": ["Paciente", "Tester"], "Doctor": ["Doctor"] + (["Admin"] if rng.random() < 0.2 else [])}.get(p["Role"], [p["Role"]])
        for name in names:
            user_roles.append({"Id": guid(rng), "UserId": p["UserId"], "RoleId": role_id[name], **lite(created)})
    db.table("Directory", "Persons",
             {"Id": "text", "FirstName": "text", "PaternalLastName": "text", "Name": "text", "Birthdate": "date",
              "PrimaryEmailAddress": "text", "GovernmentId": "text", "CompanyId": "text",
              "AcceptedTermsAndConditions": "logical", "AllowMarketingEmails": "logical", **LITE}, crm)
    db.table("Core", "Users", {"Id": "text", "PersonId": "text", "LastLoginOnUTC": "datetime*", "IsActive": "logical",
                                 "LanguageCode": "text", **LITE}, users)
    db.table("Core", "Roles", {"Id": "text", "Name": "text", "Description": "text", **LITE},
             [{**r, "Description": f'{r["Name"]} role', **lite(setup)} for r in g["roles"]])
    db.table("Core", "UserRoles", {"Id": "text", "UserId": "text", "RoleId": "text", **LITE}, user_roles)
    db.table("Care", "Patients",
             {"Id": "text", "PersonId": "text", "Waist": "text", "Height": "text", "Weight": "text", "Gender": "int",
              "ActivityLevelId": "text", "Insurance": "text", "MedisurEnrollmentCheckedOnUTC": "datetime*",
              "MedisurEnrollmentStatus": "int", "MedisurSucursalId": "int", **LITE}, health)

    # --- app activity: logins plus other event types the report ignores
    other_types = [guid(rng) for _ in range(3)]
    activities = []
    for a in g["logins"]:
        activities.append({**a, "EventTypeId": LOGIN_ACTIVITY_TYPE, "DeviceInfo": rng.choice(["android", "ios"])})
        if rng.random() < 0.25:
            activities.append({"Id": guid(rng), "UserId": a["UserId"], "CreatedOnUTC": a["CreatedOnUTC"] + timedelta(minutes=rng.randint(1, 30)),
                               "EventTypeId": rng.choice(other_types), "DeviceInfo": rng.choice(["android", "ios"])})
    for p in persons[-24:]:
        activities.append({"Id": guid(rng), "UserId": p["UserId"], "CreatedOnUTC": p["LastLoginOnUTC"],
                           "EventTypeId": LOGIN_ACTIVITY_TYPE, "DeviceInfo": "android"})
    activities.sort(key=lambda r: r["CreatedOnUTC"])
    db.table("Core", "UserEvents", {"Id": "text", "UserId": "text", "EventTypeId": "text", "CreatedOnUTC": "datetime*",
                                          "DeviceInfo": "text", "StateCode": "int", "StatusCode": "int", "TenantId": "int"},
             [{**a, "StateCode": 0, "StatusCode": 0, "TenantId": TENANT} for a in activities])

    # --- devices and glucose readings
    type_id = {d["Name"]: d["Id"] for d in g["device_types"]}
    db.table("Care", "DeviceType",
             {"Id": "text", "Name": "text", "ShortName": "text", "CreatedById": "text", "CreatedOnUTC": "datetime*",
              "ModifiedById": "text", "ModifiedOnUTC": "datetime*", "OwnerId": "text", "AssignedOnUTC": "datetime*",
              "CreatedOnDateTimeOffset": "number", "ModifiedOnDateTimeOffset": "number", "AssignedOnDateTimeOffset": "number",
              "StateCode": "int", "StatusCode": "int", "NameDeviceType": "text", "DescriptionDeviceType": "text"}, g["device_types"])
    db.table("Care", "PatientDevice", {"Id": "text", "PatientId": "text", "DeviceTypeId": "text", "SerialNumber": "text", **LITE},
             [{"Id": d["Id"], "PatientId": d["PatientId"], "DeviceTypeId": type_id[d["Device"]],
               "SerialNumber": f"SN{rng.randint(100000, 999999)}", **lite(setup)} for d in g["devices"]])

    # --- lifestyle records
    foods = []
    for f in g["foods"]:
        row = {**f, "TotalCalories": float(f["Calories"]), "MealType": rng.choice(["breakfast", "lunch", "dinner", "snack"]),
               "ModifiedOnUTC": f["CreatedOnUTC"], "StateCode": 0, "StatusCode": 0, "TenantId": TENANT}
        foods.append(row)
        if rng.random() < 0.03:                      # an entry the patient deleted afterwards
            foods.append({**row, "Id": guid(rng), "StateCode": 1, "StatusCode": 1})
    db.table("Care", "PatientMeals",
             {"Id": "text", "PatientId": "text", "CreatedOnUTC": "datetime*", "FoodDate": "datetime*", "MealType": "text",
              "TotalCalories": "number", "Carbohydrate": "number", "Fat": "number", "Fiber": "number", "Protein": "number",
              "ModifiedOnUTC": "datetime*", "StateCode": "int", "StatusCode": "int", "TenantId": "int"}, foods)
    db.table("Care", "PatientWeights", {"Id": "text", "PatientId": "text", "WeightOnUTC": "datetime*", "Weight": "number",
                                                "Impedance": "number", **LITE},
             [{**w, "Impedance": None, **lite(w["WeightOnUTC"])} for w in g["weights"]])

    # --- diagnoses (ICD-11); tobacco use is recorded as a diagnosis but is not part of the screening report
    disease_id = {code: guid(rng) for code in ICD}
    diagnoses = [dict(d) for d in g["diagnoses"]]
    for d in rng.sample(diagnoses, k=len(diagnoses) // 25):
        diagnoses.append({"Id": guid(rng), "PatientId": d["PatientId"], "OwnerId": d["OwnerId"],
                          "DiagnoseOnUTC": d["DiagnoseOnUTC"], "DiseaseCodeICD": "QE13", "StatusCode": 0,
                          "Name": ICD["QE13"], "ModifiedOnUTC": d["ModifiedOnUTC"]})
    db.table("Care", "PatientDiagnoses",
             {"Id": "text", "PatientId": "text", "DiseaseCodeICD": "text", "DiseaseId": "text", "Name": "text", "OwnerId": "text",
              "DiagnoseOnUTC": "datetime*", "Notes": "text", "CreatedOnUTC": "datetime*", "ModifiedOnUTC": "datetime*",
              "StateCode": "int", "StatusCode": "int", "TenantId": "int"},
             [{**d, "DiseaseId": disease_id[d["DiseaseCodeICD"]], "Notes": None, "CreatedOnUTC": d["DiagnoseOnUTC"],
               "StateCode": 0, "TenantId": TENANT} for d in diagnoses])

    # --- messages: patient messages are unassigned, staff replies carry the assignee
    helpdesks = []
    for h in g["helpdesks"]:
        helpdesks.append({**h, "AssignedToUserId": None, "Channel": "app", **lite(h["MessageOnUTC"])})
        if rng.random() < 0.3:
            reply = h["MessageOnUTC"] + timedelta(minutes=rng.randint(5, 600))
            helpdesks.append({"Id": guid(rng), "PatientId": h["PatientId"], "MessageOnUTC": reply,
                              "AssignedToUserId": rng.choice(doctors)["UserId"], "Channel": "app", **lite(reply)})
    db.table("Care", "PatientMessages", {"Id": "text", "PatientId": "text", "MessageOnUTC": "datetime*",
                                                  "AssignedToUserId": "text", "Channel": "text", **LITE}, helpdesks)

    # --- programme stages
    stage_id = {s["Stage"]: s["Id"] for s in g["stages"]}
    db.table("Care", "ProgramStages", {"Id": "text", "Name": "text", "ShortName": "text", "Description": "text", **LITE},
             [{"Id": s["Id"], "Name": f'Etapa {s["Stage"]}', "ShortName": f'E{s["Stage"]}', "Description": None, **lite(setup)}
              for s in g["stages"]])
    db.table("Care", "PatientProgramStages",
             {"Id": "text", "PatientId": "text", "ProgramStageId": "text", "ProgramTaskType": "int", "Name": "text",
              "ShortName": "text", "CreatedOnUTC": "datetime*", "ModifiedOnUTC": "datetime*", "StateCode": "int",
              "StatusCode": "int", "TenantId": "int"},
             [{"Id": j["Id"], "PatientId": j["PatientId"], "ProgramStageId": stage_id[j["Stage"]], "ProgramTaskType": 1,
               "Name": j["Name"], "ShortName": None, **lite(j["CreatedOnUTC"])} for j in g["journey"]])

    # --- lab tests: HbA1c typed in by staff, the other values read from the uploaded result sheet
    ai_by_test = {a["PatientLabTestId"]: a for a in g["ai_tests"]}
    lab_rows = []
    for t in g["lab_tests"]:
        row = {"Id": t["Id"], "PatientId": t["PatientId"], "LabTestDate": t["LabTestDate"],
               "ResultValue": t["Hba1c"], "LabName": None, **lite(t["LabTestDate"])}
        if t["Id"] in ai_by_test and t["Hba1c"] is not None and rng.random() < 0.3:
            # two records on the same day: the manual HbA1c entry and the uploaded sheet (merged again in Power Query)
            manual = {**row, "Id": guid(rng), "LabTestDate": t["LabTestDate"] - timedelta(minutes=rng.randint(10, 90))}
            manual.update(lite(manual["LabTestDate"]))
            lab_rows.append(manual)
            row["ResultValue"] = None
        lab_rows.append(row)
    db.table("Care", "PatientLabTests", {"Id": "text", "PatientId": "text", "LabTestDate": "datetime*",
                                                 "ResultValue": "number", "LabName": "text", **LITE}, lab_rows)
    test_date = {t["Id"]: t["LabTestDate"] for t in g["lab_tests"]}
    db.table("Docs", "LabReport",
             {"Id": "text", "PatientLabTestId": "text", "Description": "text", "DocumentDate": "datetime*",
              "LabTestTypeId": "text", "DoctorName": "text", "UploadDate": "datetime*", "FileId": "text"},
             [{"Id": a["Id"], "PatientLabTestId": a["PatientLabTestId"], "Description": "Perfil metabolico",
               "DocumentDate": test_date[a["PatientLabTestId"]], "LabTestTypeId": None, "DoctorName": None,
               "UploadDate": test_date[a["PatientLabTestId"]], "FileId": guid(rng)} for a in g["ai_tests"]])
    variants = {"alt": "ALT", "bilirubin_total": "Bilirubin_total", "cholesterol_hdl": "Cholesterol_hdl",
                "cholesterol_total": "Cholesterol_total", "glucose": "Glucose", "triglycerides": "Triglycerides"}
    items, params = [], []
    unit_of = {p["LabReportItemId"]: p["Unit"] for p in g["ai_params"]}

    def add_item(lab_test_id, name, result, unit, reference=None):
        item_id = guid(rng)
        items.append({"Id": item_id, "LabReportId": lab_test_id, "Name": name, "CreatedOnUTC": None})
        for key, value in (("result", result), ("Unit", unit), ("Reference values", reference)):
            if value is not None:
                params.append({"Id": guid(rng), "LabReportItemId": item_id, "Name": key, "Value": value, "CreatedOnUTC": None})

    seen_tests = set()
    for it in g["ai_items"]:
        name = variants[it["Name"]] if it["Name"] in variants and rng.random() < 0.2 else it["Name"]
        add_item(it["LabReportId"], name, it["Result"], unit_of[it["Id"]], "70-100" if it["Name"] == "glucose" else None)
        if it["LabReportId"] not in seen_tests:
            seen_tests.add(it["LabReportId"])
            if rng.random() < 0.3:                   # values on the sheet that the report does not use
                add_item(it["LabReportId"], "hemoglobin", str(round(rng.uniform(11.5, 16.5), 1)), "g/dL")
    db.table("Docs", "LabReportItem", {"Id": "text", "LabReportId": "text", "Name": "text", "CreatedOnUTC": "datetime"}, items)
    db.table("Docs", "LabReportValues", {"Id": "text", "LabReportItemId": "text", "Name": "text", "Value": "text",
                                         "CreatedOnUTC": "datetime"}, params)

    # --- clinical log, plans, lab orders, appointments
    logs = []
    for entry in g["logs"]:
        logs.append({**entry, "Name": "Bitácora", "PatientLogTypeId": TELECONSULT_LOG_TYPE, **lite(entry["CreatedOnUTC"])})
        if rng.random() < 0.4:
            logs.append({"Id": guid(rng), "PatientId": entry["PatientId"], "Name": "Nota interna",
                         "PatientLogTypeId": guid(rng), **lite(entry["CreatedOnUTC"])})
    db.table("Care", "PatientLogs", {"Id": "text", "PatientId": "text", "Name": "text", "PatientLogTypeId": "text", **LITE}, logs)
    db.table("Care", "Plans", {"Id": "text", "Name": "text", "ShortName": "text", "Description": "text", **LITE},
             [{**p, "ShortName": None, "Description": None, **lite(setup)} for p in g["plans"]])
    db.table("Care", "PlanTerms", {"Id": "text", "TermId": "text", "PlanId": "text", "DurationMonths": "int", "Price": "number", **LITE},
             [{"Id": r["Id"], "TermId": r["TermId"], "PlanId": r["PlanId"], "DurationMonths": r["_months"], "Price": 0.0,
               **lite(setup)} for r in g["plan_periods_ref"]])
    db.table("Care", "PatientPlanTerms",
             {"Id": "text", "PatientId": "text", "PlanTermId": "text", "DueOnUTC": "datetime*", "StartsOnUTC": "datetime*",
              "TotalAmount": "number", "MonthAmount": "number", "Name": "text", "CreatedOnUTC": "datetime*",
              "ModifiedOnUTC": "datetime*", "StateCode": "int", "StatusCode": "int", "TenantId": "int"},
             [{**pp, "TotalAmount": 0.0, "MonthAmount": 0.0, "Name": "Enrollment service", "CreatedOnUTC": pp["StartsOnUTC"],
               "ModifiedOnUTC": pp["StartsOnUTC"], "TenantId": TENANT} for pp in g["plan_periods"]])
    prescriptions = []
    for n, pr in enumerate(g["prescriptions"], start=1):
        notes = pr["Notes"] if rng.random() < 0.97 else "Orden de laboratorio particular"
        prescriptions.append({**pr, "Notes": notes, "PrescriptionType": LAB_ORDER_PRESCRIPTION_TYPE if n % 9 else LAB_ORDER_PRESCRIPTION_TYPE.lower(),
                              "PrescriptionNumber": f"RX-{n:06d}", "TreatmentDurationDays": None, **lite(pr["PrescribedOnUTC"])})
        if rng.random() < 0.08:                      # medication prescriptions are a different type
            prescriptions.append({"Id": guid(rng), "PatientId": pr["PatientId"], "PrescribedOnUTC": pr["PrescribedOnUTC"],
                                  "Notes": "Metformina 850 mg", "PrescriptionType": guid(rng), "PrescriptionNumber": f"RX-M{n:05d}",
                                  "TreatmentDurationDays": 30, **lite(pr["PrescribedOnUTC"])})
    db.table("Care", "PatientPrescriptions",
             {"Id": "text", "PatientId": "text", "PrescribedOnUTC": "datetime*", "PrescriptionType": "text",
              "PrescriptionNumber": "text", "Notes": "text", "TreatmentDurationDays": "int", **LITE}, prescriptions)
    db.table("Care", "PatientTasks", {"Id": "text", "PatientId": "text", "StartsOnUTC": "datetime*", "DueOnUTC": "datetime*",
                                              "TaskType": "int", "DurationMinutes": "int", **LITE},
             [{**task, "DueOnUTC": task["StartsOnUTC"] + timedelta(minutes=30), "DurationMinutes": 30, **lite(task["StartsOnUTC"])}
              for task in g["tasks"]])

    # --- a small maintained list (a spreadsheet in the real setup): laboratory staff with dashboard access
    lab_people = []
    centre_name = {c[0]: c[1] for c in g["centres"]}
    for i, s in enumerate(g["staff"]["Lab"], start=1):
        lab_people.append({"No": i, "EESS": centre_name[s["CompanyId"]], "Name": f'{s["_first"]} {s["_last"]}',
                           "Ocupation": "Tecnólogo médico", "Email": s["Email"], "Dashboard account": "active"})
    for i in range(len(lab_people) + 1, len(lab_people) + 5):
        lab_people.append({"No": i, "EESS": rng.choice(list(centre_name.values())), "Name": f"{rng.choice(FIRST_NAMES_F)} {rng.choice(LAST_NAMES)}",
                           "Ocupation": "Tecnólogo médico", "Email": f"lab.pending{i}@example.com", "Dashboard account": "pending"})
    db.table("Lists", "LaboratoryPersonnel", {"No": "int", "EESS": "text", "Name": "text", "Ocupation": "text", "Email": "text",
                                              "Dashboard account": "text"}, lab_people)
    db.write_schema()



def main():
    rng = make_rng(20262)
    print("Screening statistics")
    now = at(ANCHOR, 12, 0)

    # ---------------------------------------------------------------- companies
    companies, centres = [], []
    root_id = guid(rng)
    companies.append({"Id": root_id, "ParentCompanyId": None, "Name": ORG, "FullPath": ORG, "Level1": ORG, "Level2": "---", "Level3": "---"})
    for network, names in NETWORKS.items():
        net_id = guid(rng)
        companies.append({"Id": net_id, "ParentCompanyId": root_id, "Name": network, "FullPath": f"{ORG}|{network}",
                          "Level1": ORG, "Level2": network, "Level3": "---"})
        for name in names:
            cid = guid(rng)
            companies.append({"Id": cid, "ParentCompanyId": net_id, "Name": name, "FullPath": f"{ORG}|{network}|{name}",
                              "Level1": ORG, "Level2": network, "Level3": name})
            centres.append((cid, name, network))
    companies.append({"Id": TEST_COMPANY_ID, "ParentCompanyId": root_id, "Name": "Centro de Pruebas", "FullPath": f"{ORG}|Centro de Pruebas",
                      "Level1": ORG, "Level2": "Centro de Pruebas", "Level3": "---"})
    centre_weights = [rng.uniform(0.5, 2.2) for _ in centres]

    # ---------------------------------------------------------------- reference tables
    roles = [{"Id": guid(rng), "Name": r} for r in ROLES]
    plans = [{"Id": guid(rng), "Name": n} for n in [f"Plan {ORG} Diabetes", f"Plan {ORG} Prevention", f"Plan {ORG} Asynchronous Diabetes"]]
    plan_periods_ref = []
    for p in plans:
        method = "async" if "asynchronous" in p["Name"].lower() else "sync"
        for period in ("6 months", "12 months"):
            plan_periods_ref.append({"Id": guid(rng), "TermId": guid(rng), "PlanId": p["Id"], "PlanName": p["Name"],
                                     "PlanMethod": method, "PlanType": "Medisur", "_months": 6 if period.startswith("6") else 12})
    stages = [{"Id": guid(rng), "Stage": str(i)} for i in range(1, 8)]
    system_user = guid(rng)
    device_types = []
    for name, short, descr in [("Glucometer gluGo", "gluGo", "Connected glucometer"),
                               ("Glucose manual entry", "Glucose Manual", "Manual glucose entry"),
                               ("Continuous sensor", "freeStyle", "Continuous glucose sensor"),
                               ("Smart scale", "Scale", "Connected scale")]:
        created = at(PROGRAMME_START - timedelta(days=120), 10, 0)
        device_types.append({"Id": guid(rng), "Name": name, "ShortName": short, "CreatedById": system_user,
                             "CreatedOnUTC": created, "ModifiedById": system_user, "ModifiedOnUTC": created,
                             "OwnerId": system_user, "AssignedOnUTC": created, "CreatedOnDateTimeOffset": 0.0,
                             "ModifiedOnDateTimeOffset": 0.0, "AssignedOnDateTimeOffset": 0.0, "StateCode": 0,
                             "StatusCode": 0, "NameDeviceType": name, "DescriptionDeviceType": descr})

    # ---------------------------------------------------------------- people
    persons = []          # Patients rows
    crm, users, user_roles = [], [], []
    used_emails, used_gov = set(), set()

    def new_person(role, company_id, registered: date | None, web_only=False, gender=None, age=None):
        gender = gender or weighted(rng, {"Femenina": 57, "Masculino": 41, "No especificado": 2})
        first = rng.choice(FIRST_NAMES_M if gender == "Masculino" else FIRST_NAMES_F)
        last = rng.choice(LAST_NAMES)
        while True:
            gov = str(rng.randint(10_000_000, 79_999_999))
            if gov not in used_gov:
                used_gov.add(gov)
                break
        if web_only:
            email = f"nomail{gov}@medisur.example"
        else:
            while True:
                email = f"{first}.{last}{rng.randint(1, 9999)}@example.com".lower()
                if email not in used_emails:
                    break
        used_emails.add(email)
        age = age if age is not None else int(clamp(rng.gauss(51, 15), 18, 88))
        is_m = gender == "Masculino"
        height = int(clamp(rng.gauss(171 if is_m else 158, 7), 140, 198))
        bmi = clamp(rng.gauss(29.0, 5.0), 17.5, 47)
        weight = round(bmi * (height / 100) ** 2, 1)
        p = {
            "Id": guid(rng), "PersonId": guid(rng), "UserId": guid(rng), "CompanyId": company_id,
            "Height": str(height) if rng.random() > 0.04 else None,
            "Weight": str(weight) if rng.random() > 0.04 else None,
            "Gender": gender, "LastLoginOnUTC": None, "Email": email, "Age": age, "Plan": None, "Role": role,
            "GovId": gov, "MedisurEnrollmentCheckedOnUTC": None, "MedisurEnrollmentStatus": None,
            "_registered": registered, "_web": web_only, "_weight": weight, "_first": first, "_last": last,
        }
        persons.append(p)
        return p

    # staff
    staff = {"Doctor": [], "Enfermero": [], "Lab": [], "Case Tracking": [], "Tester": []}
    for role, count in [("Doctor", 16), ("Enfermero", 11), ("Lab", 14), ("Case Tracking", 3)]:
        for _ in range(count):
            cid = rng.choice(centres)[0]
            staff[role].append(new_person(role, cid, PROGRAMME_START - timedelta(days=rng.randint(5, 40)),
                                          age=rng.randint(27, 61)))
    for _ in range(5):
        staff["Tester"].append(new_person("Tester", TEST_COMPANY_ID, PROGRAMME_START - timedelta(days=30), age=rng.randint(25, 45)))

    # patients
    patients = []
    for reg in registration_dates(rng, N_PATIENTS):
        cid = rng.choices(centres, weights=centre_weights, k=1)[0][0]
        patients.append(new_person("Paciente", cid, reg, web_only=rng.random() < 0.36))
    for _ in range(6):                       # a few patients of the excluded test centre
        patients.append(new_person("Paciente", TEST_COMPANY_ID, PROGRAMME_START + timedelta(days=rng.randint(0, 200))))

    # ---------------------------------------------------------------- per patient journey
    logins, prescriptions, lab_tests, diagnoses = [], [], [], []
    ai_tests, ai_items, ai_params = [], [], []
    plan_periods, journey, tasks, helpdesks, logs = [], [], [], [], []
    weights, foods, pressures, devices, measures = [], [], [], [], []
    doctors = staff["Doctor"]

    def add_lab_test(p, when: datetime, hba1c):
        values = lab_values(rng, p["Gender"], hba1c if hba1c is not None else 5.4)
        test_id = guid(rng)
        lab_tests.append({"Id": test_id, "PatientId": p["Id"], "LabTestDate": when,
                          "Hba1c": hba1c, **values})
        if rng.random() < 0.93:              # result sheet read by the document reader
            ai_id = guid(rng)
            ai_tests.append({"Id": ai_id, "PatientLabTestId": test_id,
                             **{k: (None if values[k] is None else str(values[k])) for k in LAB_ITEMS}})
            for name in LAB_ITEMS:
                if values[name] is None:
                    continue
                item_id = guid(rng)
                ai_items.append({"Id": item_id, "LabReportId": ai_id, "Name": name, "Result": str(values[name])})
                ai_params.append({"LabReportItemId": item_id, "Unit": LAB_UNITS.get(name, "mg/dL"), "Result": str(values[name])})
        return values

    for p in patients:
        reg = p["_registered"]
        reg_dt = rand_time(rng, reg, 8, 19)
        days_in = (ANCHOR - reg).days
        p["MedisurEnrollmentCheckedOnUTC"] = reg_dt
        p["MedisurEnrollmentStatus"] = weighted(rng, {1: 88, 0: 8, 2: 4})

        # logins (web-only registrations have no app activity)
        login_days = set()
        if not p["_web"]:
            engagement = weighted(rng, {"low": 45, "mid": 35, "high": 20})
            login_days.add(0)
            n_extra = {"low": rng.randint(0, 3), "mid": rng.randint(3, 14), "high": rng.randint(12, 45)}[engagement]
            for _ in range(n_extra):
                if days_in > 0:
                    recent_bias = int(days_in * (rng.random() ** (0.6 if engagement == "high" else 1.4)))
                    login_days.add(clamp(days_in - recent_bias if engagement == "high" else recent_bias, 0, days_in))
            for d in sorted(login_days):
                ts = rand_time(rng, reg + timedelta(days=d), 6, 23) if d else reg_dt + timedelta(minutes=rng.randint(2, 50))
                if ts <= now:
                    logins.append({"Id": guid(rng), "UserId": p["UserId"], "CreatedOnUTC": ts})
                    p["LastLoginOnUTC"] = ts
        else:
            engagement = "none"

        # lab order
        has_order = rng.random() < 0.74 and days_in >= 1
        order_day = None
        if has_order:
            order_day = reg + timedelta(days=min(days_in, rng.choice([0, 0, 1, 1, 2, 3, 5, 8, 13])))
            prescriptions.append({"Id": guid(rng), "PatientId": p["Id"],
                                  "PrescribedOnUTC": rand_time(rng, order_day, 8, 18),
                                  "Notes": "Orden de laboratorio SIS: perfil glucemico y lipidico"})

        # first lab test
        first_hba1c = None
        lab_day = None
        if has_order and rng.random() < 0.70:
            lab_day = order_day + timedelta(days=rng.choice([1, 2, 3, 4, 6, 8, 11, 15, 21]))
            if lab_day <= ANCHOR:
                group = weighted(rng, {"normal": 44, "risk": 31, "diabetes": 25})
                if p["Age"] < 35 and group == "diabetes" and rng.random() < 0.6:
                    group = "normal"
                first_hba1c = round({"normal": rng.uniform(4.5, 5.6), "risk": rng.uniform(5.7, 6.4),
                                     "diabetes": clamp(rng.gauss(8.1, 1.3), 6.5, 13.5)}[group], 1)
                if rng.random() < 0.05:
                    first_hba1c_recorded = None       # sheet without HbA1c
                else:
                    first_hba1c_recorded = first_hba1c
                values = add_lab_test(p, rand_time(rng, lab_day, 7, 13), first_hba1c_recorded)
            else:
                lab_day = None

        # diagnoses
        confirmed_dm2 = False
        confirmed_any = False
        if lab_day is not None:
            suggested = []
            if first_hba1c >= 6.5:
                suggested.append("5A10" if (p["Age"] < 30 and rng.random() < 0.3) else "5A11")
            elif first_hba1c >= 5.7:
                suggested.append("5A40")
            if values.get("cholesterol_total") and values["cholesterol_total"] >= 240:
                suggested.append("5C80")
            if rng.random() < 0.16:
                suggested.append("BA00")
            if p["_weight"] and p["Height"] and p["_weight"] / (int(p["Height"]) / 100) ** 2 >= 32 and rng.random() < 0.5:
                suggested.append("5B81")
            if suggested:
                diag_day = lab_day + timedelta(days=rng.choice([0, 0, 1, 1, 2]))
                review_delay = rng.choice([0, 1, 1, 2, 3, 4, 6, 9, 14])
                review_day = diag_day + timedelta(days=review_delay)
                reviewed = review_day <= ANCHOR and rng.random() < 0.9
                doctor = rng.choice(doctors)
                for code in suggested:
                    status = 2
                    modified = rand_time(rng, min(diag_day, ANCHOR), 8, 18)
                    if reviewed:
                        status = 0 if rng.random() < 0.93 else 1
                        modified = rand_time(rng, review_day, 8, 18)
                    diagnoses.append({"Id": guid(rng), "PatientId": p["Id"], "OwnerId": doctor["UserId"],
                                      "DiagnoseOnUTC": rand_time(rng, min(diag_day, ANCHOR), 8, 18),
                                      "DiseaseCodeICD": code, "StatusCode": status, "Name": ICD[code],
                                      "ModifiedOnUTC": min(modified, now)})
                    if status == 0:
                        confirmed_any = True
                        confirmed_dm2 = confirmed_dm2 or code == "5A11"

        # diabetes programme
        in_programme = confirmed_dm2 and rng.random() < 0.9 or (confirmed_any and rng.random() < 0.18)
        if in_programme:
            start_day = min(lab_day + timedelta(days=rng.randint(3, 20)), ANCHOR)
            ref = rng.choice(plan_periods_ref)
            due_day = start_day + timedelta(days=30 * ref["_months"])
            fate = weighted(rng, {"Active": 84, "Deactivated": 7, "Violation": 3, "Former": 6})
            codes = {"Active": (0, 1), "Deactivated": (1, 2), "Violation": (1, 3), "Former": (1, 4)}[fate]
            plan_periods.append({"Id": guid(rng), "PatientId": p["Id"], "PlanTermId": ref["Id"], "DueOnUTC": at(due_day, 23, 59),
                                 "StartsOnUTC": at(start_day, 0, 0), "StateCode": codes[0], "StatusCode": codes[1],
                                 "PlanName": ref["PlanName"], "PlanMethod": ref["PlanMethod"],
                                 "PlanType": ref["PlanType"], "Status": fate})
            p["Plan"] = fate
            active_days = (ANCHOR - start_day).days
            usage = {"none": 0.25, "low": 0.5, "mid": 0.9, "high": 1.3}[engagement]

            for n in range(1, 8):                                   # programme stages
                stage_day = start_day + timedelta(days=(n - 1) * rng.randint(9, 24))
                if stage_day > ANCHOR or rng.random() < 0.08:
                    break
                journey.append({"Id": guid(rng), "PatientId": p["Id"],
                                "CreatedOnUTC": rand_time(rng, stage_day, 8, 20), "Name": f"Etapa {n}", "Stage": str(n)})

            for _ in range(int(rng.choice([0, 1, 1, 2, 2, 3, 4, 5]) * min(1.0, 0.4 + active_days / 120))):   # appointments
                d = start_day + timedelta(days=rng.randint(0, max(1, active_days)))
                tasks.append({"Id": guid(rng), "PatientId": p["Id"], "StartsOnUTC": rand_time(rng, d, 8, 18),
                              "TaskType": weighted(rng, {1: 6, 2: 3, 3: 1})})
            for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):                                               # tele-consultations
                d = start_day + timedelta(days=rng.randint(0, max(1, active_days)))
                logs.append({"Id": guid(rng), "PatientId": p["Id"], "CreatedOnUTC": rand_time(rng, d, 8, 19)})
            if engagement != "none":
                for _ in range(int(rng.choice([0, 0, 1, 2, 3, 5, 8]) * usage)):                          # messages
                    back = int(active_days * rng.random() ** 1.6)
                    helpdesks.append({"Id": guid(rng), "MessageOnUTC": rand_time(rng, ANCHOR - timedelta(days=back), 7, 22),
                                      "PatientId": p["Id"]})
                # weights: slow downward trend
                w = p["_weight"]
                for k in range(int(active_days / rng.choice([5, 7, 10, 14, 30]) * usage) + 1):
                    d = start_day + timedelta(days=int(k * active_days / max(1, int(active_days / 7 * usage) + 1)))
                    if d > ANCHOR:
                        break
                    w = round(w + rng.gauss(-0.18, 0.5), 1)
                    weights.append({"Id": guid(rng), "PatientId": p["Id"], "WeightOnUTC": rand_time(rng, d, 6, 10), "Weight": w})
                # meals
                for _ in range(int(rng.choice([0, 3, 8, 15, 30, 60]) * usage)):
                    back = int(active_days * rng.random() ** 1.3)
                    d = ANCHOR - timedelta(days=back)
                    ts = rand_time(rng, d, 7, 21)
                    carbs, fat, protein = rng.uniform(15, 95), rng.uniform(5, 40), rng.uniform(8, 50)
                    foods.append({"Id": guid(rng), "PatientId": p["Id"], "CreatedOnUTC": ts, "FoodDate": ts,
                                  "Calories": round(carbs * 4 + fat * 9 + protein * 4), "Carbohydrate": round(carbs, 1),
                                  "Fat": round(fat, 1), "Fiber": round(rng.uniform(1, 12), 1), "Protein": round(protein, 1)})
                # blood pressure
                for _ in range(int(rng.choice([0, 1, 2, 4, 8]) * usage)):
                    d = start_day + timedelta(days=rng.randint(0, max(1, active_days)))
                    sys_bp = int(clamp(rng.gauss(132, 15), 95, 190))
                    pressures.append({"Id": guid(rng), "PatientId": p["Id"],
                                      "BloodPressureOnUTC": rand_time(rng, d, 7, 21), "Systolic": float(sys_bp),
                                      "Diastolic": float(int(clamp(sys_bp * 0.62 + rng.gauss(0, 6), 58, 115)))})
                # glucometer
                if rng.random() < 0.7:
                    dev_id = guid(rng)
                    dtype = weighted(rng, {"Glucometer gluGo": 7, "Glucose manual entry": 2, "Continuous sensor": 1})
                    devices.append({"Id": dev_id, "PatientId": p["Id"], "Device": dtype})
                    base = 28.7 * first_hba1c - 46.7
                    for _ in range(int(rng.choice([5, 12, 25, 45, 80]) * usage)):
                        back = int(active_days * rng.random())
                        d = ANCHOR - timedelta(days=back)
                        trend = -0.12 * (active_days - back)
                        measures.append({"Id": guid(rng), "PatientDeviceId": dev_id, "MeasureDate": rand_time(rng, d, 6, 23),
                                         "Measure": float(int(clamp(rng.gauss(base + trend, 32), 48, 380)))})

            # follow-up lab test roughly three months later
            follow_day = lab_day + timedelta(days=rng.randint(80, 125))
            if follow_day <= ANCHOR and rng.random() < 0.78:
                improved = round(clamp(first_hba1c - rng.gauss(0.9, 0.6) * usage, 5.2, first_hba1c + 0.4), 1)
                add_lab_test(p, rand_time(rng, follow_day, 7, 13), improved)

    # staff logins (so "active medical team" has something to count)
    for role in ("Doctor", "Enfermero", "Lab", "Case Tracking", "Tester"):
        for s in staff[role]:
            for _ in range(rng.randint(8, 60)):
                d = ANCHOR - timedelta(days=int(250 * rng.random() ** 1.8))
                if d >= PROGRAMME_START - timedelta(days=20):
                    ts = rand_time(rng, d, 7, 19)
                    logins.append({"Id": guid(rng), "UserId": s["UserId"], "CreatedOnUTC": ts})
                    s["LastLoginOnUTC"] = max(ts, s["LastLoginOnUTC"] or ts)

    write_raw(rng, locals())

    # quick funnel summary for the console
    pat = [p for p in patients if p["CompanyId"] != TEST_COMPANY_ID]
    tested = {t["PatientId"] for t in lab_tests}
    confirmed = {d["PatientId"] for d in diagnoses if d["StatusCode"] == 0}
    dm2 = {d["PatientId"] for d in diagnoses if d["StatusCode"] == 0 and d["DiseaseCodeICD"] == "5A11"}
    print(f"  funnel: registered={len(pat)} orders={len(prescriptions)} tested={len(tested)} "
          f"confirmed={len(confirmed)} dm2={len(dm2)} programme={len(plan_periods)}")


if __name__ == "__main__":
    main()

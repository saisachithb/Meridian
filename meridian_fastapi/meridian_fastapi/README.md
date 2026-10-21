# Meridian FastAPI Starter

FastAPI + SQLAlchemy 2 + PostgreSQL starter for the Meridian closed-loop healthcare referral management system.

## 1. Create the PostgreSQL database

Using psql:

```sql
CREATE DATABASE meridian;
```

Or create a database named `meridian` through pgAdmin.

## 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## 3. Install dependencies

```powershell
pip install -r requirements.txt
```

## 4. Configure PostgreSQL

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Then edit the credentials if your PostgreSQL username/password/host/port differ.

Example:

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/meridian
```

## 5. Start the API

From the `meridian_fastapi` folder:

```powershell
uvicorn app.main:app --reload
```

Open:

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

## POST /referrals example

```json
{
  "patient_name": "Demo Patient",
  "patient_age": 52,
  "patient_gender": "Male",
  "symptoms": "Persistent chest discomfort and shortness of breath",
  "clinical_summary": "Patient experiencing chest discomfort for three days.",
  "diagnosis": "Suspected cardiac condition",
  "required_specialty": "Cardiology",
  "urgency": "High",
  "referring_facility": "Demo Clinic",
  "location": "Hyderabad"
}
```

The API generates a referral code such as `REF-7A2C91F4` and stores the referral in PostgreSQL with status `Created`.

## GET /referrals

```http
GET http://127.0.0.1:8000/referrals
```

Returns all referrals, newest first.

## POST /referrals/analyze

Send referral text as JSON for transparent, rule-based extraction:

```json
{
  "referral_text": "Patient ID: P-123. Cardiology referral for chest pain. Urgent review requested. Diagnosis: suspected angina. ECG completed."
}
```

The response includes the matched specialty, urgency, symptoms, diagnosis, investigations, missing information, and an explanation of the keyword rules applied. Supported specialties are Cardiology, Neurology, Orthopedics, Dermatology, ENT, Ophthalmology, Gastroenterology, Pulmonology, Oncology, and General Medicine. Urgency is `Unknown` and listed as missing if no urgency wording is matched. This rule-based analysis is not a clinical diagnosis.

When the referral text contains an explicit urgency field (for example,
`Urgency: Medium`), that value takes precedence over inferred urgency wording
such as `severe` or `critical`. Inferred urgency is used only when no explicit
urgency value is present.

## POST /referrals/upload

Upload one PDF, JPG, JPEG, or PNG file as multipart form data using the `file` field:

```http
POST http://127.0.0.1:8000/referrals/upload
Content-Type: multipart/form-data
```

PDF uploads return extracted text from all pages with status `PROCESSED`. Image uploads return status `OCR_NOT_CONFIGURED` until OCR is implemented.

## POST /referrals/match

Rank synthetic providers for a referral:

```json
{
  "specialty": "Cardiology",
  "location": "Hyderabad",
  "urgency": "High"
}
```

The response contains recommendations ordered by `match_score` (highest first).
The score is out of 100: specialty match contributes 40 points, an exact
case-insensitive location match contributes 30, availability contributes up to
20, and open capacity contributes up to 10. `High` and `Emergency` referrals
score `Limited` availability lower than routine referrals. Specialty matching
is exact and case-insensitive; a specialty without matching synthetic data
returns an empty recommendation list. The provider records are synthetic and
for development only.

## Referral status lifecycle

`POST /referrals/{referral_id}/status` updates a referral status and records a
history row when the status changes:

```json
{
  "status": "MATCHED",
  "note": "Provider matched successfully"
}
```

Allowed lifecycle statuses are `CREATED`, `ANALYZED`, `VALIDATED`, `MATCHED`,
`SENT`, `ACCEPTED`, `REJECTED`, `SCHEDULED`, `COMPLETED`, and `CLOSED`.
Repeated requests for the referral's current status are idempotent and do not
add duplicate history entries. New referrals start with a `CREATED` history
entry whose `previous_status` is `null`. `GET /referrals/{referral_id}/history`
returns recorded transitions from oldest to newest. The API extends an existing
PostgreSQL `referral_status_enum` with the new lifecycle labels at startup;
status history is stored in the `referral_status_history` table.

## Referral document processing and review

`POST /referrals/process` accepts multipart form data with a required `file` and
optional `referring_facility` and `location` fields. PDF text is extracted and
analyzed using the existing document and NLP services. A successful response
creates a referral with `CREATED` and `ANALYZED` history entries, then returns
`processing_status: REVIEW_REQUIRED` and `next_action: HUMAN_REVIEW`. No
provider matching is performed before review. Image files return
`OCR_NOT_CONFIGURED` until OCR is implemented.

`POST /referrals/{referral_id}/review` accepts corrected referral details. An
approved review records `VALIDATED`, then returns synthetic recommendations and
records `MATCHED` only when compatible recommendations are available. A
rejected review records `REJECTED`.

## Next Meridian implementation steps

1. Add patients/providers/hospitals tables.
2. Add appointment scheduling.
3. Add feedback and referral closure.
4. Add dashboard analytics.
5. Replace `create_all()` with Alembic migrations before the project becomes larger.

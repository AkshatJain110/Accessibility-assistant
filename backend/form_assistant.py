"""
Form Assistant Module v2 — Complex Multi-Section Hospital Patient Registration
Defines a realistic 14-field, 4-section form with voice-optimized validation.

Sections:
  A — Personal Information    (Full Name, DOB, Gender, Nationality, Aadhaar, PAN)
  B — Contact Details         (Mobile, Alternate Mobile, Email, Address)
  C — Medical Information     (Blood Group, Known Allergies, Emergency Contact, Emergency Phone)
  D — Declaration             (Verbal confirmation yes/no)
"""

import re

# ---------------------------------------------------------------------------
# Form Schema — 4 sections, 14 fields + 1 declaration
# ---------------------------------------------------------------------------

FORM_SECTIONS = [
    {
        "id": "section_a",
        "label": "Section A — Personal Information",
        "description": "We need your basic personal details as per your government ID.",
        "fields": ["name", "dob", "gender", "nationality", "aadhaar", "pan"],
    },
    {
        "id": "section_b",
        "label": "Section B — Contact Details",
        "description": "Your contact information for appointment and follow-up.",
        "fields": ["mobile", "alt_mobile", "email", "address"],
    },
    {
        "id": "section_c",
        "label": "Section C — Medical Information",
        "description": "Critical medical details for your safety.",
        "fields": ["blood_group", "allergies", "emergency_name", "emergency_phone"],
    },
    {
        "id": "section_d",
        "label": "Section D — Declaration",
        "description": "Confirm that all information provided is correct.",
        "fields": ["declaration"],
    },
]

FORM_FIELDS = [
    # ---- Section A ----
    {
        "id": "name",
        "label": "Full Name",
        "section": "section_a",
        "prompt": "Section A, Field 1. Please say your full name as it appears on your Aadhaar card.",
        "type": "text",
        "required": True,
        "hint": "Example: Rajesh Kumar Sharma",
    },
    {
        "id": "dob",
        "label": "Date of Birth",
        "section": "section_a",
        "prompt": "Field 2. Please say your date of birth. For example, say: 15th March 1998.",
        "type": "date",
        "required": True,
        "hint": "Example: 15 March 1998",
    },
    {
        "id": "gender",
        "label": "Gender",
        "section": "section_a",
        "prompt": "Field 3. Please say your gender: Male, Female, or Other.",
        "type": "choice",
        "choices": ["male", "female", "other"],
        "required": True,
        "hint": "Say Male, Female, or Other",
    },
    {
        "id": "nationality",
        "label": "Nationality",
        "section": "section_a",
        "prompt": "Field 4. Please say your nationality. For example: Indian.",
        "type": "text",
        "required": True,
        "hint": "Example: Indian",
    },
    {
        "id": "aadhaar",
        "label": "Aadhaar Number",
        "section": "section_a",
        "prompt": "Field 5. Please say your 12-digit Aadhaar number, digit by digit.",
        "type": "aadhaar",
        "required": True,
        "hint": "12 digits, no spaces",
    },
    {
        "id": "pan",
        "label": "PAN Number",
        "section": "section_a",
        "prompt": "Field 6. Please say your PAN card number. It is 10 characters: 5 letters, 4 digits, 1 letter. For example: A B C D E 1 2 3 4 F.",
        "type": "pan",
        "required": False,
        "hint": "Example: ABCDE1234F",
    },
    # ---- Section B ----
    {
        "id": "mobile",
        "label": "Mobile Number",
        "section": "section_b",
        "prompt": "Section B, Field 1. Please say your 10-digit mobile number.",
        "type": "phone",
        "required": True,
        "hint": "10-digit Indian mobile number",
    },
    {
        "id": "alt_mobile",
        "label": "Alternate Mobile Number",
        "section": "section_b",
        "prompt": "Field 2. Please say your alternate or emergency mobile number, or say 'skip' if you don't have one.",
        "type": "phone",
        "required": False,
        "hint": "Optional alternate number",
    },
    {
        "id": "email",
        "label": "Email Address",
        "section": "section_b",
        "prompt": "Field 3. Please say your email address. For example: name at gmail dot com.",
        "type": "email",
        "required": True,
        "hint": "Say: name at gmail dot com",
    },
    {
        "id": "address",
        "label": "Residential Address",
        "section": "section_b",
        "prompt": "Field 4. Please say your full residential address including city and PIN code.",
        "type": "text",
        "required": True,
        "hint": "Include house number, street, city, and PIN code",
    },
    # ---- Section C ----
    {
        "id": "blood_group",
        "label": "Blood Group",
        "section": "section_c",
        "prompt": "Section C, Field 1. Please say your blood group. For example: A positive, B negative, O positive, AB positive.",
        "type": "blood_group",
        "required": True,
        "hint": "Example: O positive, AB negative",
    },
    {
        "id": "allergies",
        "label": "Known Allergies",
        "section": "section_c",
        "prompt": "Field 2. Please say any known allergies — to medicines, food, or other substances. Say 'none' if you have no known allergies.",
        "type": "text",
        "required": True,
        "hint": "Example: Penicillin, Peanuts, or None",
    },
    {
        "id": "emergency_name",
        "label": "Emergency Contact Name",
        "section": "section_c",
        "prompt": "Field 3. Please say the full name of your emergency contact person.",
        "type": "text",
        "required": False,
        "hint": "Name of a trusted person",
    },
    {
        "id": "emergency_phone",
        "label": "Emergency Contact Phone",
        "section": "section_c",
        "prompt": "Field 4. Please say the phone number of your emergency contact.",
        "type": "phone",
        "required": False,
        "hint": "10-digit mobile number",
    },
    # ---- Section D ----
    {
        "id": "declaration",
        "label": "Declaration",
        "section": "section_d",
        "prompt": "Section D — Declaration. I confirm that all the information I have provided is true and correct to the best of my knowledge. Say 'Yes I confirm' to agree, or 'No' to go back and make corrections.",
        "type": "declaration",
        "choices": ["yes", "confirm", "i confirm", "yes i confirm"],
        "required": True,
        "hint": "Say: Yes I confirm",
    },
]

# Fast lookup: field_id → field definition
_FIELD_MAP = {f["id"]: f for f in FORM_FIELDS}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_form_fields() -> list:
    """Return the full ordered list of form field definitions."""
    return FORM_FIELDS


def get_form_sections() -> list:
    """Return section metadata for progress tracking."""
    return FORM_SECTIONS


def validate_field(field_id: str, value: str) -> dict:
    """
    Validate a form field value with field-type-aware logic.
    Returns {"valid": bool, "message": str, "corrected": str}
    """
    field = _FIELD_MAP.get(field_id)
    if not field:
        return {"valid": True, "message": "Input accepted.", "corrected": value.strip()}

    value = value.strip()
    ftype = field.get("type", "text")

    # Empty check — skip for optional fields
    if not value or value.lower() == "skip":
        if not field.get("required", True):
            return {"valid": True, "message": "Field skipped.", "corrected": ""}
        return {
            "valid": False,
            "message": f"The {field['label']} field is required. Please try again. {field.get('hint', '')}",
            "corrected": "",
        }

    # Route to type-specific validator
    validators = {
        "email":       _validate_email,
        "phone":       _validate_phone,
        "aadhaar":     _validate_aadhaar,
        "pan":         _validate_pan,
        "date":        _validate_date,
        "blood_group": _validate_blood_group,
        "choice":      lambda v: _validate_choice(v, field.get("choices", [])),
        "declaration": lambda v: _validate_choice(v, field.get("choices", [])),
    }
    validator = validators.get(ftype)
    if validator:
        return validator(value)

    # Default: name / text
    return _validate_name(value) if field_id == "name" else _validate_text(value, field)


# ---------------------------------------------------------------------------
# Field-Type Validators
# ---------------------------------------------------------------------------

def _validate_text(value: str, field: dict) -> dict:
    corrected = value.strip()
    if len(corrected) < 3:
        return {
            "valid": False,
            "message": f"That seems too short. Please provide a full answer for {field['label']}.",
            "corrected": corrected,
        }
    return {"valid": True, "message": f"{field['label']} recorded.", "corrected": corrected}


def _validate_name(value: str) -> dict:
    corrected = value.strip().title()
    # Remove digits
    corrected = re.sub(r"\d+", "", corrected).strip()
    if len(corrected.replace(" ", "")) < 3:
        return {
            "valid": False,
            "message": "The name seems too short. Please say your full name.",
            "corrected": corrected,
        }
    return {"valid": True, "message": f"Name recorded as: {corrected}", "corrected": corrected}


def _validate_email(value: str) -> dict:
    corrected = value.lower().strip()
    corrected = corrected.replace(" at the rate of ", "@").replace(" at the rate ", "@")
    corrected = corrected.replace(" at ", "@").replace(" dot ", ".").replace(" underscore ", "_")
    corrected = corrected.replace(" dash ", "-").replace(" hyphen ", "-").replace(" ", "")
    if re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", corrected):
        return {"valid": True, "message": f"Email recorded as: {corrected}", "corrected": corrected}
    return {
        "valid": False,
        "message": "That does not look like a valid email. Please say it as: name at gmail dot com.",
        "corrected": corrected,
    }


def _validate_phone(value: str) -> dict:
    # Convert spoken words to digits
    word_map = {
        "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
        "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
        "oh": "0"
    }
    lo = value.lower()
    for w, d in word_map.items():
        lo = re.sub(rf"\b{w}\b", d, lo)
        
    corrected = re.sub(r"[^\d+]", "", lo)
    
    # Indian mobile: 10 digits, may start with +91
    if corrected.startswith("+91"):
        corrected = corrected[3:]
    if corrected.startswith("91") and len(corrected) == 12:
        corrected = corrected[2:]
        
    if re.match(r"^\d{10}$", corrected):
        return {"valid": True, "message": f"Phone recorded as: {corrected}", "corrected": corrected}
        
    return {
        "valid": False,
        "message": "That does not look like a valid phone number. Please say a 10-digit mobile number.",
        "corrected": value.strip(),
    }


def _validate_aadhaar(value: str) -> dict:
    """Extract and validate a 12-digit Aadhaar number from speech."""
    digits = re.sub(r"[^\d]", "", value)
    if len(digits) == 12:
        # Aadhaar must not start with 0 or 1
        if digits[0] not in ("0", "1"):
            formatted = f"{digits[:4]} {digits[4:8]} {digits[8:]}"
            return {"valid": True, "message": f"Aadhaar recorded as: {formatted}", "corrected": digits}
    return {
        "valid": False,
        "message": "Aadhaar number must be exactly 12 digits and cannot start with 0 or 1. Please say it digit by digit.",
        "corrected": digits,
    }


def _validate_pan(value: str) -> dict:
    """Validate a 10-character PAN number (AAAAA9999A format)."""
    # Remove spaces
    corrected = value.upper().replace(" ", "")
    # Convert spoken letters: "alpha bravo charlie" style → just extract alphanum
    corrected = re.sub(r"[^A-Z0-9]", "", corrected)
    if re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]$", corrected):
        return {"valid": True, "message": f"PAN recorded as: {corrected}", "corrected": corrected}
    return {
        "valid": False,
        "message": "PAN must be 10 characters: 5 letters, 4 numbers, 1 letter. For example: A B C D E 1 2 3 4 F. Please try again.",
        "corrected": corrected,
    }


def _validate_date(value: str) -> dict:
    """Parse a date spoken naturally: '15th March 1998', 'March 15 1998', '15-03-1998'."""
    months = {
        "january": "01", "jan": "01", "february": "02", "feb": "02",
        "march": "03", "mar": "03", "april": "04", "apr": "04",
        "may": "05", "june": "06", "jun": "06", "july": "07", "jul": "07",
        "august": "08", "aug": "08", "september": "09", "sep": "09", "sept": "09",
        "october": "10", "oct": "10", "november": "11", "nov": "11",
        "december": "12", "dec": "12",
    }
    # For human-readable TTS confirmation (avoids TTS reading 11/05 as "November 5th")
    month_names = {
        "01": "January", "02": "February", "03": "March", "04": "April",
        "05": "May", "06": "June", "07": "July", "08": "August",
        "09": "September", "10": "October", "11": "November", "12": "December",
    }

    lo = value.lower()
    # Remove ordinal suffixes
    lo = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", lo)

    # Try numeric first: DD-MM-YYYY or DD/MM/YYYY
    numeric = re.search(r"(\d{1,2})[\s\-/](\d{1,2})[\s\-/](\d{4})", lo)
    if numeric:
        d, m, y = numeric.group(1).zfill(2), numeric.group(2).zfill(2), numeric.group(3)
        corrected = f"{d}/{m}/{y}"
        readable = f"{int(d)} {month_names.get(m, m)} {y}"
        return {"valid": True, "message": f"Date of birth recorded as: {readable}", "corrected": corrected}

    # Try spoken: "15 March 1998" or "March 15 1998"
    month_found, day_found, year_found = None, None, None
    for word, num in months.items():
        if word in lo:
            month_found = num
            lo = lo.replace(word, "")
            break

    numbers = re.findall(r"\d+", lo)
    if month_found and len(numbers) >= 1:
        for n in numbers:
            if 1900 <= int(n) <= 2025:
                year_found = n
            elif 1 <= int(n) <= 31 and day_found is None:
                day_found = n.zfill(2)
        if day_found and year_found:
            corrected = f"{day_found}/{month_found}/{year_found}"
            readable = f"{int(day_found)} {month_names.get(month_found, month_found)} {year_found}"
            return {"valid": True, "message": f"Date of birth recorded as: {readable}", "corrected": corrected}
        elif year_found and not day_found and len(numbers) == 1:
            # Only year given with month
            return {
                "valid": False,
                "message": "Please also say the day. For example: 11 May 2005.",
                "corrected": value,
            }

    return {
        "valid": False,
        "message": "I couldn't understand the date. Please say it as: day, month name, year. For example: 11 May 2005.",
        "corrected": value,
    }


def _validate_blood_group(value: str) -> dict:
    """Recognize blood group from spoken input."""
    lo = value.lower().strip()
    # Normalize
    lo = lo.replace("positive", "+").replace("negative", "-").replace("pos", "+").replace("neg", "-")
    lo = lo.replace(" ", "").upper()

    valid_groups = {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}
    if lo in valid_groups:
        spoken = lo.replace("+", " Positive").replace("-", " Negative")
        return {"valid": True, "message": f"Blood group recorded as: {spoken}", "corrected": lo}
    return {
        "valid": False,
        "message": "Please say a valid blood group: A positive, A negative, B positive, B negative, O positive, O negative, AB positive, or AB negative.",
        "corrected": lo,
    }


def _validate_choice(value: str, choices: list) -> dict:
    lo = value.lower().strip()
    
    # Common STT homophone fixes (e.g. gender 'mail' -> 'male')
    stt_fixes = {"mail": "male", "fe-male": "female", "fe male": "female", "email": "male"}
    for wrong, right in stt_fixes.items():
        # Replace if it's the exact word
        if wrong == lo or f" {wrong}" in lo or f"{wrong} " in lo:
            lo = lo.replace(wrong, right)

    for c in choices:
        if c in lo:
            return {"valid": True, "message": f"Recorded: {c.title()}", "corrected": c}
    return {
        "valid": False,
        "message": f"Please say one of: {', '.join(c.title() for c in choices)}.",
        "corrected": value.strip(),
    }

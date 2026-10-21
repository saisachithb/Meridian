import re

from ..schemas import ReferralAnalysisRequest, ReferralAnalysisResponse


SPECIALTY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Cardiology", (r"\bcardiology\b", r"\bcardiac\b", r"\bheart\b")),
    ("Neurology", (r"\bneurology\b", r"\bneurological?\b", r"\bbrain\b")),
    ("Orthopedics", (r"\borthop(?:aed|ed)ics?\b", r"\borthopedic\b", r"\bbone\b", r"\bfracture\b")),
    ("Dermatology", (r"\bdermatology\b", r"\bskin\b")),
    ("ENT", (r"\bENT\b", r"\bear\b", r"\bnose\b", r"\bthroat\b", r"\bsinus\b")),
    ("Ophthalmology", (r"\bophthalmology\b", r"\beye\b", r"\bvision\b")),
    ("Gastroenterology", (r"\bgastroenterology\b", r"\bgastrointestinal\b", r"\bdigestive\b")),
    ("Pulmonology", (r"\bpulmonology\b", r"\bpulmonary\b", r"\blung\b", r"\brespiratory\b")),
    ("Oncology", (r"\boncology\b", r"\bcancer\b", r"\btumou?r\b")),
    ("General Medicine", (r"\bgeneral medicine\b", r"\binternal medicine\b")),
)

URGENCY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "Emergency",
        (
            r"\bemergency\b",
            r"\bcritical\b",
            r"\blife[- ]threatening\b",
            r"\bimmediately\b",
            r"\bstat\b",
            r"\b(?:emergency|critical)\s+urgency\b",
        ),
    ),
    (
        "High",
        (
            r"\bhigh[- ]priority\b",
            r"\burgent(?:ly)?\b",
            r"\bsevere\b",
            r"\bASAP\b",
            r"\bhigh\s+urgency\b",
        ),
    ),
    (
        "Medium",
        (
            r"\bmedium[- ]priority\b",
            r"\bmoderate[- ]priority\b",
            r"\bmedium urgency\b",
        ),
    ),
    (
        "Low",
        (
            r"\blow[- ]priority\b",
            r"\broutine\b",
            r"\bnon[- ]urgent\b",
            r"\blow\s+urgency\b",
        ),
    ),
)
EXPLICIT_URGENCY = re.compile(
    r"\burgency\b\s*(?::|=|-|\bis\b)\s*"
    r"(?P<value>emergency|critical|high|medium|moderate|low)\b",
    re.IGNORECASE,
)

SYMPTOM_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("chest pain", (r"\bchest pain\b", r"\bchest discomfort\b")),
    ("shortness of breath", (r"\bshortness of breath\b", r"\bbreathlessness\b", r"\bdyspn[oe]a\b")),
    ("palpitations", (r"\bpalpitations?\b",)),
    ("headache", (r"\bheadaches?\b", r"\bmigraines?\b")),
    ("dizziness", (r"\bdizziness\b", r"\bdizzy\b", r"\bvertigo\b")),
    ("weakness", (r"\bweakness\b", r"\bweak\b")),
    ("numbness", (r"\bnumbness\b", r"\bnumb\b", r"\btingling\b")),
    ("joint pain", (r"\bjoint pain\b", r"\barthralgia\b")),
    ("back pain", (r"\bback pain\b",)),
    ("rash", (r"\brashes?\b",)),
    ("itching", (r"\bitch(?:ing|y)\b",)),
    ("ear pain", (r"\bear pain\b", r"\botalgia\b")),
    ("hearing loss", (r"\bhearing loss\b",)),
    ("blurred vision", (r"\bblurred vision\b", r"\bvision loss\b")),
    ("abdominal pain", (r"\babdominal pain\b", r"\bstomach pain\b")),
    ("nausea", (r"\bnausea\b", r"\bnauseous\b")),
    ("vomiting", (r"\bvomiting\b", r"\bvomit(?:s|ed)?\b")),
    ("diarrhea", (r"\bdiarrh[oe]a\b",)),
    ("cough", (r"\bcough(?:ing|s|ed)?\b",)),
    ("fever", (r"\bfever\b", r"\bfebrile\b")),
    ("fatigue", (r"\bfatigue\b", r"\btiredness\b")),
    ("weight loss", (r"\bweight loss\b",)),
    ("bleeding", (r"\bbleeding\b", r"\bhaemorrhage\b", r"\bhemorrhage\b")),
)

INVESTIGATION_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("ECG", (r"\bECG\b", r"\bEKG\b", r"\belectrocardiogram\b")),
    ("MRI", (r"\bMRI\b", r"\bmagnetic resonance imaging\b")),
    ("CT scan", (r"\bCT(?: scan)?\b", r"\bcomputed tomography\b")),
    ("X-ray", (r"\bX[- ]?ray\b", r"\bradiograph(?:y)?\b")),
    ("ultrasound", (r"\bultrasound\b", r"\bsonograph(?:y|ic)\b")),
    ("echocardiogram", (r"\bechocardiogram\b", r"\becho\b")),
    ("blood test", (r"\bblood tests?\b", r"\bblood work\b")),
    ("CBC", (r"\bCBC\b", r"\bcomplete blood count\b")),
    ("biopsy", (r"\bbiops(?:y|ies)\b",)),
    ("endoscopy", (r"\bendoscop(?:y|ic)\b",)),
    ("colonoscopy", (r"\bcolonoscopy\b",)),
    ("pulmonary function test", (r"\bpulmonary function tests?\b", r"\bPFTs?\b")),
)

DIAGNOSIS_CUE = re.compile(
    r"\b(?:diagnos(?:is|ed with)|suspected(?: of)?|possible|probable|impression(?: of)?|"
    r"assessment(?: of)?|known case of|clinical condition is)\s*[:,-]?\s*"
    r"([^.;\n]+)",
    re.IGNORECASE,
)
PATIENT_IDENTIFIER = re.compile(
    r"\b(?:patient\s*(?:name|id|identifier)|MRN|medical record number)\s*[:#]?\s*"
    r"[A-Za-z0-9-]+",
    re.IGNORECASE,
)
NEGATION_BEFORE_SYMPTOM = re.compile(r"\b(?:no|denies|without|negative for)\s+$", re.IGNORECASE)


def _first_rule_match(text: str, rules: tuple[tuple[str, tuple[str, ...]], ...]) -> tuple[str, str] | None:
    matches: list[tuple[int, str, str]] = []
    for label, patterns in rules:
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                matches.append((match.start(), label, match.group(0)))
    if not matches:
        return None
    _, label, evidence = min(matches, key=lambda match: match[0])
    return label, evidence


def _extract_explicit_urgency(text: str) -> tuple[str, str] | None:
    match = EXPLICIT_URGENCY.search(text)
    if match is None:
        return None

    value = match.group("value").casefold()
    normalized_value = {
        "critical": "Emergency",
        "moderate": "Medium",
    }.get(value, value.capitalize())
    return normalized_value, match.group(0)


def _infer_urgency(text: str) -> tuple[str, str] | None:
    urgency_matches = [
        (level, match.group(0))
        for level, patterns in URGENCY_RULES
        for pattern in patterns
        for match in re.finditer(pattern, text, re.IGNORECASE)
    ]
    urgency_order = {"Emergency": 4, "High": 3, "Medium": 2, "Low": 1}
    return max(
        urgency_matches,
        key=lambda match: urgency_order[match[0]],
        default=None,
    )


def _all_rule_matches(
    text: str,
    rules: tuple[tuple[str, tuple[str, ...]], ...],
    *,
    ignore_negated: bool = False,
) -> list[str]:
    matches: list[tuple[int, str, re.Match[str]]] = []
    for label, patterns in rules:
        for pattern in patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                if ignore_negated and NEGATION_BEFORE_SYMPTOM.search(text[max(0, match.start() - 25):match.start()]):
                    continue
                matches.append((match.start(), label, match))

    results: list[str] = []
    for _, label, _ in sorted(matches, key=lambda match: match[0]):
        if label not in results:
            results.append(label)
    return results


def analyze_referral(request: ReferralAnalysisRequest) -> ReferralAnalysisResponse:
    text = request.referral_text
    specialty_match = _first_rule_match(text, SPECIALTY_RULES)
    explicit_urgency = _extract_explicit_urgency(text)
    inferred_urgency = _infer_urgency(text)
    urgency, urgency_evidence = explicit_urgency or inferred_urgency or ("Unknown", "")
    symptoms = _all_rule_matches(text, SYMPTOM_RULES, ignore_negated=True)
    investigations = _all_rule_matches(text, INVESTIGATION_RULES)

    diagnosis_match = DIAGNOSIS_CUE.search(text)
    diagnosis = diagnosis_match.group(1).strip(" \t,:-") if diagnosis_match else None
    if diagnosis:
        diagnosis = re.sub(r"\s+", " ", diagnosis)

    missing_information: list[str] = []
    if not PATIENT_IDENTIFIER.search(text):
        missing_information.append("patient identifier")
    if specialty_match is None:
        missing_information.append("medical specialty")
    if urgency == "Unknown":
        missing_information.append("urgency")
    if not symptoms:
        missing_information.append("symptoms")
    if not diagnosis:
        missing_information.append("diagnosis or clinical condition")
    if not investigations:
        missing_information.append("investigations")

    explanation_parts = [
        (
            f"Specialty matched '{specialty_match[1]}' to {specialty_match[0]}."
            if specialty_match
            else "No supported specialty keyword matched."
        ),
        (
            f"Urgency set to {urgency} after matching '{urgency_evidence}'."
            if urgency_evidence
            else "Urgency is Unknown because no urgency wording matched."
        ),
        (
            f"Symptoms matched: {', '.join(symptoms)}."
            if symptoms
            else "No supported symptom terms matched."
        ),
        (
            "Diagnosis extracted using an explicit diagnosis/assessment cue."
            if diagnosis
            else "No diagnosis/condition cue matched."
        ),
        (
            f"Investigations matched: {', '.join(investigations)}."
            if investigations
            else "No supported investigation terms matched."
        ),
    ]
    if missing_information:
        explanation_parts.append(
            "Missing information is based on absent text matches for: "
            f"{', '.join(missing_information)}."
        )
    else:
        explanation_parts.append("All rule-based information checks matched.")

    return ReferralAnalysisResponse(
        specialty=specialty_match[0] if specialty_match else None,
        urgency=urgency,
        symptoms=symptoms,
        diagnosis=diagnosis,
        investigations=investigations,
        missing_information=missing_information,
        explanation=" ".join(explanation_parts),
    )

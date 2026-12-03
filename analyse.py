import json
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean, median, stdev
from zoneinfo import ZoneInfo
from decimal import Decimal, ROUND_HALF_UP

def pct(count, total):
    return (Decimal(count) * 100 / Decimal(total)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

# Datamappe
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "CARP_data_29_11_2026"

# JSON-filer
def load_json(filename):
    with open(DATA_DIR / filename, encoding="utf-8") as file:
        return json.load(file)

data_streams = load_json("data-streams.json")
deployments = load_json("deployments.json")

# Gennemførte undersøgelser
neuropathy_records = [
    record for record in data_streams
    if record["measurement"]["data"].get("taskName")
    == "Neuropathy Assessment"
    and "completedAt" in record["measurement"]["data"]
]


# Identiske registreringer
unique_records = {}

for record in neuropathy_records:
    key = json.dumps(record, sort_keys=True)
    unique_records[key] = record


# Tekniske testforløb
test_ids = {
    "d748c0d5-ca42-4485-9ecd-ecd764a7e29b",
    "cd7f1b65-2d12-4a8d-882e-5bddfe102c08"
}

clean_records = [
    record for record in unique_records.values()
    if record["studyDeploymentId"] not in test_ids
]

# Påbegyndte studieforløb
started_deployments = {
    deployment["id"]: deployment["startedOn"]
    for deployment in deployments
    if deployment.get("startedOn")
    and deployment["id"] not in test_ids
}

# Dubletter uden sekvensnummer
unique_events = {}

for record in clean_records:
    event = {
        key: value
        for key, value in record.items()
        if key != "sequenceId"
    }

    key = json.dumps(event, sort_keys=True)
    unique_events[key] = record

final_records = list(unique_events.values())

# Undersøgelser pr. deltager
exam_counts = Counter(
    record["studyDeploymentId"]
    for record in final_records
)

# Deltagerbetegnelser
participant_labels = {
    participant_id: f"P{i:02d}"
    for i, participant_id in enumerate(
        sorted(started_deployments), start=1
    )
}

print("\n--- Antal undersøgelser pr. deltager ---")

for participant_id, label in participant_labels.items():
    print(f"{label}: {exam_counts[participant_id]}")

print("\nSamlet antal:", len(final_records))

def parse_time(value):
    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

study_days = []

for record in final_records:
    participant_id = record["studyDeploymentId"]

    start = parse_time(
        started_deployments[participant_id]
    )

    completed = parse_time(
        record["measurement"]["data"]["completedAt"]
    )

    day = (completed - start).total_seconds() / 86400
    study_days.append(day)


# Individuel studieperiode
export_time = parse_time("2026-11-29T14:51:08+01:00")

# Demografi

demographic_records = []

for record in data_streams:

    if record["studyDeploymentId"] not in started_deployments:
        continue

    data = record["measurement"]["data"]
    result = data.get("result", {})

    if (
        data.get("status") == "submitted"
        and isinstance(result, dict)
        and result.get("identifier")
        == "neuropathy_survey_demographic"
    ):
        demographic_records.append(record)


# Seneste besvarelse pr. deltager
demographic_unique = {}

for record in demographic_records:

    participant_id = record["studyDeploymentId"]
    result = record["measurement"]["data"]["result"]

    if participant_id not in demographic_unique:
        demographic_unique[participant_id] = result

    elif parse_time(result["endDate"]) > parse_time(
        demographic_unique[participant_id]["endDate"]
    ):
        demographic_unique[participant_id] = result

ages = []
genders = Counter()
neurological_conditions = Counter()

for result in demographic_unique.values():

    answers = result["results"]

    age = answers.get("demographic_age", {}).get(
        "results", {}
    ).get("answer")

    if age is not None and age != "":
        ages.append(int(age))

    gender = answers.get("demographic_gender", {}).get(
        "results", {}
    ).get("answer", [])

    for choice in gender:
        genders[{"Female": "Kvinde", "Male": "Mand"}.get(choice["text"], choice["text"])] += 1

    condition = answers.get(
        "demographic_neurological_condition", {}
    ).get("results", {}).get("answer", [])

    for choice in condition:
        neurological_conditions[{"Don't know": "Ved ikke", "Yes": "Ja", "No": "Nej"}.get(choice["text"], choice["text"])] += 1

print("\n--- Demografiske resultater ---")

print("Antal startede deltagere:", len(started_deployments))
print("Antal demografiske besvarelser:", len(demographic_unique))


if ages:
    print("Gennemsnitsalder:", round(mean(ages), 1))
    print("Minimumsalder:", min(ages))
    print("Maksimumsalder:", max(ages))

if len(ages) > 1:
    print("Standardafvigelse:", round(stdev(ages), 1))

print("\n--- Køn ---")

for gender, count in genders.items():
    percentage = pct(count, len(demographic_unique))
    print(f"{gender}: {count} ({percentage:.1f} %)")

print("\n--- Neurologisk tilstand ---")

for condition, count in neurological_conditions.items():
    percentage = pct(count, len(demographic_unique))
    print(f"{condition}: {count} ({percentage:.1f} %)")

questions = {
    "demographic_smartphone_frequency": "Hyppighed af smartphonebrug",
    "demographic_app_experience": "Erfaring med smartphoneapps",
    "demographic_health_app": "Tidligere brug af sundhedsapps"
}


for question_id, title in questions.items():
    counts = Counter()

    for result in demographic_unique.values():
        question = result["results"].get(question_id, {})
        answers = question.get("results", {}).get("answer", [])

        if isinstance(answers, list) and answers:
            answer_text = answers[0].get("text", "")
            if answer_text:
                counts[{"Several times a day": "Flere gange om dagen", "Very experienced": "Meget vant", "Yes": "Ja", "No": "Nej", "Don't know": "Ved ikke"}.get(answer_text, answer_text)] += 1

    total = sum(counts.values())

    print(f"\n--- {title} ---")
    print("Antal gyldige besvarelser:", total)

    for answer, count in counts.items():
        percentage = pct(count, total)
        print(f"{answer}: {count} ({percentage:.1f} %)")

# SF-8
sf8_unique = {}

for record in data_streams:

    participant_id = record["studyDeploymentId"]

    if participant_id not in started_deployments:
        continue

    data = record["measurement"]["data"]
    result = data.get("result", {})

    if data.get("status") != "submitted":
        continue

    if not isinstance(result, dict):
        continue

    if result.get("identifier") != "neuropathy_survey_sf8":
        continue

    previous = sf8_unique.get(participant_id)

    if previous is None or parse_time(
        result["endDate"]
    ) > parse_time(previous["endDate"]):

        sf8_unique[participant_id] = result

print("\n--- SF-8 resultater ---")

print("Antal deltagere med SF-8:", len(sf8_unique))

print(
    "Besvarelsesgrad:",
    round(len(sf8_unique) / len(started_deployments) * 100, 1),
    "%"
)

sf8_groups = {
    "sf8_general_health": ("Godt eller bedre", {1, 2, 3}),
    "sf8_physical_functioning": ("Ingen begrænsninger", {1}),
    "sf8_role_physical": ("Ingen eller helt minimale vanskeligheder", {1, 2}),
    "sf8_bodily_pain": ("Ingen eller helt milde smerter", {1, 2}),
    "sf8_vitality": ("En del eller rigtig meget energi", {1, 2}),
    "sf8_social_functioning": ("Ingen sociale begrænsninger", {1}),
    "sf8_mental_health": ("Ingen følelsesmæssige problemer", {1}),
    "sf8_role_emotional": ("Ingen emotionelle begrænsninger", {1})
}

for question_id, (title, values) in sf8_groups.items():
    count = 0
    for result in sf8_unique.values():
        answer = result["results"].get(question_id, {}).get("results", {}).get("answer", [])
        if answer and answer[0]["value"] in values:
            count += 1
    print(f"{title}: {count} ({pct(count, len(sf8_unique))} %)")

# Gennemførelse
print("\n--- Gennemførelse af undersøgelsesforløbet ---")

n_participants = len(started_deployments)
n_active = len(exam_counts)
n_exams = len(final_records)

print("Antal startede deltagere:", n_participants)
print("Deltagere med selvundersøgelser:", n_active)
print("Samlet antal selvundersøgelser:", n_exams)
print("Deltagere uden undersøgelser:", n_participants - n_active)
print("Højeste antal undersøgelser:", max(exam_counts.values()))

print("Gennemsnit for aktive deltagere:",
      round(n_exams / n_active, 2))

# Undersøgelser pr. uge
weekly_counts = Counter()
outside_period = 0

for record in final_records:

    participant_id = record["studyDeploymentId"]

    start = parse_time(
        started_deployments[participant_id]
    )

    completed = parse_time(
        record["measurement"]["data"]["completedAt"]
    )

    days = (completed - start).total_seconds() / 86400

    if 0 <= days < 21:
        week = int(days // 7) + 1
        weekly_counts[week] += 1
    else:
        outside_period += 1

print("\n--- Gennemførte undersøgelser pr. studieuge ---")

for week in range(1, 4):
    print(f"Uge {week}: {weekly_counts[week]}")

print("I alt inden for studieperioden:",
      sum(weekly_counts.values()))

print("Undersøgelser uden for studieperioden:",
      outside_period)

# Tilgængelige studieuger
print("\n--- Tilgængelig studieperiode ---")

for week in range(1, 4):

    started_week = 0
    full_week = 0

    for start_value in started_deployments.values():

        start = parse_time(start_value)
        days = (export_time - start).total_seconds() / 86400

        if days >= (week - 1) * 7:
            started_week += 1

        if days >= week * 7:
            full_week += 1

    print(f"\nUge {week}")
    print("Deltagere, der havde nået ugen:", started_week)
    print("Deltagere med en fuld uge:", full_week)


max_days = max(
    (export_time - parse_time(start)).total_seconds() / 86400
    for start in started_deployments.values()
)

print("\nLængste tilgængelige studieperiode:",
      round(max_days, 2), "dage")

# Selvundersøgelser
examination_records = []

for record in data_streams:

    if record["studyDeploymentId"] not in started_deployments:
        continue

    data = record["measurement"]["data"]
    result = data.get("result", {})

    if (
        data.get("status") == "submitted"
        and isinstance(result, dict)
        and result.get("identifier") == "examination"
    ):
        examination_records.append(record)

print("\n--- Kontrol af selvundersøgelser ---")

print("Registreringer før datarensning:",
      len(examination_records))

# Dubletter i undersøgelsesresultater

unique_examinations = {}

for record in examination_records:

    participant_id = record["studyDeploymentId"]
    result = record["measurement"]["data"]["result"]

    key = (
        participant_id,
        json.dumps(result, sort_keys=True)
    )

    unique_examinations[key] = record

examinations = list(unique_examinations.values())

print("Identiske dubletter:",
      len(examination_records) - len(examinations))

print("Unikke selvundersøgelser:", len(examinations))


examination_counts = Counter(
    record["studyDeploymentId"]
    for record in examinations
)

missing_times = 0
invalid_times = 0
time_keys = Counter()

for record in examinations:

    result = record["measurement"]["data"]["result"]

    if not result.get("startDate") or not result.get("endDate"):
        missing_times += 1
        continue

    start = parse_time(result["startDate"])
    end = parse_time(result["endDate"])

    if end <= start:
        invalid_times += 1

    time_keys[
        (record["studyDeploymentId"], start, end)
    ] += 1


local_timezone = ZoneInfo("Europe/Copenhagen")

examinations_by_day = defaultdict(list)

for record in examinations:

    participant_id = record["studyDeploymentId"]
    result = record["measurement"]["data"]["result"]

    start = parse_time(result["startDate"])
    end = parse_time(result["endDate"])

    test_date = start.astimezone(local_timezone).date()

    examinations_by_day[
        (participant_id, test_date)
    ].append({
        "start": start,
        "end": end,
        "result": result
    })

# Tidsinterval mellem test og retest

test_retest_pairs = []

for (participant_id, test_date), records in examinations_by_day.items():

    if len(records) == 2:

        records = sorted(
            records,
            key=lambda record: record["start"]
        )

        test = records[0]
        retest = records[1]

        interval = (
            retest["start"] - test["end"]
        ).total_seconds() / 60

        test_retest_pairs.append({
            "participant_id": participant_id,
            "date": test_date,
            "test": test,
            "retest": retest,
            "interval_minutes": interval
        })

valid_pairs = [
    pair for pair in test_retest_pairs
    if pair["interval_minutes"] >= 30
]

short_pairs = [
    pair for pair in test_retest_pairs
    if 0 <= pair["interval_minutes"] < 30
]

overlapping_pairs = [
    pair for pair in test_retest_pairs
    if pair["interval_minutes"] < 0
]

print("\n--- Test-retest-målepar ---")

print("Målepar fra dage med præcis to undersøgelser:",
      len(test_retest_pairs))

print("Målepar med mindst 30 minutter:",
      len(valid_pairs))

print("Målepar med mindre end 30 minutter:",
      len(short_pairs))

print("Målepar med overlappende undersøgelser:",
      len(overlapping_pairs))

print("Deltagere med mindst ét målepar:",
      len({
          pair["participant_id"]
          for pair in test_retest_pairs
      }))

print("Deltagere med målepar på mindst 30 minutter:",
      len({
          pair["participant_id"]
          for pair in valid_pairs
      }))

scoring_groups = {
    "Generelle symptomer": [
        "general_symptoms"
    ],

    "Prikfølesans": [
        f"prick_{side}_{i}"
        for side in ["left", "right"]
        for i in range(1, 7)
    ],

    "Allodyni og hyperalgesi": [
        f"prick_{side}_{symptom}"
        for side in ["left", "right"]
        for symptom in ["allodynia", "hyper"]
    ],

    "Vibrationssans": [
        f"vibration_{side}_{location}"
        for side in ["left", "right"]
        for location in ["toe", "ankle", "knee"]
    ],

    "Ledsans": [
        "vibration_left_toe_extension",
        "vibration_right_toe_extension"
    ],

    "Motorisk funktion": [
        "motor_left_toe",
        "motor_right_toe"
    ]
}

scoring_questions = [
    question_id
    for questions in scoring_groups.values()
    for question_id in questions
]


def check_answers(result):

    missing = []
    invalid = []

    for question_id in scoring_questions:

        question = result["results"].get(question_id, {})

        answer = question.get("results", {}).get("answer")

        if answer is None or answer == [] or answer == "":

            missing.append(question_id)

        elif (
            not isinstance(answer, list)
            or len(answer) != 1
            or not isinstance(answer[0], dict)
            or answer[0].get("value") is None
        ):

            invalid.append(question_id)

        else:

            try:
                float(answer[0]["value"])

            except (ValueError, TypeError):
                invalid.append(question_id)

    return missing, invalid


complete_pairs = []
incomplete_pairs = []


for pair in valid_pairs:

    test_missing, test_invalid = check_answers(
        pair["test"]["result"]
    )

    retest_missing, retest_invalid = check_answers(
        pair["retest"]["result"]
    )

    if (
        test_missing or retest_missing
        or test_invalid or retest_invalid
    ):

        incomplete_pairs.append(pair)

    else:

        complete_pairs.append(pair)

print("\n--- Endelig kontrol af målepar ---")

print("Målepar med mindst 30 minutters mellemrum:",
      len(valid_pairs))

print("Målepar med alle 27 besvarelser:",
      len(complete_pairs))

print("Målepar med manglende eller ugyldige svar:",
      len(incomplete_pairs))

print("Deltagere med komplette målepar:",
      len({
          pair["participant_id"]
          for pair in complete_pairs
      }))

def calculate_score(result):

    total_score = 0

    for question_id in scoring_questions:

        answer = result["results"][question_id]["results"]["answer"]

        value = float(answer[0]["value"])

        total_score += value

    return total_score

test_scores = []
retest_scores = []
absolute_differences = []
signed_differences = []


for pair in complete_pairs:

    test_score = calculate_score(
        pair["test"]["result"]
    )

    retest_score = calculate_score(
        pair["retest"]["result"]
    )

    signed_difference = retest_score - test_score

    absolute_difference = abs(signed_difference)

    test_scores.append(test_score)
    retest_scores.append(retest_score)

    signed_differences.append(signed_difference)
    absolute_differences.append(absolute_difference)

    pair["test_score"] = test_score
    pair["retest_score"] = retest_score
    pair["absolute_difference"] = absolute_difference
    pair["signed_difference"] = signed_difference


all_scores = test_scores + retest_scores

identical_scores = sum(
    difference == 0
    for difference in absolute_differences
)

identical_percentage = (
    identical_scores / len(complete_pairs) * 100
)

print("\n--- Overensstemmelse i samlet score ---")

print("Antal målepar:",
      len(complete_pairs))

print("Antal deltagere:",
      len({
          pair["participant_id"]
          for pair in complete_pairs
      }))

print("Antal selvundersøgelser:",
      len(all_scores))

print("Laveste score:",
      min(all_scores))

print("Højeste score:",
      max(all_scores))

print("Gennemsnitlig samlet score:",
      round(mean(all_scores), 2))

print("Gennemsnitlig score, test:",
      round(mean(test_scores), 2))

print("Gennemsnitlig score, retest:",
      round(mean(retest_scores), 2))

print("Gennemsnitlig absolut forskel:",
      round(mean(absolute_differences), 2))

print("Median absolut forskel:",
      median(absolute_differences))

print("Standardafvigelse for absolut forskel:",
      round(stdev(absolute_differences), 2))

print("Største absolutte forskel:",
      max(absolute_differences))

print("Gennemsnitlig fortegnet forskel:",
      round(mean(signed_differences), 2))

print("Identiske scores:",
      identical_scores)

print("Identiske scores i procent:",
      round(identical_percentage, 1))

# Enighed pr. undersøgelsesområde
def get_answer_value(result, question_id):

    question = result["results"].get(question_id, {})

    answer = question.get("results", {}).get("answer")

    if (
        isinstance(answer, list)
        and len(answer) == 1
        and isinstance(answer[0], dict)
        and answer[0].get("value") is not None
    ):

        try:
            return float(answer[0]["value"])

        except (ValueError, TypeError):
            return None

    return None

agreement_results = {}

total_identical = 0
total_comparisons = 0
total_missing = 0

print("\n--- Overensstemmelse i undersøgelsesområder ---")

for group_name, questions in scoring_groups.items():

    identical = 0
    comparisons = 0
    missing = 0

    for pair in valid_pairs:

        for question_id in questions:

            test_answer = get_answer_value(
                pair["test"]["result"],
                question_id
            )

            retest_answer = get_answer_value(
                pair["retest"]["result"],
                question_id
            )

            if test_answer is None or retest_answer is None:

                missing += 1
                continue

            comparisons += 1

            if test_answer == retest_answer:

                identical += 1

    agreement = (
        identical / comparisons * 100
        if comparisons > 0 else None
    )

    agreement_results[group_name] = {
        "identical": identical,
        "comparisons": comparisons,
        "missing": missing,
        "agreement": agreement
    }

    total_identical += identical
    total_comparisons += comparisons
    total_missing += missing

    print(f"\n--- {group_name} ---")

    print("Identiske besvarelser:", identical)
    print("Sammenlignelige besvarelsespar:", comparisons)
    print("Manglende besvarelsespar:", missing)

    print(
        "Procentvis enighed:",
        round(agreement, 1) if agreement is not None else "NA",
        "%"
    )

# Samlet enighed

overall_agreement = (
    total_identical / total_comparisons * 100
)

print("\n--- Samlet procentvis enighed ---")

print("Antal målepar:", len(valid_pairs))

print("Antal deltagere:", len({
    pair["participant_id"]
    for pair in valid_pairs
}))

print("Identiske besvarelser:", total_identical)

print("Sammenlignelige besvarelsespar:",
      total_comparisons)

print("Manglende besvarelsespar:", total_missing)

print("Samlet procentvis enighed:",
      round(overall_agreement, 1), "%")

# Udvikling over tid
participant_test_dates = defaultdict(set)

for (participant_id, test_date) in examinations_by_day:

    participant_test_dates[participant_id].add(test_date)

# Testdage pr. deltager

test_day_numbers = {}

for participant_id, dates in participant_test_dates.items():

    for day_number, test_date in enumerate(
        sorted(dates), start=1
    ):

        test_day_numbers[
            (participant_id, test_date)
        ] = day_number

# Scoreforskelle pr. testdag

differences_by_day = defaultdict(list)

participant_development = defaultdict(list)


for pair in sorted(
    complete_pairs,
    key=lambda pair: (
        pair["participant_id"],
        pair["date"]
    )
):

    participant_id = pair["participant_id"]

    test_day = test_day_numbers[
        (participant_id, pair["date"])
    ]

    difference = pair["absolute_difference"]

    differences_by_day[test_day].append(difference)

    participant_development[participant_id].append(
        (test_day, difference)
    )


print("\n--- Udvikling fordelt på testdag ---")

for day in range(1, 10):

    differences = differences_by_day.get(day, [])

    if differences:

        print(
            "Testdag:", day,
            "| Antal målepar:", len(differences),
            "| Gennemsnitlig absolut forskel:",
            round(mean(differences), 2)
        )

    else:

        print(
            "Testdag:", day,
            "| Antal målepar: 0",
            "| Gennemsnitlig absolut forskel: NA"
        )

# SUS-score
def calculate_sus_score(answers):
    if len(answers) != 10 or any(answer not in range(1, 6) for answer in answers):
        raise ValueError("SUS kræver ti svarværdier fra 1 til 5.")
    points = sum(answer - 1 if i % 2 == 0 else 5 - answer
                 for i, answer in enumerate(answers))
    return points * 2.5



sus_results = {}
for record in data_streams:
    data = record["measurement"]["data"]
    result = data.get("result", {})
    if data.get("status") == "submitted" and result.get("identifier") == "neuropathy_survey_sus":
        participant_id = record["studyDeploymentId"]
        previous = sus_results.get(participant_id)
        if previous is None or parse_time(result["endDate"]) > parse_time(previous["endDate"]):
            sus_results[participant_id] = result

print("\n--- SUS ---")
for participant_id, result in sus_results.items():
    answers = [get_answer_value(result, f"sus_q{i}") for i in range(1, 11)]
    if any(value is None for value in answers):
        continue
    score = calculate_sus_score(answers)
    print("SUS-score:", score)
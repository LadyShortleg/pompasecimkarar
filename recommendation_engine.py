import json
from pathlib import Path


BASE_DIR = Path(__file__).parent


def load_json(file_name):
    file_path = BASE_DIR / file_name

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def calculate_recommendations(answers):
    rules = load_json("rules.json")
    pumps = load_json("pumps.json")

    scores = {
        pump_key: 0
        for pump_key in pumps
    }

    explanations = {
        pump_key: []
        for pump_key in pumps
    }

    for question_key, answer in answers.items():
        question_rules = rules.get(question_key, {})
        answer_rules = question_rules.get(answer, {})

        for pump_key, score in answer_rules.items():
            if pump_key not in scores:
                continue

            scores[pump_key] += score

            if score > 0:
                explanations[pump_key].append(
                    f"{answer} cevabi bu pompa icin "
                    f"+{score} puan sagladi."
                )
            elif score < 0:
                explanations[pump_key].append(
                    f"{answer} cevabi bu pompa icin "
                    f"{score} puan olusturdu."
                )

    sorted_scores = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    if not sorted_scores:
        return []

    highest_score = sorted_scores[0][1]
    results = []

    for pump_key, score in sorted_scores:
        if highest_score > 0:
            suitability = round(
                max(0, score) / highest_score * 100
            )
            suitability = min(100, suitability)
        else:
            suitability = 0

        pump_data = pumps[pump_key]

        results.append(
            {
                "key": pump_key,
                "name": pump_data["name"],
                "examples": pump_data["examples"],
                "description": pump_data["description"],
                "strengths": pump_data["strengths"],
                "score": score,
                "suitability": suitability,
                "explanations": explanations[pump_key]
            }
        )

    return results


def generate_safety_warnings(answers, best_pump_key):
    safety_rules = load_json("safety_rules.json")
    warnings = []

    positive_displacement_rule = safety_rules[
        "positive_displacement"
    ]

    if best_pump_key in positive_displacement_rule["pump_keys"]:
        warnings.extend(
            positive_displacement_rule["warnings"]
        )

    centrifugal_rule = safety_rules["centrifugal"]

    if best_pump_key in centrifugal_rule["pump_keys"]:
        warnings.extend(
            centrifugal_rule["warnings"]
        )

    dry_run_answer = answers.get("dry_run_risk")
    dry_run_rule = safety_rules["dry_run"]

    if dry_run_answer in dry_run_rule["trigger_answers"]:
        warnings.extend(dry_run_rule["warnings"])

    cip_rule = safety_rules["cip"]

    if answers.get("cip_same_pump") == cip_rule["trigger_answer"]:
        warnings.extend(cip_rule["warnings"])

    backflow_answer = answers.get("backflow_risk")
    backflow_rule = safety_rules["backflow"]

    if backflow_answer in backflow_rule["trigger_answers"]:
        warnings.extend(backflow_rule["warnings"])

    return list(dict.fromkeys(warnings))
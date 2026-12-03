"""Rule-based triage suggestions for staff review."""

from flask import Blueprint, jsonify, request


triage_bp = Blueprint("triage", __name__, url_prefix="/api")


@triage_bp.post("/triage")
def triage_request():
    """Generate a triage suggestion without saving anything to the database.
    ---
    tags:
      - AI Triage
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - description
          properties:
            description:
              type: string
              example: Elderly resident needs transport to a cooling centre
    responses:
      200:
        description: Triage suggestion generated for staff review
      400:
        description: Invalid request or missing description
    """
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Send a JSON object"}), 400

    description = data.get("description")

    if not isinstance(description, str) or not description.strip():
        return jsonify({"error": "description is required"}), 400

    text = description.lower().strip()

    cooling_keywords = (
        "cooling centre",
        "cooling center",
        "cooling space",
        "cool down",
        "heat relief",
    )

    practical_keywords = (
        "shopping",
        "food delivery",
        "collect prescription",
        "prescription collection",
        "practical assistance",
        "supplies",
        "household essentials",
    )

    if any(keyword in text for keyword in cooling_keywords):
        category = "Cooling Space"
    elif any(keyword in text for keyword in practical_keywords):
        category = "Practical Assistance"
    else:
        category = "Welfare"

    high_priority_keywords = (
        "emergency",
        "urgent",
        "heatstroke",
        "unconscious",
        "collapsed",
        "difficulty breathing",
        "chest pain",
    )

    medium_priority_keywords = (
        "elderly",
        "older person",
        "living alone",
        "underlying condition",
        "no water",
        "overheating",
    )

    if any(keyword in text for keyword in high_priority_keywords):
        priority = "high"
        rationale = (
            "Potentially urgent wording was identified. "
            "The request should be reviewed promptly by staff."
        )
    elif any(keyword in text for keyword in medium_priority_keywords):
        priority = "medium"
        rationale = (
            "The description contains indicators of increased "
            "vulnerability or support needs."
        )
    else:
        priority = "low"
        rationale = (
            "No specific priority indicators were identified "
            "by the rule-based checks."
        )

    return jsonify({
        "category": category,
        "priority": priority,
        "rationale": rationale,
        "source": "rule-based-fallback",
    }), 200

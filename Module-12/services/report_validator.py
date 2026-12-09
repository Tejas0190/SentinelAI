
import json
import copy
import re

from datetime import datetime, timezone


if __package__:

    from .prompt_builder import sanitize_evidence

    from .evidence_extractor import (
        get_available_alerts,
        extract_incident_evidence
    )

    from .ollama_client import (
        generate_incident_analysis,
        OllamaClientError
    )

else:

    from prompt_builder import sanitize_evidence

    from evidence_extractor import (
        get_available_alerts,
        extract_incident_evidence
    )

    from ollama_client import (
        generate_incident_analysis,
        OllamaClientError
    )


# --------------------------------------------------
# REPORT VALIDATION CONFIGURATION
# --------------------------------------------------

REQUIRED_FIELDS = {
    "incident_title",
    "executive_summary",
    "incident_description",
    "potential_impact",
    "investigation_steps",
    "remediation_recommendations",
    "evidence_limitations",
    "analyst_review_required"
}


TEXT_FIELDS = {
    "incident_title": 200,
    "executive_summary": 1500,
    "incident_description": 2000,
    "potential_impact": 1500
}


ARRAY_FIELDS = {
    "investigation_steps": (3, 3),
    "remediation_recommendations": (3, 3),
    "evidence_limitations": (1, 7)
}


DISRUPTIVE_ACTION_PATTERN = re.compile(
    r"\b(?:block\w*|isolat\w*|disabl\w*|"
    r"quarantin\w*|disconnect\w*|terminat\w*|"
    r"shutdown|shut down)\b",
    re.IGNORECASE
)


REMEDIATION_POLICY = (
    "All disruptive remediation actions require "
    "independent analyst validation and explicit "
    "authorization before execution. AI recommendations "
    "must not be executed automatically."
)


# --------------------------------------------------
# CUSTOM VALIDATION EXCEPTION
# --------------------------------------------------

class ReportValidationError(Exception):
    pass


# --------------------------------------------------
# TEXT FIELD VALIDATION
# --------------------------------------------------

def validate_text(value, field_name, max_length):

    if not isinstance(value, str):

        raise ReportValidationError(
            f"Invalid text field: {field_name}"
        )

    value = value.strip()

    if not value:

        raise ReportValidationError(
            f"Empty text field: {field_name}"
        )

    if len(value) > max_length:

        raise ReportValidationError(
            f"Text length exceeded: {field_name}"
        )

    # Numerical evidence must originate from the database,
    # not from AI-generated narrative fields.

    if re.search(r"\d", value):

        raise ReportValidationError(
            f"Unexpected numerical content in: {field_name}"
        )

    return value


# --------------------------------------------------
# ARRAY FIELD VALIDATION
# --------------------------------------------------

def validate_array(
    value,
    field_name,
    minimum_items,
    maximum_items
):

    if not isinstance(value, list):

        raise ReportValidationError(
            f"Expected an array: {field_name}"
        )

    if not minimum_items <= len(value) <= maximum_items:

        raise ReportValidationError(
            f"Invalid number of items: {field_name}"
        )

    validated_items = []

    for index, item in enumerate(value):

        validated_item = validate_text(
            item,
            f"{field_name}[{index}]",
            500
        )

        validated_items.append(validated_item)

    return validated_items


# --------------------------------------------------
# STRUCTURAL REPORT VALIDATION
# --------------------------------------------------

def validate_report_structure(report):

    if not isinstance(report, dict):

        raise ReportValidationError(
            "Generated report must be a JSON object."
        )

    actual_fields = set(report.keys())

    missing_fields = REQUIRED_FIELDS - actual_fields

    unexpected_fields = actual_fields - REQUIRED_FIELDS

    if missing_fields:

        raise ReportValidationError(
            "The generated report is missing required fields."
        )

    if unexpected_fields:

        raise ReportValidationError(
            "The generated report contains unexpected fields."
        )

    validated_report = {}

    for field_name, max_length in TEXT_FIELDS.items():

        validated_report[field_name] = validate_text(
            report[field_name],
            field_name,
            max_length
        )

    for field_name, limits in ARRAY_FIELDS.items():

        validated_report[field_name] = validate_array(
            report[field_name],
            field_name,
            limits[0],
            limits[1]
        )

    if report["analyst_review_required"] is not True:

        raise ReportValidationError(
            "Mandatory analyst review flag is invalid."
        )

    validated_report["analyst_review_required"] = True

    return validated_report


# --------------------------------------------------
# REMEDIATION SAFETY REVIEW
# --------------------------------------------------

def review_remediation_safety(report):

    warnings = []

    for recommendation in report[
        "remediation_recommendations"
    ]:

        if DISRUPTIVE_ACTION_PATTERN.search(
            recommendation
        ):

            text = recommendation.casefold()

            validation_present = "validat" in text

            authorization_present = (
                "authoriz" in text
                or "authoris" in text
            )

            if not (
                validation_present
                and authorization_present
            ):

                warnings.append(
                    "A potentially disruptive recommendation "
                    "does not explicitly mention both analyst "
                    "validation and authorization."
                )

            else:

                warnings.append(
                    "A potentially disruptive recommendation "
                    "requires independent analyst approval."
                )

    return list(dict.fromkeys(warnings))


# --------------------------------------------------
# COMBINE VERIFIED EVIDENCE AND AI ANALYSIS
# --------------------------------------------------

def validate_generated_report(result, evidence):

    if not isinstance(result, dict):

        raise ReportValidationError(
            "Invalid reporting engine response."
        )

    if result.get("status") != "generated":

        raise ReportValidationError(
            "AI report generation was unsuccessful."
        )

    # Independently rebuild authoritative evidence.

    authoritative_evidence = sanitize_evidence(
        evidence
    )

    if (
        result.get("sanitized_evidence")
        != authoritative_evidence
    ):

        raise ReportValidationError(
            "Incident evidence consistency check failed."
        )

    validated_analysis = validate_report_structure(
        result.get("report")
    )

    safety_warnings = review_remediation_safety(
        validated_analysis
    )

    review_warnings = [
        "AI-generated interpretations require "
        "independent factual verification.",

        "A machine learning attack prediction "
        "does not establish a confirmed security breach."
    ]

    review_warnings.extend(safety_warnings)

    final_report = {

        "report_version": "1.0",

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "report_status": "Draft - Analyst Review Required",

        "validation_status": (
            "Structure and numeric policy passed"
        ),

        "authoritative_evidence": authoritative_evidence,

        "ai_analysis": validated_analysis,

        "review_warnings": review_warnings,

        "remediation_policy": REMEDIATION_POLICY,

        "performance_metrics": result.get(
            "performance_metrics", {}
        ),

        "analyst_review_required": True
    }

    return final_report


# --------------------------------------------------
# COMPLETE INCIDENT REPORT WORKFLOW
# --------------------------------------------------

def generate_validated_report(alert_id):

    evidence = extract_incident_evidence(
        alert_id
    )

    generated_result = generate_incident_analysis(
        evidence
    )

    final_report = validate_generated_report(
        generated_result,
        evidence
    )

    return final_report


# --------------------------------------------------
# CONTROLLED VALIDATION TESTS
# --------------------------------------------------

def run_validation_tests():

    valid_report = {

        "incident_title":
            "Potential Malicious Network Activity",

        "executive_summary":
            "The detection requires further investigation.",

        "incident_description":
            "The model classified network traffic "
            "as a potential attack.",

        "potential_impact":
            "Actual business impact remains unknown.",

        "investigation_steps": [
            "Review available network evidence.",
            "Correlate security event logs.",
            "Validate the original detection."
        ],

        "remediation_recommendations": [
            "Preserve available evidence.",
            "Review relevant security controls.",
            "Consider containment only after "
            "analyst validation and authorization."
        ],

        "evidence_limitations": [
            "Attack type is unknown.",
            "Affected systems are unknown."
        ],

        "analyst_review_required": True
    }

    print("=" * 60)
    print("SENTINELAI REPORT VALIDATION TESTS")
    print("=" * 60)

    validate_report_structure(valid_report)

    print("Valid report structure: PASS")

    test_cases = []

    # Test missing required field.

    invalid_report = copy.deepcopy(valid_report)

    del invalid_report["executive_summary"]

    test_cases.append(
        ("Missing required field", invalid_report)
    )

    # Test unexpected field.

    invalid_report = copy.deepcopy(valid_report)

    invalid_report["unexpected_field"] = "Invalid"

    test_cases.append(
        ("Unexpected field", invalid_report)
    )

    # Reproduce the numerical hallucination
    # observed during our actual Ollama test.

    invalid_report = copy.deepcopy(valid_report)

    invalid_report["incident_description"] = (
        "Attack probability is 6:5.93%."
    )

    test_cases.append(
        ("Malformed numerical evidence", invalid_report)
    )

    # Even correctly generated numbers must come
    # from authoritative database evidence.

    invalid_report = copy.deepcopy(valid_report)

    invalid_report["incident_description"] = (
        "Attack probability is 65.93%."
    )

    test_cases.append(
        ("AI-generated numerical evidence", invalid_report)
    )

    # Test invalid field type.

    invalid_report = copy.deepcopy(valid_report)

    invalid_report["investigation_steps"] = (
        "Investigate suspicious activity."
    )

    test_cases.append(
        ("Invalid array type", invalid_report)
    )

    # Test invalid number of investigation steps.

    invalid_report = copy.deepcopy(valid_report)

    invalid_report["investigation_steps"] = [
        "Review network evidence."
    ]

    test_cases.append(
        ("Invalid array length", invalid_report)
    )

    # Test disabled human review.

    invalid_report = copy.deepcopy(valid_report)

    invalid_report["analyst_review_required"] = False

    test_cases.append(
        ("Disabled analyst review", invalid_report)
    )

    for test_name, test_report in test_cases:

        try:

            validate_report_structure(test_report)

        except ReportValidationError:

            print(f"{test_name}: PASS")

        else:

            raise AssertionError(
                f"{test_name}: FAILED"
            )

    # Test potentially unsafe remediation advice.

    unsafe_report = copy.deepcopy(valid_report)

    unsafe_report["remediation_recommendations"][0] = (
        "Immediately disable suspicious accounts."
    )

    warnings = review_remediation_safety(
        unsafe_report
    )

    if not warnings:

        raise AssertionError(
            "Remediation safety warning test failed."
        )

    print("Remediation safety warning: PASS")

    print("\nAll controlled validation tests passed.")


# --------------------------------------------------
# LIVE INCIDENT REPORT GENERATION TEST
# --------------------------------------------------

if __name__ == "__main__":

    run_validation_tests()

    print("\n" + "=" * 60)
    print("LIVE INCIDENT REPORT VALIDATION")
    print("=" * 60)

    alerts = get_available_alerts()

    if not alerts:

        print("No security alerts available.")

        raise SystemExit(0)

    selected_alert_id = alerts[0]["id"]

    print(
        "\nSELECTED ALERT ID:",
        selected_alert_id
    )

    print("\nGenerating and validating incident report...")

    try:

        final_report = generate_validated_report(
            selected_alert_id
        )

        print("\nVALIDATED INCIDENT REPORT:\n")

        print(
            json.dumps(
                final_report,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            )
        )

        print(
            "\nReport validation completed successfully."
        )

        print(
            "Human analyst review is still required."
        )

    except (
        ReportValidationError,
        OllamaClientError,
        ValueError
    ) as error:

        print("\nREPORT VALIDATION FAILED:")

        print(str(error))

        raise SystemExit(1)

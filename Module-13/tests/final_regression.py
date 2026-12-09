
import getpass
import requests

from pathlib import Path


# ==================================================
# CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[2]

BASE_URL = "http://127.0.0.1:8001"

ORIGIN = "http://127.0.0.1:5173"

PASSED = 0

session = requests.Session()

session.trust_env = False

session.headers.update({
    "Origin": ORIGIN,
    "Accept": "application/json",
})


# ==================================================
# TEST UTILITIES
# ==================================================

def check(name, condition):

    global PASSED

    if not condition:

        raise RuntimeError(f"FAIL: {name}")

    PASSED += 1

    print(f"[PASS] {name}")


def request(method, endpoint, expected=200, **kwargs):

    response = session.request(
        method,
        BASE_URL + endpoint,
        timeout=(5, 220),
        allow_redirects=False,
        **kwargs,
    )

    if response.status_code != expected:

        raise RuntimeError(
            f"{method} {endpoint}: "
            f"Expected HTTP {expected}, "
            f"received HTTP {response.status_code}"
        )

    return response


def dashboard():

    return request(
        "GET",
        "/api/dashboard",
    ).json()


def upload(endpoint, filename, content_type):

    with filename.open("rb") as file:

        return request(
            "POST",
            endpoint,
            params={"filename": filename.name},
            headers={"Content-Type": content_type},
            data=file,
        ).json()


# ==================================================
# REGRESSION TESTS
# ==================================================

def run_tests():

    print("\nSENTINELAI FINAL REGRESSION")
    print("=" * 60)

    # 1. Authentication protection

    protected = [

        "/api/dashboard",
        "/api/analytics/history",
        "/api/analytics/intelligence",
        "/api/alerts",
        "/api/reporting/health",
        "/api/system/health",

    ]

    for endpoint in protected:

        request(
            "GET",
            endpoint,
            expected=401,
        )

        check(
            f"Unauthorized access blocked: {endpoint}",
            True,
        )


    # 2. Request origin protection

    request(
        "POST",
        "/api/auth/logout",
        expected=403,
        headers={
            "Origin": "http://untrusted.example"
        },
    )

    check("Invalid request origin rejected", True)


    # 3. Request size protection

    request(
        "POST",
        "/api/auth/login",
        expected=413,
        headers={
            "Content-Type": "application/json"
        },
        data=b"x" * 20000,
    )

    check("Oversized standard request rejected", True)


    request(
        "POST",
        "/api/detection/single",
        expected=413,
        headers={
            "Content-Type": "application/json"
        },
        data=b"x" * 2097153,
    )

    check("Oversized detection upload rejected", True)


    # Actual streamed-body enforcement

    def oversized_stream():

        for _ in range(5):

            yield b"x" * 4096


    request(
        "POST",
        "/api/auth/login",
        expected=413,
        headers={
            "Content-Type": "application/json"
        },
        data=oversized_stream(),
    )

    check("Oversized streamed request rejected", True)


    # 4. Authenticate

    username = input(
        "\nDashboard username [admin]: "
    ).strip() or "admin"

    password = getpass.getpass(
        "Dashboard password: "
    )

    try:

        request(
            "POST",
            "/api/auth/login",
            json={
                "username": username,
                "password": password,
            },
        )

    finally:

        del password

    check("Valid authentication", True)


    # 5. Infrastructure health

    health = request(
        "GET",
        "/api/system/health",
    ).json()

    check(
        "All seven infrastructure components available",
        health["overall_status"] == "healthy"
        and health["summary"]["available"] == 7,
    )


    # 6. Capture baseline

    before = dashboard()

    print("\nInitial database counts:")

    print("Predictions:", before["total_predictions"])

    print("Threats:", before["total_threats"])

    print("Open alerts:", before["open_alerts"])


    # 7. Invalid input validation

    request(
        "POST",
        "/api/detection/single",
        expected=422,
        json={
            "features": {
                "invalid_feature": 123
            }
        },
    )

    check("Invalid model features rejected", True)

    unchanged = dashboard()

    check(
        "Invalid request creates no unwanted records",
        unchanged["total_predictions"]
        == before["total_predictions"]
        and unchanged["open_alerts"]
        == before["open_alerts"],
    )


    # 8. Normal prediction

    normal = upload(
        "/api/detection/single",
        ROOT / "Module-10" / "api"
        / "test_normal_correct.json",
        "application/json",
    )

    check(
        "Normal prediction successful",
        normal["normal_records"] == 1
        and normal["alerts_created"] == 0
        and normal["results"][0]["label"] == "Normal",
    )


    # 9. Attack prediction

    attack = upload(
        "/api/detection/single",
        ROOT / "Module-10" / "api"
        / "test_attack.json",
        "application/json",
    )

    attack_record = attack["results"][0]

    alert_id = attack_record["alert_id"]

    prediction_id = attack_record["prediction_id"]

    check(
        "Attack prediction successful",
        attack["detected_threats"] == 1
        and attack_record["label"] == "Attack",
    )

    check(
        "Automatic critical alert generation",
        attack["alerts_created"] == 1
        and attack_record["severity"] == "Critical"
        and alert_id is not None,
    )


    # 10. Batch prediction

    batch = upload(
        "/api/detection/batch",
        ROOT / "Module-11" / "test_batch_10.csv",
        "text/csv",
    )

    check(
        "Batch prediction successful",
        batch["total_records"] == 10
        and batch["detected_threats"] == 8
        and batch["normal_records"] == 2
        and batch["alerts_created"] == 8,
    )


    # 11. Database persistence

    after = dashboard()

    check(
        "All 12 predictions persisted",
        after["total_predictions"]
        == before["total_predictions"] + 12,
    )

    check(
        "All nine attack predictions persisted",
        after["total_threats"]
        == before["total_threats"] + 9,
    )

    check(
        "All nine security alerts persisted",
        after["open_alerts"]
        == before["open_alerts"] + 9,
    )


    # 12. Threat History

    history = request(
        "GET",
        "/api/analytics/history",
        params={
            "search": str(prediction_id),
            "classification": "Attack",
        },
    ).json()

    check(
        "Historical attack prediction retrievable",
        any(
            row["prediction_id"] == prediction_id
            for row in history["results"]
        ),
    )


    # 13. Threat Intelligence

    analytics = request(
        "GET",
        "/api/analytics/intelligence",
    ).json()

    check(
        "Analytics totals match database",
        analytics["total_predictions"]
        == after["total_predictions"]
        and analytics["attacks"]
        == after["total_threats"],
    )

    check(
        "Seven-day timeline available",
        len(analytics["timeline"]) == 7,
    )


    # 14. Alert lifecycle protection

    status_endpoint = (
        f"/api/alerts/{alert_id}/status"
    )

    request(
        "PATCH",
        status_endpoint,
        expected=409,
        json={"status": "Resolved"},
    )

    check(
        "Direct New-to-Resolved transition blocked",
        True,
    )


    acknowledged = request(
        "PATCH",
        status_endpoint,
        json={"status": "Acknowledged"},
    ).json()

    check(
        "Alert acknowledgement successful",
        acknowledged["current_status"]
        == "Acknowledged",
    )


    # 15. AI reporting

    print("\nRunning live AI incident reporting test...")

    response = request(
        "POST",
        f"/api/reporting/alerts/{alert_id}/report",
    ).json()

    report = response["report"]

    evidence = report["authoritative_evidence"]

    check(
        "Live Qwen incident report generated",
        response["status"] == "success"
        and report["performance_metrics"]["completed"]
        is True,
    )

    check(
        "AI report evidence matches selected alert",
        evidence["incident"]["alert_id"] == alert_id
        and evidence["incident"]["prediction_id"]
        == prediction_id
        and evidence["incident"]["severity"]
        == "Critical",
    )

    check(
        "AI report probability matches stored prediction",
        abs(
            evidence["detection"]["attack_probability_percent"]
            - attack_record["attack_probability"] * 100
        ) <= 0.02,
    )

    check(
        "Mandatory analyst review retained",
        report["analyst_review_required"] is True,
    )


    # 16. Resolve the newly generated test alert

    resolved = request(
        "PATCH",
        status_endpoint,
        json={"status": "Resolved"},
    ).json()

    check(
        "Alert resolution successful",
        resolved["current_status"] == "Resolved",
    )


    request(
        "PATCH",
        status_endpoint,
        expected=409,
        json={"status": "Acknowledged"},
    )

    check(
        "Reopening resolved alert blocked",
        True,
    )


    # 17. Verify lifecycle timestamps

    alerts = request(
        "GET",
        "/api/alerts",
        params={
            "search": str(alert_id),
            "status": "Resolved",
        },
    ).json()

    saved_alert = next(
        (
            item
            for item in alerts["results"]
            if item["alert_id"] == alert_id
        ),
        None,
    )

    check(
        "Alert lifecycle timestamps persisted",
        saved_alert is not None
        and bool(saved_alert["acknowledged_at"])
        and bool(saved_alert["resolved_at"]),
    )


    # 18. Final database verification

    final = dashboard()

    check(
        "Resolution preserves prediction history",
        final["total_predictions"]
        == before["total_predictions"] + 12,
    )

    check(
        "Open alert counts correctly updated",
        final["open_alerts"]
        == before["open_alerts"] + 8,
    )


    # 19. Logout and session invalidation

    request(
        "POST",
        "/api/auth/logout",
    )

    check("Logout successful", True)

    request(
        "GET",
        "/api/dashboard",
        expected=401,
    )

    check("Logged-out session cannot access dashboard", True)


    # ==================================================
    # FINAL SUMMARY
    # ==================================================

    print("\n" + "=" * 60)

    print("SENTINELAI FINAL REGRESSION PASSED")

    print("Successful checks:", PASSED)

    print("Final predictions:", final["total_predictions"])

    print("Final threats:", final["total_threats"])

    print("Final open alerts:", final["open_alerts"])

    print("Test alert resolved:", alert_id)

    print("=" * 60)


if __name__ == "__main__":

    try:

        run_tests()

    except Exception as error:

        print(f"\n[FAILED] {error}")

        print("Successful checks before failure:", PASSED)

        raise SystemExit(1)

    finally:

        session.close()

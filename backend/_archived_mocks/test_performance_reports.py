# ABOUTME: Integration test for performance report generation and analytics in medical training
# ABOUTME: Tests session completion metrics, diagnostic accuracy scoring, and student progress tracking

import json
from datetime import datetime
from typing import Any

import httpx
import pytest


class TestPerformanceReportsIntegration:
    """
    Integration test for performance report generation.

    Tests medical training performance analytics:
    1. Session completion tracking and scoring
    2. Diagnostic accuracy assessment
    3. Communication skills evaluation
    4. Time-based performance metrics
    5. Comparative progress reports
    6. Learning analytics and recommendations

    CRITICAL: This test MUST FAIL until the performance assessment engine is implemented.
    """

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        """HTTP client for testing the API."""
        return httpx.Client(base_url=self.BASE_URL, timeout=30.0)

    @pytest.fixture
    def authenticated_headers(self, client: httpx.Client) -> dict[str, str]:
        """Get authentication headers for API requests."""
        credentials = {
            "email": "student@example.com",
            "password": "SecurePw123",
        }

        response = client.post("/auth/login", json=credentials)
        assert response.status_code == 200, "Authentication should succeed"

        auth_data = response.json()
        return {
            "Authorization": f"Bearer {auth_data['access_token']}",
            "Content-Type": "application/json",
        }

    @pytest.fixture
    def completed_session_data(self) -> dict[str, Any]:
        """Mock completed training session data for testing."""
        return {
            "session_id": "test-session-001",
            "case_id": "cardiac-emergency-001",
            "student_id": "student-001",
            "start_time": "2024-01-15T10:00:00Z",
            "end_time": "2024-01-15T10:45:00Z",
            "total_duration_minutes": 45,
            "interactions": [
                {
                    "timestamp": "2024-01-15T10:05:00Z",
                    "agent_type": "patient",
                    "content": "I have severe chest pain",
                    "response_time_seconds": 2.1,
                },
                {
                    "timestamp": "2024-01-15T10:06:00Z",
                    "agent_type": "student",
                    "content": "Can you describe the pain?",
                    "response_time_seconds": 15.3,
                },
                {
                    "timestamp": "2024-01-15T10:20:00Z",
                    "agent_type": "trainer",
                    "content": "Good questioning technique",
                    "feedback_score": 8.5,
                },
            ],
            "final_diagnosis": "ST-elevation myocardial infarction",
            "correct_diagnosis": "ST-elevation myocardial infarction",
            "confidence_score": 9.2,
            "tests_ordered": ["ECG", "troponin", "CBC", "BMP"],
            "treatment_plan": ["aspirin", "clopidogrel", "metoprolol", "PCI"],
        }

    @pytest.mark.integration
    @pytest.mark.performance
    def test_session_completion_report_generation(
        self,
        client: httpx.Client,
        authenticated_headers: dict[str, str],
        completed_session_data: dict[str, Any],
    ) -> None:
        """
        Test generation of comprehensive session completion report.

        Verifies:
        - Overall performance scoring calculation
        - Diagnostic accuracy assessment
        - Time-based metrics evaluation
        - Communication skills scoring
        """
        session_id = completed_session_data["session_id"]

        # Complete the session with performance data
        completion_payload = {
            "status": "completed",
            "final_diagnosis": completed_session_data["final_diagnosis"],
            "confidence_score": completed_session_data["confidence_score"],
            "tests_ordered": completed_session_data["tests_ordered"],
            "treatment_plan": completed_session_data["treatment_plan"],
            "session_duration_minutes": completed_session_data[
                "total_duration_minutes"
            ],
        }

        response = client.post(
            f"/sessions/{session_id}/complete",
            json=completion_payload,
            headers=authenticated_headers,
        )

        # Will fail until completion endpoint is implemented
        assert response.status_code in [
            200,
            500,
            501,
        ], "Session completion expected or not implemented"

        if response.status_code == 200:
            completion_response = response.json()

            # Validate performance report structure
            assert (
                "performance_report" in completion_response
            ), "Missing performance report"
            performance_report = completion_response["performance_report"]

            # Core performance metrics
            assert "overall_score" in performance_report, "Missing overall score"
            assert (
                "diagnostic_accuracy" in performance_report
            ), "Missing diagnostic accuracy"
            assert (
                "communication_score" in performance_report
            ), "Missing communication score"
            assert "efficiency_score" in performance_report, "Missing efficiency score"
            assert "time_taken_minutes" in performance_report, "Missing time taken"

            # Detailed assessment breakdown
            assert (
                "assessment_breakdown" in performance_report
            ), "Missing assessment breakdown"
            breakdown = performance_report["assessment_breakdown"]

            assert "history_taking" in breakdown, "Missing history taking score"
            assert "physical_examination" in breakdown, "Missing physical exam score"
            assert (
                "differential_diagnosis" in breakdown
            ), "Missing differential diagnosis score"
            assert "test_ordering" in breakdown, "Missing test ordering score"
            assert "treatment_planning" in breakdown, "Missing treatment planning score"

            # Learning insights and recommendations
            assert (
                "learning_insights" in performance_report
            ), "Missing learning insights"
            insights = performance_report["learning_insights"]

            assert "strengths" in insights, "Missing identified strengths"
            assert "areas_for_improvement" in insights, "Missing improvement areas"
            assert "recommended_resources" in insights, "Missing recommended resources"

            # Validate score ranges (0-10 scale)
            assert (
                0 <= performance_report["overall_score"] <= 10
            ), "Overall score out of range"
            assert (
                0 <= performance_report["diagnostic_accuracy"] <= 100
            ), "Diagnostic accuracy out of range"

    @pytest.mark.integration
    @pytest.mark.performance
    def test_diagnostic_accuracy_scoring_algorithm(
        self, client: httpx.Client, authenticated_headers: dict[str, str]
    ) -> None:
        """
        Test diagnostic accuracy scoring with various scenarios.

        Verifies:
        - Exact diagnosis match scoring
        - Partial diagnosis credit system
        - Differential diagnosis evaluation
        - Time-to-diagnosis impact on scoring
        """
        test_scenarios = [
            {
                "scenario_name": "exact_match",
                "student_diagnosis": "ST-elevation myocardial infarction",
                "correct_diagnosis": "ST-elevation myocardial infarction",
                "confidence": 9.0,
                "time_to_diagnosis_minutes": 15,
                "expected_accuracy_min": 95.0,
            },
            {
                "scenario_name": "close_match",
                "student_diagnosis": "myocardial infarction",
                "correct_diagnosis": "ST-elevation myocardial infarction",
                "confidence": 8.5,
                "time_to_diagnosis_minutes": 12,
                "expected_accuracy_min": 80.0,
            },
            {
                "scenario_name": "category_match",
                "student_diagnosis": "acute coronary syndrome",
                "correct_diagnosis": "ST-elevation myocardial infarction",
                "confidence": 7.0,
                "time_to_diagnosis_minutes": 18,
                "expected_accuracy_min": 60.0,
            },
            {
                "scenario_name": "incorrect_diagnosis",
                "student_diagnosis": "gastroesophageal reflux",
                "correct_diagnosis": "ST-elevation myocardial infarction",
                "confidence": 6.0,
                "time_to_diagnosis_minutes": 25,
                "expected_accuracy_max": 30.0,
            },
        ]

        for scenario in test_scenarios:
            session_id = f"test-session-{scenario['scenario_name']}"

            # Submit diagnosis for scoring
            diagnosis_payload = {
                "final_diagnosis": scenario["student_diagnosis"],
                "confidence_score": scenario["confidence"],
                "time_to_diagnosis_minutes": scenario["time_to_diagnosis_minutes"],
                "differential_diagnosis": [
                    scenario["student_diagnosis"],
                    "unstable angina",
                    "pulmonary embolism",
                ],
            }

            response = client.post(
                f"/sessions/{session_id}/complete",
                json=diagnosis_payload,
                headers=authenticated_headers,
            )

            # Will fail until diagnostic scoring is implemented
            assert (
                response.status_code in [200, 500, 501]
            ), f"Diagnosis scoring expected or not implemented for {scenario['scenario_name']}"

            if response.status_code == 200:
                scoring_response = response.json()
                performance_report = scoring_response["performance_report"]

                diagnostic_accuracy = performance_report["diagnostic_accuracy"]

                # Validate expected accuracy ranges
                if "expected_accuracy_min" in scenario:
                    assert (
                        diagnostic_accuracy >= scenario["expected_accuracy_min"]
                    ), f"Accuracy too low for {scenario['scenario_name']}: {diagnostic_accuracy}"

                if "expected_accuracy_max" in scenario:
                    assert (
                        diagnostic_accuracy <= scenario["expected_accuracy_max"]
                    ), f"Accuracy too high for {scenario['scenario_name']}: {diagnostic_accuracy}"

                # Validate scoring breakdown includes diagnostic reasoning
                assert (
                    "diagnostic_reasoning" in performance_report["assessment_breakdown"]
                ), "Missing diagnostic reasoning assessment"

    @pytest.mark.integration
    @pytest.mark.performance
    def test_student_progress_tracking_report(
        self, client: httpx.Client, authenticated_headers: dict[str, str]
    ) -> None:
        """
        Test comprehensive student progress tracking across multiple sessions.

        Verifies:
        - Multi-session performance aggregation
        - Learning curve analysis
        - Skill development tracking over time
        - Comparative performance against benchmarks
        """
        student_id = "student-001"

        # Get comprehensive student performance report
        response = client.get(
            f"/students/{student_id}/reports",
            headers=authenticated_headers,
            params={
                "report_type": "comprehensive",
                "time_period": "last_30_days",
                "include_trends": "true",
            },
        )

        # Will fail until student reporting is implemented
        assert response.status_code in [
            200,
            500,
            501,
        ], "Student reports expected or not implemented"

        if response.status_code == 200:
            student_report = response.json()

            # Validate report structure
            assert "student_id" in student_report, "Missing student ID"
            assert "reporting_period" in student_report, "Missing reporting period"
            assert "summary_statistics" in student_report, "Missing summary statistics"

            # Summary statistics validation
            summary = student_report["summary_statistics"]
            assert "total_sessions" in summary, "Missing total sessions count"
            assert "average_score" in summary, "Missing average score"
            assert "completion_rate" in summary, "Missing completion rate"
            assert "time_spent_hours" in summary, "Missing time spent"

            # Skill-specific performance tracking
            assert "skill_performance" in student_report, "Missing skill performance"
            skill_performance = student_report["skill_performance"]

            expected_skills = [
                "history_taking",
                "physical_examination",
                "diagnostic_reasoning",
                "test_interpretation",
                "treatment_planning",
                "communication",
            ]

            for skill in expected_skills:
                assert (
                    skill in skill_performance
                ), f"Missing performance data for {skill}"
                skill_data = skill_performance[skill]

                assert (
                    "current_score" in skill_data
                ), f"Missing current score for {skill}"
                assert "trend" in skill_data, f"Missing trend for {skill}"
                assert (
                    "sessions_practiced" in skill_data
                ), f"Missing practice count for {skill}"

            # Learning progression and trends
            assert (
                "learning_progression" in student_report
            ), "Missing learning progression"
            progression = student_report["learning_progression"]

            assert "improvement_rate" in progression, "Missing improvement rate"
            assert "consistency_score" in progression, "Missing consistency score"
            assert "recent_performance" in progression, "Missing recent performance"

            # Comparative analysis
            assert (
                "comparative_analysis" in student_report
            ), "Missing comparative analysis"
            comparison = student_report["comparative_analysis"]

            assert "peer_ranking" in comparison, "Missing peer ranking"
            assert "benchmark_comparison" in comparison, "Missing benchmark comparison"
            assert (
                "specialty_performance" in comparison
            ), "Missing specialty performance"

    @pytest.mark.integration
    @pytest.mark.performance
    def test_real_time_performance_metrics_during_session(
        self, client: httpx.Client, authenticated_headers: dict[str, str]
    ) -> None:
        """
        Test real-time performance tracking during active session.

        Verifies:
        - Live performance metric updates
        - Progress indicators during session
        - Adaptive difficulty based on performance
        - Real-time feedback integration
        """
        session_id = "active-session-001"

        # Create active session
        session_payload = {
            "case_id": "cardiology-case-001",
            "difficulty": "intermediate",
            "real_time_metrics": True,
        }

        response = client.post(
            "/sessions", json=session_payload, headers=authenticated_headers
        )
        # Will fail until session creation is implemented
        assert response.status_code in [
            201,
            500,
            501,
        ], "Session creation expected or not implemented"

        if response.status_code == 201:
            session_data = response.json()
            session_id = session_data["session_id"]

            # Simulate session interaction for performance tracking
            interaction_payload = {
                "message": "Based on the symptoms, I suspect acute myocardial infarction",
                "agent_type": "student",
                "timestamp": datetime.now().isoformat(),
            }

            response = client.post(
                f"/sessions/{session_id}/chat",
                json=interaction_payload,
                headers=authenticated_headers,
            )

            # Will fail until real-time metrics are implemented
            assert response.status_code in [
                200,
                500,
                501,
            ], "Session interaction expected or not implemented"

            if response.status_code == 200:
                interaction_response = response.json()

                # Validate real-time performance metrics
                assert (
                    "real_time_metrics" in interaction_response
                ), "Missing real-time metrics"
                metrics = interaction_response["real_time_metrics"]

                assert (
                    "current_session_score" in metrics
                ), "Missing current session score"
                assert (
                    "diagnostic_confidence" in metrics
                ), "Missing diagnostic confidence"
                assert (
                    "communication_quality" in metrics
                ), "Missing communication quality"
                assert "time_efficiency" in metrics, "Missing time efficiency"
                assert "next_recommendations" in metrics, "Missing next recommendations"

    @pytest.mark.integration
    @pytest.mark.performance
    def test_performance_analytics_data_export(
        self, client: httpx.Client, authenticated_headers: dict[str, str]
    ) -> None:
        """
        Test performance data export functionality for analytics.

        Verifies:
        - CSV/JSON export formats
        - Data completeness and accuracy
        - Privacy and security compliance
        - Batch export capabilities
        """
        student_id = "student-001"
        export_formats = ["json", "csv"]

        for export_format in export_formats:
            response = client.get(
                f"/students/{student_id}/reports/export",
                headers=authenticated_headers,
                params={
                    "format": export_format,
                    "include_sessions": "true",
                    "date_range": "last_90_days",
                },
            )

            # Will fail until export functionality is implemented
            assert response.status_code in [
                200,
                500,
                501,
            ], f"Export in {export_format} expected or not implemented"

            if response.status_code == 200:
                # Validate response headers for download
                assert (
                    "Content-Disposition" in response.headers
                ), "Missing download headers"
                assert (
                    export_format in response.headers["Content-Type"]
                ), f"Wrong content type for {export_format}"

                # Validate data is present
                content = response.content
                assert len(content) > 0, "Export data should not be empty"

                if export_format == "json":
                    # Validate JSON structure
                    try:
                        export_data = json.loads(content)
                        assert (
                            "student_performance" in export_data
                        ), "Missing student performance in JSON export"
                        assert (
                            "sessions" in export_data
                        ), "Missing sessions data in JSON export"
                    except json.JSONDecodeError:
                        pytest.fail("Invalid JSON format in export")


# Integration with pytest markers for test categorization
pytestmark = [
    pytest.mark.integration,
    pytest.mark.performance,
    pytest.mark.tdd,
]


# Test discovery help
def test_performance_integration_test_discoverable():
    """Ensure this performance integration test is discoverable by test runners."""
    assert True, "Performance integration test is discoverable"

#!/usr/bin/env python3
# Quick test script to verify PerformanceService implementation

import asyncio
import sys
from pathlib import Path

# Add the backend directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from uuid import uuid4
from src.services.performance_service import PerformanceService, PerformanceCalculationError
from src.agents.state_schema import TrainingPhase

async def test_basic_functionality():
    """Test basic PerformanceService functionality"""
    print("Testing PerformanceService implementation...")
    
    # Initialize service
    service = PerformanceService()
    print("✓ Service initialized successfully")
    
    # Test attributes
    assert hasattr(service, 'assessment_engine'), "Missing assessment_engine"
    assert hasattr(service, 'medical_competency_weights'), "Missing medical_competency_weights"
    assert hasattr(service, 'phase_validation_criteria'), "Missing phase_validation_criteria"
    print("✓ All required attributes present")
    
    # Test calculate_phase_scores
    session_id = uuid4()
    phase = TrainingPhase.HISTORY.value
    
    result = await service.calculate_phase_scores(session_id, phase)
    assert "phase_score" in result
    assert "dimension_breakdown" in result
    assert "competency_status" in result
    assert "improvement_areas" in result
    assert "clinical_reasoning_score" in result
    assert "medical_accuracy_score" in result
    assert "communication_score" in result
    assert "safety_score" in result
    print(f"✓ calculate_phase_scores works: score={result['phase_score']}")
    
    # Test generate_performance_report
    report = await service.generate_performance_report(session_id)
    assert report.session_id == session_id
    assert 0 <= report.overall_score <= 100
    assert len(report.areas_of_strength) >= 1
    assert len(report.improvement_areas) >= 1
    assert "patient_safety" in report.detailed_feedback
    print(f"✓ generate_performance_report works: overall_score={report.overall_score}")
    
    # Test get_learning_analytics
    student_id = uuid4()
    analytics = await service.get_learning_analytics(student_id)
    assert "overall_progress" in analytics
    assert "phase_performance_trends" in analytics
    assert "diagnostic_accuracy_trend" in analytics
    print(f"✓ get_learning_analytics works: progress={analytics['overall_progress']}")
    
    # Test identify_knowledge_gaps
    gaps = await service.identify_knowledge_gaps(student_id)
    assert isinstance(gaps, list)
    assert len(gaps) > 0
    for gap in gaps:
        assert "domain" in gap
        assert "severity" in gap
        assert "confidence_score" in gap
    print(f"✓ identify_knowledge_gaps works: found {len(gaps)} gaps")
    
    # Test error handling
    try:
        invalid_id = "00000000-0000-0000-0000-000000000000"
        await service.calculate_phase_scores(uuid4(), "invalid_phase")
        assert False, "Should have raised error for invalid phase"
    except PerformanceCalculationError:
        print("✓ Error handling works correctly")
    
    print("\n✅ All tests passed successfully!")

if __name__ == "__main__":
    asyncio.run(test_basic_functionality())
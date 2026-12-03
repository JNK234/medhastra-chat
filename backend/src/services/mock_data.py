# ABOUTME: Mock data for MVP testing without authentication
# ABOUTME: Provides sample medical specialties, cases, and sessions

from uuid import uuid4
from datetime import datetime
from ..models.medical_case import DifficultyLevel

# Mock Specialties
MOCK_SPECIALTIES = [
    {
        "id": str(uuid4()),
        "name": "Cardiology",
        "description": "Heart and cardiovascular system disorders",
        "icon": "heart",
        "color": "#FF0000",
        "is_active": True,
        "created_at": datetime.utcnow(),
        "cases_count": 5
    },
    {
        "id": str(uuid4()),
        "name": "Emergency Medicine",
        "description": "Acute and urgent medical conditions",
        "icon": "alert-circle",
        "color": "#FFA500",
        "is_active": True,
        "created_at": datetime.utcnow(),
        "cases_count": 8
    },
    {
        "id": str(uuid4()),
        "name": "Neurology",
        "description": "Brain and nervous system disorders",
        "icon": "brain",
        "color": "#800080",
        "is_active": True,
        "created_at": datetime.utcnow(),
        "cases_count": 6
    },
    {
        "id": str(uuid4()),
        "name": "Pediatrics",
        "description": "Child and adolescent medicine",
        "icon": "baby",
        "color": "#00CED1",
        "is_active": True,
        "created_at": datetime.utcnow(),
        "cases_count": 7
    },
    {
        "id": str(uuid4()),
        "name": "Internal Medicine",
        "description": "Adult internal organ systems",
        "icon": "clipboard-list",
        "color": "#4169E1",
        "is_active": True,
        "created_at": datetime.utcnow(),
        "cases_count": 10
    }
]

# Mock Cases
def generate_mock_cases():
    cases = []
    case_templates = [
        {
            "title": "Chest Pain in Emergency Department",
            "description": "45-year-old male presents with acute onset chest pain",
            "chief_complaint": "Severe chest pain for 2 hours",
            "difficulty": "intermediate",
            "specialty_idx": 0,  # Cardiology
            "duration": 45,
            "objectives": ["Assess cardiac risk factors", "Order appropriate tests", "Provide initial management"]
        },
        {
            "title": "Pediatric Fever and Rash",
            "description": "3-year-old with high fever and spreading rash",
            "chief_complaint": "Fever and rash for 3 days",
            "difficulty": "beginner",
            "specialty_idx": 3,  # Pediatrics
            "duration": 30,
            "objectives": ["Differential diagnosis of pediatric rashes", "Identify warning signs", "Parent counseling"]
        },
        {
            "title": "Acute Stroke Management",
            "description": "68-year-old woman with sudden onset weakness",
            "chief_complaint": "Right-sided weakness and slurred speech",
            "difficulty": "advanced",
            "specialty_idx": 2,  # Neurology
            "duration": 60,
            "objectives": ["Recognize stroke symptoms", "Time-critical interventions", "Thrombolysis decision"]
        },
        {
            "title": "Diabetic Emergency",
            "description": "55-year-old diabetic found confused",
            "chief_complaint": "Confusion and altered mental status",
            "difficulty": "intermediate",
            "specialty_idx": 1,  # Emergency Medicine
            "duration": 40,
            "objectives": ["Blood glucose management", "Identify complications", "Emergency stabilization"]
        },
        {
            "title": "Hypertensive Crisis",
            "description": "62-year-old with severe headache and high BP",
            "chief_complaint": "Severe headache, BP 220/120",
            "difficulty": "advanced",
            "specialty_idx": 4,  # Internal Medicine
            "duration": 50,
            "objectives": ["Rapid BP control", "End-organ assessment", "Medication selection"]
        }
    ]

    for template in case_templates:
        specialty = MOCK_SPECIALTIES[template["specialty_idx"]]
        case = {
            "id": str(uuid4()),
            "title": template["title"],
            "description": template["description"],
            "specialty_id": specialty["id"],
            "specialty_name": specialty["name"],
            "difficulty_level": template["difficulty"],
            "estimated_duration_minutes": template["duration"],
            "learning_objectives": template["objectives"],
            "patient_demographics": {
                "age": 45,
                "gender": "male",
                "occupation": "office worker"
            },
            "chief_complaint": template["chief_complaint"],
            "is_completed": False,
            "completion_rate": 0.65,
            "completion_status": "not_completed",
            "created_at": datetime.utcnow()
        }
        cases.append(case)

    return cases

MOCK_CASES = generate_mock_cases()

def get_mock_specialties():
    """Return mock specialties for MVP"""
    return MOCK_SPECIALTIES

def get_mock_cases(specialty_id=None, difficulty=None):
    """Return mock cases with optional filtering"""
    cases = MOCK_CASES.copy()

    if specialty_id:
        cases = [c for c in cases if c["specialty_id"] == specialty_id]

    if difficulty:
        cases = [c for c in cases if c["difficulty_level"] == difficulty]

    return cases

def get_mock_case_by_id(case_id):
    """Return a specific mock case"""
    for case in MOCK_CASES:
        if case["id"] == case_id:
            return case
    return None

def create_mock_session(case_id, user_id):
    """Create a mock training session"""
    case = get_mock_case_by_id(case_id)
    if not case:
        return None

    return {
        "id": str(uuid4()),
        "student_id": user_id,
        "case_id": case_id,
        "case_title": case["title"],
        "status": "in_progress",
        "current_phase": "history_collection",
        "phases_completed": [],
        "score": 0,
        "feedback": [],
        "started_at": datetime.utcnow(),
        "completed_at": None,
        "duration_minutes": 0
    }
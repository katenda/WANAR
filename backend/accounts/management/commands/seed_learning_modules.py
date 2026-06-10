from django.core.management.base import BaseCommand

from accounts.data.quizzes import QUIZZES_BY_ORDER
from accounts.models import LearningModule

MODULES = [
    {
        "order": 1,
        "source_type": "fundamentals",
        "title": "Welcome & Your Role as a Caregiver",
        "summary": "Learn what caregivers do, professional boundaries, and how WA training prepares you for the NAR exam.",
        "objectives": [
            "Describe the caregiver role on the care team",
            "Explain why official DSHS curriculum matters for certification",
        ],
        "teach_notes": (
            "Start warm and encouraging. This is lesson 1 — set expectations that you will guide them "
            "book by book through Fundamentals, Mental Health, and Dementia."
        ),
        "suggested_questions": [
            "What is a caregiver's role on the care team?",
            "What does NAR certification mean in Washington State?",
        ],
    },
    {
        "order": 2,
        "source_type": "fundamentals",
        "title": "Person-Centered Care",
        "summary": "Discover how to honor client choice, dignity, and independence — the heart of WA caregiving.",
        "objectives": [
            "Define person-centered care",
            "Contrast power over vs power with",
            "Support client self-determination",
        ],
        "teach_notes": "Use everyday examples (dressing, meal choices). Ask if they can think of a situation at home.",
        "suggested_questions": [
            "What is person-centered care?",
            "What is the difference between power over and power with?",
        ],
    },
    {
        "order": 3,
        "source_type": "fundamentals",
        "title": "Activities of Daily Living (ADLs)",
        "summary": "Bathing, dressing, eating, mobility — how to assist safely while promoting independence.",
        "objectives": [
            "Assist with bathing and personal hygiene safely",
            "Support eating and nutrition needs",
            "Use proper body mechanics for transfers",
        ],
        "teach_notes": "Emphasize safety and dignity. Walk through one ADL step-by-step.",
        "suggested_questions": [
            "How should a caregiver assist with bathing?",
            "What are safe lifting and transfer techniques?",
        ],
    },
    {
        "order": 4,
        "source_type": "fundamentals",
        "title": "Safety & Infection Control",
        "summary": "Standard precautions, fall prevention, and keeping clients and yourself safe.",
        "objectives": [
            "Apply standard precautions",
            "Identify fall risk factors",
            "Respond to common safety emergencies",
        ],
        "teach_notes": "Connect each rule to exam-style scenarios. Reinforce hand hygiene.",
        "suggested_questions": [
            "What are standard precautions for infection control?",
            "How do you prevent falls in a care setting?",
        ],
    },
    {
        "order": 5,
        "source_type": "fundamentals",
        "title": "Documentation, Rights & Abuse Prevention",
        "summary": "Client rights, mandatory reporting, accurate documentation, and professional boundaries.",
        "objectives": [
            "List fundamental client rights",
            "Recognize signs of abuse and neglect",
            "Document observations accurately",
        ],
        "teach_notes": "Mandatory reporting is exam-critical. Be clear and factual.",
        "suggested_questions": [
            "What are a client's rights in a care setting?",
            "What must a caregiver report as suspected abuse?",
        ],
    },
    {
        "order": 6,
        "source_type": "mental_health",
        "title": "Mental Health Basics",
        "summary": "How mental health affects older adults and your role in observing and reporting changes.",
        "objectives": [
            "Recognize that mental health is part of whole-person care",
            "Observe and report behavioral changes",
            "Maintain therapeutic communication",
        ],
        "teach_notes": "Transition from Fundamentals to Mental Health book. Normalize seeking help.",
        "suggested_questions": [
            "Why is mental health important in caregiving?",
            "What should you report about a client's mood changes?",
        ],
    },
    {
        "order": 7,
        "source_type": "mental_health",
        "title": "Depression & Anxiety",
        "summary": "Signs of depression and anxiety in elderly residents and how caregivers can support clients.",
        "objectives": [
            "Identify signs of depression in older adults",
            "Recognize anxiety symptoms",
            "Use supportive communication techniques",
        ],
        "teach_notes": "Never diagnose — observe and report. Give empathetic response examples.",
        "suggested_questions": [
            "What are signs of depression in elderly residents?",
            "What are anxiety disorders in older adults?",
        ],
    },
    {
        "order": 8,
        "source_type": "mental_health",
        "title": "Serious Mental Illness & Psychosis",
        "summary": "Bipolar disorder, schizophrenia, and communicating with someone experiencing psychosis.",
        "objectives": [
            "Understand bipolar disorder basics",
            "Support clients during manic or psychotic episodes",
            "Stay calm and avoid arguing with delusions",
        ],
        "teach_notes": "Safety first. Short clear sentences when communicating during psychosis.",
        "suggested_questions": [
            "How do you communicate with someone experiencing psychosis?",
            "What is bipolar disorder?",
        ],
    },
    {
        "order": 9,
        "source_type": "dementia",
        "title": "Understanding Dementia",
        "summary": "What dementia is, how it progresses, and how it differs from normal aging.",
        "objectives": [
            "Define dementia and common types",
            "Describe stages of progression",
            "Adjust expectations as abilities change",
        ],
        "teach_notes": "Begin Dementia Level 1 track. Use respectful, person-first language.",
        "suggested_questions": [
            "What is dementia and how does it progress?",
            "How is dementia different from normal aging?",
        ],
    },
    {
        "order": 10,
        "source_type": "dementia",
        "title": "Communicating with Dementia",
        "summary": "Techniques for clear, calm communication as memory and language change.",
        "objectives": [
            "Use simple, concrete language",
            "Validate feelings instead of correcting",
            "Reduce distractions during conversations",
        ],
        "teach_notes": "Role-play a short exchange. Praise patience and tone of voice.",
        "suggested_questions": [
            "How should you communicate with someone who has dementia?",
            "What is validation therapy?",
        ],
    },
    {
        "order": 11,
        "source_type": "dementia",
        "title": "Behaviors, Sundowning & Exam Review",
        "summary": "Respond to challenging behaviors, understand sundowning, and wrap up your study path.",
        "objectives": [
            "Respond safely to challenging dementia behaviors",
            "Explain sundowning and coping strategies",
            "Review weak topics before the NAR exam",
        ],
        "teach_notes": "Final lesson — celebrate progress. Offer exam review tips and practice questions.",
        "suggested_questions": [
            "What is sundowning?",
            "How should you respond to challenging dementia behaviors?",
        ],
    },
]


class Command(BaseCommand):
    help = "Seed the guided learning path modules."

    def handle(self, *args, **options):
        created = 0
        updated = 0
        for data in MODULES:
            order = data["order"]
            defaults = {k: v for k, v in data.items() if k != "order"}
            defaults["quiz_questions"] = QUIZZES_BY_ORDER.get(order, [])
            _, was_created = LearningModule.objects.update_or_create(
                order=order,
                defaults=defaults,
            )
            if was_created:
                created += 1
            else:
                updated += 1
        self.stdout.write(
            self.style.SUCCESS(f"Learning modules: {created} created, {updated} updated.")
        )

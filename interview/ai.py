import os
import traceback
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
MODEL = 'gemini-flash-lite-latest'

# Change this one word: 'easy' or 'normal'
LEVEL = 'easy'

# Used only if Gemini fails, so the interview never gets stuck
BACKUP_QUESTIONS = [
    'Tell me about yourself.',
    'What is a variable in programming?',
    'What is the difference between a list and a tuple in Python?',
    'What is a primary key in a database?',
    'Can you tell me about one project you have built?',
    'Which tools or technologies did you use in that project?',
    'What are your strengths?',
]


def generate_questions(resume_text, level='easy', count=7):
    if LEVEL == 'easy':
        steps = (
            "1. EASY: a very basic concept question from the candidate's skills.\n"
            "2. EASY: another very basic concept question from the candidate's skills.\n"
            "3. EASY: a simple question about what one project does.\n"
            "4. EASY: a question about which tools or technologies were used in that project.\n"
            "5. EASY: a very simple logic question, such as how to add two numbers.\n"
            "6. HR: a question about strengths or hobbies.\n"
        )
    else:
        steps = (
            "1. EASY: a basic concept question from the candidate's skills.\n"
            "2. MODERATE: a concept question from the candidate's skills.\n"
            "3. MODERATE: a question about one project in the resume.\n"
            "4. MODERATE: a question about the candidate's own role in that project.\n"
            "5. SLIGHTLY HARD: a simple logic question that can be answered by speaking.\n"
            "6. HR: a question about strengths, teamwork or a challenge faced.\n"
        )

    prompt = (
        "You are a friendly interviewer. The candidate is a fresher, "
        "so keep every question simple, short, and only one sentence long. "
        "Read this resume and write exactly 6 interview questions in this order:\n"
        + steps +
        "Write only the questions, one per line, without numbers, level names or extra text.\n\n"
        "Resume:\n" + resume_text[:6000]
    )

    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        text = response.text or ''
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        if len(lines) < 6:
            raise ValueError('Gemini gave too few questions: ' + text[:300])
        # The first question is always the same, like in a real interview
        return ['Tell me about yourself.'] + lines[:6]
    except Exception:
        # Show the real error in the terminal, then use backup questions
        traceback.print_exc()
        print('----- VIVA: Gemini failed, using backup questions -----')
        return BACKUP_QUESTIONS
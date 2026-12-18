import json
import time
from google.genai import types
from .ai import client

# If the first model is busy, we try the second one
MODELS = ['gemini-flash-lite-latest', 'gemini-flash-latest']


def evaluate_answers(pairs):
    # pairs = a list of (question, answer). We return marks for each answer.
    text = ''
    number = 1
    for question, answer in pairs:
        text = text + 'Q' + str(number) + ': ' + question + '\n'
        text = text + 'Answer ' + str(number) + ': ' + answer + '\n\n'
        number = number + 1

    prompt = (
        "You are a fair interviewer checking a fresher's spoken answers. "
        "For each answer give marks from 0 to 10 for: correctness, technical, "
        "communication, grammar and clarity. "
        "Technical means depth of technical knowledge. "
        "The answers come from speech-to-text, so ignore small spelling mistakes. "
        "If the answer is '(no answer)', give 0 for everything. "
        "Also write one short feedback sentence with a tip to improve. "
        "Reply ONLY with a JSON list, one item per answer, like this: "
        '[{"correctness": 7, "technical": 6, "communication": 8, '
        '"grammar": 7, "clarity": 7, "feedback": "Good answer, add an example."}]\n\n'
        + text
    )

    # Try each model two times
    for model in MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type='application/json'),
                )
                results = json.loads(response.text)
                if len(results) != len(pairs):
                    raise ValueError('Wrong number of results')
                return results
            except Exception as error:
                print('VIVA: evaluation failed with', model, '-', str(error)[:120])
                time.sleep(2)

    # Everything failed: give zero marks 
    
    empty = {'correctness': 0, 'technical': 0, 'communication': 0,
             'grammar': 0, 'clarity': 0, 'feedback': 'Could not evaluate this answer.'}
    return [empty for item in pairs]
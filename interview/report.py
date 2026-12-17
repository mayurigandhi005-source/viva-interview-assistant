from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import Interview, Answer, Evaluation
from .evaluate import evaluate_answers


# Turn any value into a whole number from 0 to 10
def clean_mark(value):
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError):
        number = 0
    return max(0, min(10, number))


# Marks for how quickly the student answered (10 = fast, 5 = slow)
def time_marks(answer):
    if answer.transcript_text == '(no answer)':
        return 0
    seconds = answer.response_time_sec or 0
    if seconds <= 30:
        return 10
    if seconds <= 50:
        return 7
    return 5


@login_required(login_url='login')
def result_view(request, interview_id):
    interview = get_object_or_404(Interview, id=interview_id, user=request.user)
    answers = Answer.objects.filter(question__interview=interview).order_by('question__order_no')

    # 1. Find the answers that have no marks yet
    waiting = []
    for answer in answers:
        if not Evaluation.objects.filter(answer=answer).exists():
            waiting.append(answer)

    # 2. Ask Gemini to give marks for them
    busy = False
    if waiting:
        pairs = []
        for answer in waiting:
            pairs.append((answer.question.question_text, answer.transcript_text))
        results = evaluate_answers(pairs)

        # If Gemini failed for all of them, do not save zeros
        failed = True
        for r in results:
            if r.get('feedback') != 'Could not evaluate this answer.':
                failed = False
        if failed:
            busy = True
        else:
            for answer, r in zip(waiting, results):
                c = clean_mark(r.get('correctness'))
                t = clean_mark(r.get('technical'))
                co = clean_mark(r.get('communication'))
                g = clean_mark(r.get('grammar'))
                cl = clean_mark(r.get('clarity'))
                tm = time_marks(answer)
                Evaluation.objects.create(
                    answer=answer,
                    correctness_marks=c,
                    technical_marks=t,
                    communication_marks=co,
                    grammar_pronunciation_marks=g,
                    clarity_marks=cl,
                    response_time_marks=tm,
                    total_marks=c + t + co + g + cl + tm,
                    feedback=r.get('feedback', ''),
                )

    # 3. Collect everything to show on the page
    rows = []
    total = 0
    for answer in answers:
        evaluation = Evaluation.objects.filter(answer=answer).first()
        if evaluation:
            total = total + evaluation.total_marks
        rows.append({'question': answer.question, 'answer': answer, 'evaluation': evaluation})

    maximum = len(rows) * 60
    percent = 0
    if maximum > 0:
        percent = round(total * 100 / maximum)

    # 4. Mark the interview as completed
    if not busy and interview.status != 'completed':
        interview.status = 'completed'
        interview.ended_at = timezone.now()
        interview.save()

    return render(request, 'interview/result.html', {
        'interview': interview,
        'rows': rows,
        'total': total,
        'maximum': maximum,
        'percent': percent,
        'busy': busy,
    })
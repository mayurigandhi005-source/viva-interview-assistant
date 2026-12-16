import pdfplumber
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Profile, Resume, Interview, Question
from .ai import generate_questions


# Home page: just show the page
def home(request):
    return render(request, 'interview/home.html')


# Register page
def register_view(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role')

        if User.objects.filter(username=email).exists():
            messages.error(request, 'This email is already registered.')
            return redirect('register')

        user = User.objects.create_user(username=email, email=email,
                                        password=password, first_name=name)
        Profile.objects.create(user=user, role=role)

        messages.success(request, 'Account created. Please login.')
        return redirect('login')

    return render(request, 'interview/register.html')


# Login page
def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        user = authenticate(request, username=email, password=password)

        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Wrong email or password.')
            return redirect('login')

    return render(request, 'interview/login.html')


# Logout
def logout_view(request):
    logout(request)
    return redirect('home')


# Dashboard: only for logged-in users
@login_required(login_url='login')
def dashboard_view(request):
    profile, created = Profile.objects.get_or_create(
        user=request.user, defaults={'role': 'student'})
    return render(request, 'interview/dashboard.html', {'profile': profile})


# Resume upload: save the PDF, read its text, ask AI for questions,
# save them in the database and open the interview page
@login_required(login_url='login')
def upload_resume(request):
    if request.method == 'POST':
        file = request.FILES.get('resume_file')

        # Only PDF files are allowed
        if file is None or not file.name.lower().endswith('.pdf'):
            messages.error(request, 'Please upload a PDF file.')
            return redirect('upload_resume')

        # Save the file and a row in the Resume table
        resume = Resume.objects.create(user=request.user, resume_file=file)

        # Read the text from every page of the PDF
        text = ''
        with pdfplumber.open(resume.resume_file.path) as pdf:
            for page in pdf.pages:
                text += (page.extract_text() or '') + '\n'

        if not text.strip():
            messages.error(request, 'No readable text found in this PDF. Please upload a PDF made from Word or Google Docs.')
            return redirect('upload_resume')

        # Ask AI to create interview questions from the resume text
        try:
            questions = generate_questions(text)
        except Exception:
            messages.error(request, 'AI could not create questions. Please try again.')
            return redirect('upload_resume')

        # Save the interview and its questions in the database
        interview = Interview.objects.create(
            user=request.user, resume=resume,
            difficulty_level='easy', status='in_progress')
        for number, q in enumerate(questions, start=1):
            Question.objects.create(
                interview=interview, question_text=q,
                question_type='resume_based', order_no=number)

        return redirect('interview', interview_id=interview.id)

    return render(request, 'interview/upload_resume.html')


# Interview page: shows the questions one by one
@login_required(login_url='login')
def interview_view(request, interview_id):
    interview = get_object_or_404(Interview, id=interview_id, user=request.user)
    questions = Question.objects.filter(interview=interview).order_by('order_no')
    return render(request, 'interview/interview.html',
                  {'interview': interview, 'questions': questions})


# Save the spoken answer in the database 
import json
from django.http import JsonResponse
from .models import Answer


@login_required(login_url='login')
def save_answer(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        # Find the question (only if it belongs to this user)
        question = get_object_or_404(Question, id=data['question_id'], interview__user=request.user)
        # Save the answer. If it already exists, update it
        Answer.objects.update_or_create(
            question=question,
            defaults={
                'transcript_text': data['answer'],
                'response_time_sec': data.get('seconds', 0),
            },
        )
        return JsonResponse({'status': 'saved'})
    return JsonResponse({'status': 'error'}, status=400)
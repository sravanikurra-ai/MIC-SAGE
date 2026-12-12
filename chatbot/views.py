import json
import os
import re
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .feedback_analysis import analyze_feedback_comment
from .forms import FeedbackForm
from .models import StudentProfile, ChatHistory, Feedback
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test

# -------------------------
# Student Chatbot Pages
# -------------------------

def landing(request):
    return render(request, 'landing.html', {'feedback_form': FeedbackForm()})


@require_POST
def submit_feedback(request):
    form = FeedbackForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            'landing.html',
            {'feedback_form': form},
            status=400,
        )

    comment = form.cleaned_data["comment"]
    sentiment, sentiment_score = analyze_feedback_comment(comment)
    feedback_user = (
        request.user
        if request.user.is_authenticated and form.cleaned_data["include_followup"]
        else None
    )
    Feedback.objects.create(
        user=feedback_user,
        rating=form.cleaned_data["rating"],
        comment=comment,
        sentiment=sentiment,
        sentiment_score=sentiment_score,
    )
    messages.success(request, "Thanks for helping us improve the MIC Campus Guide.")
    return redirect(f"{reverse('landing')}#feedback")

@login_required
def home(request):
    return redirect("landing")

def _find_faq_answer(query):
    file_path = os.path.join(os.path.dirname(__file__), "data", "faq.json")
    with open(file_path, "r", encoding="utf-8") as faq_file:
        faq_data = json.load(faq_file)

    normalized_query = " ".join(re.findall(r"[a-z0-9]+", query.lower()))
    padded_query = f" {normalized_query} "
    best_intent = None
    best_score = 0

    for intent in faq_data["intents"]:
        score = 0
        for keyword in intent["keywords"]:
            normalized_keyword = " ".join(re.findall(r"[a-z0-9]+", keyword.lower()))
            if normalized_keyword and f" {normalized_keyword} " in padded_query:
                score += len(normalized_keyword.split())
        if score > best_score:
            best_intent = intent
            best_score = score

    return best_intent if best_intent else faq_data["fallback"]


@require_POST
def get_response(request):
    user_query = request.POST.get("message", "").strip()
    if not user_query or len(user_query) > 500:
        return JsonResponse({"error": "Enter a question of 1–500 characters."}, status=400)

    answer = _find_faq_answer(user_query)
    if request.user.is_authenticated:
        ChatHistory.objects.create(
            user=request.user,
            message=user_query,
            reply=answer["answer"],
        )

    return JsonResponse({"reply": answer["answer"], "links": answer["links"]})

# -------------------------
# Student Registration/Login
# -------------------------

def _set_form_attributes(form, attributes):
    for field in form.fields.values():
        field.widget.attrs.pop("autofocus", None)
    for field_name, field_attributes in attributes.items():
        form.fields[field_name].widget.attrs.update(field_attributes)


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.save()  # Ensure user is saved
            # Create default profile
            StudentProfile.objects.create(user=user, student_id='N/A', department='N/A', year=0)
            messages.success(request, "Account created successfully! You can login now.")
            return redirect('login')
        else:
            messages.error(request, "Please correct the error below.")
    else:
        form = UserCreationForm()
    _set_form_attributes(form, {
        "username": {
            "class": "auth-input",
            "autocomplete": "username",
            "placeholder": "Choose a username",
        },
        "password1": {
            "class": "auth-input",
            "autocomplete": "new-password",
            "placeholder": "Create a password",
        },
        "password2": {
            "class": "auth-input",
            "autocomplete": "new-password",
            "placeholder": "Confirm your password",
        },
    })
    return render(request, 'registration.html', {
        'form': form,
        'active_tab': 'student-register',
    })

def login_view(request):
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                request.session.set_expiry(
                    60 * 60 * 24 * 14 if request.POST.get("remember_me") else 0
                )
                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)
                return redirect('home')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    _set_form_attributes(form, {
        "username": {
            "class": "auth-input",
            "autocomplete": "username",
            "placeholder": "Your username",
        },
        "password": {
            "class": "auth-input",
            "autocomplete": "current-password",
            "placeholder": "Your password",
        },
    })
    return render(request, 'login.html', {
        'form': form,
        'next': next_url,
        'active_tab': 'student-login',
    })

def logout_view(request):
    logout(request)
    return redirect('landing')

# -------------------------
# Admin Pages
# -------------------------

def admin_required(user):
    return user.is_staff

def admin_login(request):
    form = AuthenticationForm(request, data=request.POST or None)
    _set_form_attributes(form, {
        "username": {
            "class": "auth-input",
            "autocomplete": "username",
            "placeholder": "Administrator username",
        },
        "password": {
            "class": "auth-input",
            "autocomplete": "current-password",
            "placeholder": "Administrator password",
        },
    })
    if request.method == "POST":
        if form.is_valid() and form.get_user().is_staff:
            login(request, form.get_user())
            return redirect('admin_dashboard')
        messages.error(request, "Invalid administrator username or password.")
    return render(request, 'chatbot/admin_login.html', {
        'form': form,
        'active_tab': 'staff-login',
    })

def admin_logout(request):
    logout(request)
    return redirect('admin_login')

@user_passes_test(admin_required, login_url='admin_login')
def admin_dashboard(request):
    total_users = StudentProfile.objects.count()
    total_chats = ChatHistory.objects.count()
    feedback_summary = Feedback.objects.aggregate(
        total=Count("id"),
        average_rating=Avg("rating"),
        positive=Count("id", filter=Q(sentiment=Feedback.Sentiment.POSITIVE)),
        neutral=Count("id", filter=Q(sentiment=Feedback.Sentiment.NEUTRAL)),
        negative=Count("id", filter=Q(sentiment=Feedback.Sentiment.NEGATIVE)),
        unscored=Count("id", filter=Q(sentiment=Feedback.Sentiment.UNSCORED)),
    )
    feedback_summary["average_rating"] = feedback_summary["average_rating"] or 0
    sentiment_breakdown = []
    for sentiment, label in Feedback.Sentiment.choices:
        if sentiment == Feedback.Sentiment.UNSCORED:
            continue
        count = feedback_summary[sentiment]
        total = feedback_summary["total"]
        sentiment_breakdown.append({
            "key": sentiment,
            "label": label,
            "count": count,
            "percentage": round(count * 100 / total) if total else 0,
        })
    recent_feedback = Feedback.objects.select_related("user")[:5]
    return render(request, 'chatbot/admin_dashboard.html', {
        'active_tab': 'dashboard',
        'total_users': total_users,
        'total_chats': total_chats,
        'feedback_summary': feedback_summary,
        'sentiment_breakdown': sentiment_breakdown,
        'recent_feedback': recent_feedback,
    })

@user_passes_test(admin_required, login_url='admin_login')
def admin_users(request):
    users = StudentProfile.objects.select_related("user").all()
    return render(request, 'chatbot/admin_users.html', {
        'active_tab': 'users',
        'users': users,
    })

@user_passes_test(admin_required, login_url='admin_login')
def admin_chats(request):
    chats = ChatHistory.objects.select_related("user").all()
    return render(request, 'chatbot/admin_chats.html', {
        'active_tab': 'chats',
        'chats': chats,
    })


@user_passes_test(admin_required, login_url='admin_login')
def admin_feedback(request):
    feedback_page = Paginator(
        Feedback.objects.select_related("user").all(),
        20,
    ).get_page(request.GET.get("page"))
    summary = Feedback.objects.aggregate(
        total=Count("id"),
        average_rating=Avg("rating"),
        positive=Count("id", filter=Q(sentiment=Feedback.Sentiment.POSITIVE)),
        neutral=Count("id", filter=Q(sentiment=Feedback.Sentiment.NEUTRAL)),
        negative=Count("id", filter=Q(sentiment=Feedback.Sentiment.NEGATIVE)),
        unscored=Count("id", filter=Q(sentiment=Feedback.Sentiment.UNSCORED)),
    )
    summary["average_rating"] = summary["average_rating"] or 0
    return render(request, "chatbot/admin_feedback.html", {
        "active_tab": "feedback",
        "feedback_page": feedback_page,
        "summary": summary,
    })

@user_passes_test(admin_required, login_url='admin_login')
def add_user(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        email = request.POST.get("email")
        student_id = request.POST.get("student_id")
        department = request.POST.get("department")
        year = request.POST.get("year")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
        else:
            user = User.objects.create_user(username=username, password=password, email=email)
            user.save()
            StudentProfile.objects.create(user=user, student_id=student_id, department=department, year=year)
            messages.success(request, "User added successfully")
            return redirect('admin_users')

    return render(request, 'chatbot/add_user.html', {'active_tab': 'add-user'})


def about(request):
    return render(request, 'about.html')
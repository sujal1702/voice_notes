import os
import shutil
import subprocess
from pathlib import Path
import json

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.files.storage import FileSystemStorage
from django.http import JsonResponse, FileResponse
from django.shortcuts import render, redirect, get_object_or_404

import speech_recognition as sr
from gtts import gTTS
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

from .models import Note


# ---------- Helpers ----------

SUPPORTED_BY_SR = {".wav", ".flac", ".aiff", ".aif"}  # formats speech_recognition can open directly


def ensure_media_root():
    os.makedirs(settings.MEDIA_ROOT, exist_ok=True)


def ffmpeg_exists() -> bool:
    return shutil.which("ffmpeg") is not None


def convert_to_wav_with_ffmpeg(src_path: str, dst_path: str):
    """Convert any audio file to mono 16kHz WAV using ffmpeg on PATH."""
    cmd = [
        "ffmpeg", "-y",
        "-i", src_path,
        "-ac", "1",        # mono
        "-ar", "16000",    # 16 kHz
        dst_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------- Home ----------

def home(request):
    return render(request, "home.html")


# ---------- Auth ----------

def signup_user(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        if username and password and not User.objects.filter(username=username).exists():
            user = User.objects.create_user(username=username, password=password)
            login(request, user)
            return redirect("dashboard")
    return render(request, "signup.html")


def login_user(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("dashboard")
    return render(request, "login.html")


def logout_user(request):
    logout(request)
    return redirect("home")


# ---------- Dashboard & Notes ----------

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Note

@login_required
def dashboard(request):
    # fetch only notes belonging to the logged-in user
    user_notes = Note.objects.filter(user=request.user)  
    total_notes = user_notes.count()
    return render(request, 'dashboard.html', {
        'notes': user_notes,
        'total_notes': total_notes
    })

@login_required
def save_note(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        if title and content:
            Note.objects.create(
                user=request.user,  # 👈 attach note to the logged-in user
                title=title,
                content=content
            )
        return redirect('dashboard')
    return render(request, 'save_note.html')



@login_required
def view_notes(request):
    notes = Note.objects.filter(user=request.user).order_by('-created_at')
    return render(request, "view_notes.html", {"notes": notes})


@login_required
def search_notes(request):
    query = request.GET.get("q", "").strip()
    notes = Note.objects.filter(user=request.user, title__icontains=query)
    return render(request, "view_notes.html", {"notes": notes, "query": query})

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Note
from django.http import HttpResponse
from reportlab.pdfgen import canvas

from django.shortcuts import render
from .models import Note

def view_notes(request):
    # ✅ Only fetch notes of the logged-in user
    notes = Note.objects.filter(user=request.user).order_by('-created_at')
    return render(request, "view_notes.html", {"notes": notes})


@login_required
def export_pdf(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{note.title}.pdf"'

    p = canvas.Canvas(response)
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 800, note.title)

    p.setFont("Helvetica", 12)
    p.drawString(100, 770, f"Created: {note.created_at.strftime('%Y-%m-%d %H:%M')}")
    p.drawString(100, 740, "Content:")
    text_object = p.beginText(100, 720)
    for line in note.content.splitlines():
        text_object.textLine(line)
    p.drawText(text_object)

    p.showPage()
    p.save()

    return response


@login_required
def export_pdf(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{note.title}.pdf"'

    p = canvas.Canvas(response)
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 800, note.title)

    p.setFont("Helvetica", 12)
    p.drawString(100, 770, f"Created: {note.created_at.strftime('%Y-%m-%d %H:%M')}")
    p.drawString(100, 740, "Content:")
    text_object = p.beginText(100, 720)
    for line in note.content.splitlines():
        text_object.textLine(line)
    p.drawText(text_object)

    p.showPage()
    p.save()

    return response

# ---------- Voice → Notes ----------

@login_required
def voice_to_notes(request):
    transcript_text = None
    transcript_pdf_url = None
    original_filename = None

    if request.method == "POST" and request.FILES.get("audio"):
        ensure_media_root()
        fs = FileSystemStorage(location=settings.MEDIA_ROOT, base_url=settings.MEDIA_URL)

        up = request.FILES["audio"]
        original_filename = up.name
        saved_name = fs.save(up.name, up)
        saved_path = fs.path(saved_name)

        try:
            ext = Path(saved_name).suffix.lower()
            audio_path_for_sr = saved_path

            if ext not in SUPPORTED_BY_SR:
                if not ffmpeg_exists():
                    raise RuntimeError("Install FFmpeg or upload WAV/FLAC/AIFF.")
                wav_name = f"{Path(saved_name).stem}_16k.wav"
                wav_path = fs.path(wav_name)
                convert_to_wav_with_ffmpeg(saved_path, wav_path)
                audio_path_for_sr = wav_path

            recognizer = sr.Recognizer()
            with sr.AudioFile(audio_path_for_sr) as source:
                audio = recognizer.record(source)
                transcript_text = recognizer.recognize_google(audio)

            pdf_name = f"{Path(saved_name).stem}_transcript.pdf"
            pdf_path = fs.path(pdf_name)
            doc = SimpleDocTemplate(pdf_path)
            styles = getSampleStyleSheet()
            story = [
                Paragraph("Transcript", styles["Heading1"]),
                Spacer(1, 12),
                Paragraph(transcript_text or "(empty)", styles["Normal"]),
            ]
            doc.build(story)
            transcript_pdf_url = fs.url(pdf_name)

        except sr.UnknownValueError:
            transcript_text = "Could not understand the audio."
        except sr.RequestError:
            transcript_text = "Speech Recognition service unavailable."
        except Exception as e:
            transcript_text = f"Error processing audio: {e}"

    return render(
        request,
        "voice_to_notes.html",
        {"transcript": transcript_text, "pdf": transcript_pdf_url, "filename": original_filename},
    )


# ---------- Notes → Voice ----------

@login_required
def notes_to_voice(request):
    audio_url = None
    selected_lang = "en"

    if request.method == "POST":
        notes_text = request.POST.get("notes", "").strip()
        selected_lang = request.POST.get("language", "en").strip() or "en"

        if notes_text:
            try:
                ensure_media_root()
                tts = gTTS(text=notes_text, lang=selected_lang)
                fs = FileSystemStorage(location=settings.MEDIA_ROOT, base_url=settings.MEDIA_URL)
                out_name = "notes_audio.mp3"
                out_path = fs.path(out_name)
                tts.save(out_path)
                audio_url = fs.url(out_name)
            except Exception as e:
                return render(
                    request,
                    "notes_to_voice.html",
                    {"audio": None, "selected_lang": selected_lang, "error": str(e)},
                )

    return render(request, "notes_to_voice.html", {"audio": audio_url, "selected_lang": selected_lang})


# ---------- APIs ----------

@login_required
def convert_voice(request):
    if request.method == "POST" and request.FILES.get("audio_file"):
        ensure_media_root()
        fs = FileSystemStorage(location=settings.MEDIA_ROOT, base_url=settings.MEDIA_URL)
        up = request.FILES["audio_file"]
        saved_name = fs.save(up.name, up)
        saved_path = fs.path(saved_name)

        try:
            ext = Path(saved_name).suffix.lower()
            audio_path_for_sr = saved_path

            if ext not in SUPPORTED_BY_SR:
                if not ffmpeg_exists():
                    return JsonResponse({"error": "Unsupported format and FFmpeg not found."})
                wav_name = f"{Path(saved_name).stem}_16k.wav"
                wav_path = fs.path(wav_name)
                convert_to_wav_with_ffmpeg(saved_path, wav_path)
                audio_path_for_sr = wav_path

            recognizer = sr.Recognizer()
            with sr.AudioFile(audio_path_for_sr) as source:
                audio = recognizer.record(source)
                text = recognizer.recognize_google(audio)

            return JsonResponse({"text": text})

        except sr.UnknownValueError:
            return JsonResponse({"error": "Could not understand the audio"})
        except sr.RequestError:
            return JsonResponse({"error": "Speech Recognition service unavailable"})
        except Exception as e:
            return JsonResponse({"error": str(e)})

    return JsonResponse({"error": "Invalid request"})


@login_required
def text_to_voice(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            text = data.get("text", "").strip()
        except Exception:
            text = request.POST.get("text", "").strip()

        if not text:
            return JsonResponse({"error": "No text provided"})

        try:
            ensure_media_root()
            tts = gTTS(text=text, lang="en")
            file_path = os.path.join(settings.MEDIA_ROOT, "output.mp3")
            tts.save(file_path)
            return FileResponse(open(file_path, "rb"), as_attachment=True, filename="output.mp3")
        except Exception as e:
            return JsonResponse({"error": str(e)})

    return JsonResponse({"error": "Invalid request"})

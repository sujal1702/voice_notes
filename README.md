# 🎙️ Voice Notes Project

A Django web application that allows users to **convert speech to text (voice-to-notes)** and **convert text back to speech (notes-to-voice)**.  
Users can also manage notes, view them in a dashboard, and interact with the system in a simple and user-friendly way.

---

## 🚀 Features

- 🎤 **Voice to Notes** – Record/upload voice and convert it into text.
- 📝 **Notes to Voice** – Convert text notes into speech (playable/downloadable).
- 📂 **Dashboard** – View all your saved notes in one place.
- 🔑 **User Authentication** – Sign up / login to manage your own notes.
- 📊 **View Notes** – List and manage all saved notes.

---

## 🛠️ Tech Stack

- **Backend**: Django 5.2.5 (Python)
- **Frontend**: HTML, CSS, Bootstrap
- **Database**: SQLite (default, can be switched to PostgreSQL/MySQL)
- **Speech Tools**: 
  - `speechrecognition` (voice to text)
  - `gTTS` or `pyttsx3` (text to voice)

---

## 📂 Project Structure

voice_notes/
│── main/ # App folder
│ ├── templates/ # HTML templates (dashboard, notes, etc.)
│ ├── models.py # Note model
│ ├── views.py # App logic
│ ├── urls.py # Routes for the app
│ └── forms.py # User forms
│
│── voice_notes/ # Project settings folder
│ ├── settings.py # Django project settings
│ ├── urls.py # Project URLs
│ └── wsgi.py / asgi.py
│
│── manage.py # Django entry point
│── requirements.txt # Python dependencies
│── db.sqlite3 # Local database (ignored in GitHub)

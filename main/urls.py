from django.urls import path
from . import views



from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),

    # auth
    path("signup/", views.signup_user, name="signup"),
    path("login/", views.login_user, name="login"),
    path("logout/", views.logout_user, name="logout"),

    # dashboard & notes
    path("dashboard/", views.dashboard, name="dashboard"),
    path("notes/save/", views.save_note, name="save_note"),
    path("notes/", views.view_notes, name="view_notes"),
    path("notes/search/", views.search_notes, name="search_notes"),
    path("notes/<int:note_id>/export-pdf/", views.export_pdf, name="export_pdf"),
    path("view-notes/", views.view_notes, name="view_notes"),

    # pages expected by your home.html buttons
    path("voice-to-notes/", views.voice_to_notes, name="voice_to_notes"),
    path("notes-to-voice/", views.notes_to_voice, name="notes_to_voice"),

     # Optional API endpoints
    path('api/convert-voice/', views.convert_voice, name='convert_voice'),
    path('api/text-to-voice/', views.text_to_voice, name='text_to_voice'),
]

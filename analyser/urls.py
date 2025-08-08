from django.urls import path
from . import views

app_name = 'analyser'

urlpatterns = [
    path('upload/', views.upload_document, name='upload'),
    path('results/<int:document_id>/', views.analysis_results, name='results'),
    path('chat/', views.chat_interface, name='chat'),
    path('chat/<int:document_id>/', views.chat_interface, name='chat_with_doc'),
    path('generate/', views.generate_document, name='generate'),
    path('fix/<int:document_id>/', views.fix_document, name='fix_document'),
]

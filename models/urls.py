from django.urls import path

from models import views

urlpatterns = [
    path('', views.home, name='home'),
    path('delete/<str:filename>/', views.deleteFile, name='delete_file'),
    path('random/<str:filename>/', views.feedData, name='feed_data'),
    path('create/', views.createTimeTable, name='create_timetable'),
]
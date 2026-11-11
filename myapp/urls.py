from django.urls import path
from . import views

app_name = 'myapp'

urlpatterns = [
    path('', views.list_files, name='list_files'),
    path('add/', views.add_movie, name='add_movie'),
    path('upload/', views.upload_file, name='upload_file'),
    path('delete-file/<str:filename>/', views.delete_file, name='delete_file'),

    path('edit/<int:pk>/', views.edit_movie, name='edit_movie'),
    path('delete/<int:pk>/', views.delete_movie, name='delete_movie'),
    path('api/search/', views.ajax_search, name='ajax_search'),
]

from django.urls import path
from . import views

urlpatterns = [
    path('', views.activity_list, name='activity_list'),
    path('activity/<int:pk>/', views.activity_detail, name='activity_detail'),
    path('activity/<int:pk>/submit/', views.submission_create, name='submission_create'),
    path('submission/<int:pk>/', views.submission_detail, name='submission_detail'),
    path('vote/<int:submission_id>/', views.vote_toggle, name='vote_toggle'),
    path('freeze/<int:activity_id>/', views.freeze_activity_view, name='freeze_activity'),
]

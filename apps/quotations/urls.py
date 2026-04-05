from django.urls import path
from . import views

urlpatterns = [
    path('', views.quotation_list, name='quotation_list'),
    path('create/', views.quotation_create, name='quotation_create'),
    path('<int:pk>/', views.quotation_detail, name='quotation_detail'),
    path('<int:pk>/edit/', views.quotation_edit, name='quotation_edit'),
    path('<int:pk>/delete/', views.quotation_delete, name='quotation_delete'),
    path('<int:pk>/send/', views.quotation_send, name='quotation_send'),
    path('<int:pk>/status/', views.quotation_status_update, name='quotation_status_update'),
    path('<int:pk>/version/', views.quotation_new_version, name='quotation_new_version'),
    path('<int:pk>/pdf/', views.quotation_pdf, name='quotation_pdf'),
    path('<int:pk>/convert/', views.quotation_convert_to_invoice, name='quotation_convert'),
]

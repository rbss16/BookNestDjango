from django.urls import path
from website.api import views
from rest_framework.authtoken import views as drf_views

urlpatterns = [
    path('token/',drf_views.obtain_auth_token, name='api_token_auth'),
    path('products/', views.product_list, name='product_list'),
    path('products/<int:id>/', views.product_detail, name='product_detail'),
    path('products/create/', views.product_list, name='product_create'),  # optional
]
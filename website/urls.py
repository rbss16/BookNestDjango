from django.urls import path
from . import views
from django.contrib.auth.views import LogoutView # Note: This import isn't strictly needed 
                                                 # if using your custom views.logout_view

urlpatterns = [
    # PUBLIC PAGES
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    # Use custom logout view defined in views.py
    path('logout/', views.logout_view, name='logout'), 
    path('signup/', views.signup, name='signup'),
    path('dashboard/', views.dashboard_stats, name='dashboard'), 
    # PRODUCT PAGES
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.add_product, name='add_product'),
    path('products/edit/<int:pk>/', views.edit_product, name='edit_product'),
    path('products/delete/<int:pk>/', views.delete_product, name='delete_product'),
    path('products/<int:id>/', views.product_page, name='product_page'),
    path('products/view/<int:product_id>/', views.product_page, name='product_page'), 
    path('products/all/', views.product_cards, name='productcards'),
    # USER MANAGEMENT PAGES
    path('users/', views.users_list, name='users_list'),
    
    # --- MISSING PATH ADDED HERE ---
    # The sidebar template (sidebar.html) expects a URL named 'add_user'.
    # This path points to the 'add_user' view we added, which renders the
    # template linking to the 'signup' form.
    path('users/add/', views.add_user, name='add_user'),
     path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),

    # API ENDPOINTS
    path('api/login/', views.SimpleLoginView.as_view(), name='api_login'),
]
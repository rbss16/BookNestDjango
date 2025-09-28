from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.forms.models import model_to_dict

# AUTHENTICATION IMPORTS
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin 
from django.contrib.auth import get_user_model 


# REST FRAMEWORK IMPORTS
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, authentication, permissions
from website.forms import ProductForm, CustomUserCreationForm, ProductImageFormSet 

# MODELS AND FORMS
from .models import Products, ProductImage, AuthUser, Cart, CartItem
from website.forms import ProductForm # Requires website/forms.py to be present
from django.db import transaction 
# from .models import Products # Already imported above
from django.urls import reverse
from django.http import HttpResponseRedirect

# --- API/REST FRAMEWORK LOGIC ---

class CsrfExemptSessionAuthentication(authentication.SessionAuthentication):
    def enforce_csrf(self, request):
        return

class SimpleLoginView(APIView):
    authentication_classes = [CsrfExemptSessionAuthentication]
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        user = authenticate(username=username, password=password)
        if not user:
            return Response({"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)
        auth_login(request, user)
        return Response({
            "ok": True,
            "user": {"id": user.id, "username": user.username, "is_staff": user.is_staff}
        }, status=status.HTTP_200_OK)

# --- PUBLIC FACING VIEWS ---

def home(request):
    products = Products.objects.all()
    for product in products:
        image_obj = product.images.first() 
        product.image_url = image_obj.image.url if image_obj else '/static/default.jpg'
    return render(request, 'website/home.html', {'products': products}) 
@login_required
def product_page(request, product_id):
    product = get_object_or_404(Products.objects.prefetch_related('images'), id=product_id)
    images = product.images.all()
    context = {
        'product' : product,
        'images' : images,
    }
    return render(request, 'website/products/product_page.html', {'product': product}) 

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            
            # 🛑 NEW LOGIC: Merge the session cart into the database cart on successful login 🛑
            session_cart = request.session.get('cart', {})
            if session_cart:
                cart, created = Cart.objects.get_or_create(user=user)
                for product_id_str, quantity in session_cart.items():
                    product_id = int(product_id_str)
                    
                    try:
                        product = Products.objects.get(id=product_id)
                        
                        # Try to update existing item or create new one
                        cart_item, item_created = CartItem.objects.get_or_create(
                            cart=cart, 
                            product=product,
                            defaults={'quantity': quantity}
                        )
                        
                        if not item_created:
                            # If item already exists, add the session quantity to the database quantity
                            # Ensure we don't exceed stock limit
                            new_quantity = min(cart_item.quantity + quantity, product.stock)
                            cart_item.quantity = new_quantity
                            cart_item.save()
                            
                    except Products.DoesNotExist:
                        # Skip if the product doesn't exist anymore
                        continue
                        
                # Clear the session cart after merging
                del request.session['cart']
                request.session.modified = True
                messages.info(request, "Your temporary items have been merged into your account cart.")
            
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('home')
        else:
            messages.error(request, "Invalid username or password.")
            return render(request, 'website/login.html', {'error': "Invalid credentials"}) 
    return render(request, 'website/login.html')

def product_cards(request):
    
    products = Products.objects.all().order_by('id')
    return render(request, 'website/products/productcards.html', {'products': products})


@login_required
def dashboard_stats(request):
    """Calculates and displays core dashboard statistics."""
    CustomUser = get_user_model() 
    # Calculate the total counts
    total_products = Products.objects.count()
    total_users = AuthUser.objects.count()
    products_to_display = Products.objects.all().order_by('-id')[:6]
    context = {
        'total_products': total_products,
        'total_users': total_users,
        'products': products_to_display,
        'page_title': 'Dashboard', # For use in base.html title block
    }
    
    return render(request, 'website/dashboard.html', context)

@login_required 
def logout_view(request):
    auth_logout(request)
    # The session cart is now temporary and will likely be cleared by auth_logout or next request.
    messages.info(request, "You have been logged out.")
    return redirect('home') 

def signup(request):
    if request.method == 'POST':
        # Use the CustomUserCreationForm instead of the default UserCreationForm
        form = CustomUserCreationForm(request.POST) 
        if form.is_valid():
            user = form.save()
            
            # The previous fix to prevent auto-login remains here:
            # Removed auth_login(request, user) 
            
            messages.success(request, f"Account for {user.username} created successfully!")
            return redirect('users_list') 
        else:
            return render(request, 'website/signup.html', {'form': form})
    else:
        # Use the CustomUserCreationForm on GET request too
        form = CustomUserCreationForm()
        
    return render(request, 'website/signup.html', {'form': form})

# --- DASHBOARD/CRUD VIEWS (Requires Login) ---

@login_required
def product_list(request):
    products = Products.objects.all().order_by('id')
    return render(request, 'website/products/product_list.html', {'products': products})


def delete_old_images(product):
    """Utility function to safely delete all images associated with a product."""
    for img in product.images.all(): 
        # Safely delete the physical file first
        if img.image:
            img.image.delete(save=False) 
        img.delete() # Delete the ProductImage object from the database


@login_required
def add_product(request):
    if request.method == 'POST':
        product_form = ProductForm(request.POST) 
        image_formset = ProductImageFormSet(request.POST, request.FILES) 
        
        if product_form.is_valid() and image_formset.is_valid():
            with transaction.atomic():
                product = product_form.save() 
                
                image_formset.instance = product
                # Saves the new image (if provided)
                image_formset.save()
            
            messages.success(request, "Product added successfully!")
            return redirect('product_list')
    else:
        product_form = ProductForm()
        image_formset = ProductImageFormSet(queryset=ProductImage.objects.none()) 
        
    context = {
        'form': product_form,
        'image_formset': image_formset
    }
    return render(request, 'website/products/add_product.html', context)


@login_required
def edit_product(request, pk):
    product = get_object_or_404(Products, pk=pk)
    
    if request.method == 'POST':
        product_form = ProductForm(request.POST, instance=product)
        image_formset = ProductImageFormSet(request.POST, request.FILES, instance=product)
        
        if product_form.is_valid() and image_formset.is_valid():
            
            new_image_uploaded = False
            # Check if a new image file was provided in the post data
            if request.FILES:
                for form_field_name, uploaded_file in request.FILES.items():
                    # Check if the uploaded file is specifically from the image formset (e.g., images-0-image)
                    if form_field_name.startswith('images-') and uploaded_file:
                        new_image_uploaded = True
                        break
            
            with transaction.atomic():
                product_form.save()
                
                if new_image_uploaded:
                    # 1. Delete all existing images (file and DB records)
                    delete_old_images(product)
                    
                    # 2. Save the new image (the formset will save the new ProductImage object)
                    image_formset.save() 
            
            messages.success(request, f"Product {product.name} updated successfully!")
            return redirect('product_list')
    else:
        product_form = ProductForm(instance=product)
        # We pass an empty queryset because we only want the 'extra=1' upload field to render
        image_formset = ProductImageFormSet(instance=product, queryset=ProductImage.objects.none())
        
    context = {
        'form': product_form,
        'image_formset': image_formset,
        'product': product,
    }
    return render(request, 'website/products/add_product.html', context)

@login_required
def delete_product(request, pk):
    product = get_object_or_404(Products, pk=pk)
    product.delete()
    messages.success(request, f"Product {product.name} deleted.")
    return redirect('product_list')

# --- USER MANAGEMENT VIEWS ---

@login_required
def users_list(request):
    # 🚨 FIX 2: Use get_user_model() to reference the active model (website.AuthUser)
    CustomUser = get_user_model()
    users = CustomUser.objects.all().order_by('id')
    
    return render(request, 'website/users/users_list.html', {'users': users})

@login_required
def add_user(request):
    # ADDED: This view handles the 'Add User' sidebar link correctly 
    # by rendering the placeholder template (add_user.html) which redirects to signup.
    return render(request, 'website/users/add_user.html')

def add_to_cart(request, product_id):
    product = get_object_or_404(Products, id=product_id)
    
    is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.method == 'POST'
    
    success_message = f'{product.name} added to cart.'
    error_message = None

    if request.user.is_authenticated:
        # 🟢 PERSISTENT CART (DATABASE) LOGIC
        cart, created = Cart.objects.get_or_create(user=request.user)
        cart_item, item_created = CartItem.objects.get_or_create(
            cart=cart, 
            product=product,
            # Use 0 as default if creating, so we can increment consistently
            defaults={'quantity': 0} 
        )
        
        # Check stock before incrementing
        if cart_item.quantity + 1 <= product.stock:
            cart_item.quantity += 1
            cart_item.save()
            # Optionally update cart's updated_at timestamp
            cart.save() 
            if item_created:
                success_message = f'{product.name} added to cart.'
            else:
                success_message = f'{product.name} quantity updated in cart.'
        else:
            error_message = f'Cannot add more than {product.stock} of {product.name}.'
            
    else:
        # 🟡 TEMPORARY CART (SESSION) LOGIC
        cart_session = request.session.get('cart', {})
        product_id_str = str(product_id) 
        
        current_quantity = cart_session.get(product_id_str, 0)
        
        # Check stock before incrementing
        if current_quantity + 1 <= product.stock:
            cart_session[product_id_str] = current_quantity + 1
            if current_quantity == 0:
                success_message = f'{product.name} added to cart.'
            else:
                success_message = f'{product.name} quantity updated in cart.'
        else:
            error_message = f'Cannot add more than {product.stock} of {product.name}.'
            
        request.session['cart'] = cart_session
        request.session.modified = True
        
    # --- Response Handling ---
    if error_message:
        if is_ajax:
            return JsonResponse({'status': 'error', 'message': error_message}, status=400)
        else:
            messages.error(request, error_message)
            return redirect('cart_detail') 

    if is_ajax:
        return JsonResponse({'status': 'success', 'message': success_message})
    else:
        messages.success(request, success_message)
        return redirect('cart_detail')

def cart_detail(request):
    
    cart_items = []
    total_price = 0
    
    if request.user.is_authenticated:
        # 🟢 PERSISTENT CART (DATABASE) LOGIC
        try:
            cart = Cart.objects.get(user=request.user)
            # Use select_related to minimize queries
            db_cart_items = CartItem.objects.filter(cart=cart).select_related('product') 
            
            for item in db_cart_items:
                subtotal = item.product.price * item.quantity
                total_price += subtotal
                cart_items.append({
                    'product': item.product,
                    'quantity': item.quantity,
                    'subtotal': subtotal,
                })
        except Cart.DoesNotExist:
            # No persistent cart yet
            pass 
            
    else:
        # 🟡 TEMPORARY CART (SESSION) LOGIC
        cart_session = request.session.get('cart', {})
        
        for product_id, quantity in cart_session.items():
            product = get_object_or_404(Products, id=product_id)
            subtotal = product.price * quantity
            total_price += subtotal
            
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'subtotal': subtotal,
            })
            
    context = {
        'cart_items': cart_items,
        'total_price': total_price,
    }
    
    return render(request, 'website/cart.html', context)

def remove_from_cart(request, product_id):
    product = get_object_or_404(Products, id=product_id)
    product_id_str = str(product_id)
    
    if request.user.is_authenticated:
        # 🟢 PERSISTENT CART (DATABASE) LOGIC
        try:
            cart = Cart.objects.get(user=request.user)
            item = CartItem.objects.get(cart=cart, product=product)
            item.delete()
            messages.info(request, f'{product.name} removed from cart.')
        except Cart.DoesNotExist:
            messages.error(request, 'Cart not found.')
        except CartItem.DoesNotExist:
            messages.error(request, 'Item not found in cart.')
            
    else:
        # 🟡 TEMPORARY CART (SESSION) LOGIC
        cart_session = request.session.get('cart', {})
        
        if product_id_str in cart_session:
            del cart_session[product_id_str]
            request.session.modified = True
            messages.info(request, f'{product.name} removed from cart.')
        else:
            messages.error(request, 'Item not found in cart.')
            
    return redirect('cart_detail')
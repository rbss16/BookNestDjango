import django.db.models as model
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import models
from django.contrib.auth import get_user_model
class Products(model.Model):
    #id field is auto created by django as primary key
    name=model.CharField(max_length=250)
    description=model.TextField()
    price=model.DecimalField(max_digits=19,decimal_places=2)
    stock=model.IntegerField(default=0)
    
    def __str__(self):
        return self.name
    

class ProductImage(model.Model):
    product=model.ForeignKey(Products,on_delete=model.CASCADE,related_name='images')
    image=model.ImageField(upload_to='product/')
    
    def __str__(self):
        return self.product.name
@receiver(post_save,sender='website.AuthUser')
def create_auth_user_token(sender, instance, created, **kwargs):
    if created:
        from rest_framework.authtoken.models import Token
        Token.objects.create(user=instance)
        
class AuthUser(AbstractUser):
    email=model.EmailField(unique=True)
    username=model.CharField(max_length=150,unique=True)
    # REQUIRED_FIELDS = ['email','username']
    user_permissions=None
    groups=None
    first_name=None
    last_name=None
    def _str_(self):
        return self.username
    
User = get_user_model()

class Cart(models.Model):
    # This links the cart permanently to the user
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Cart for {self.user.username}"

class CartItem(models.Model):
    # Links the item to the specific cart
    cart = models.ForeignKey(Cart, related_name='items', on_delete=models.CASCADE)
    # Links to your Products model
    product = models.ForeignKey('Products', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    
    class Meta:
        # Prevents adding the same product multiple times to one cart
        unique_together = ('cart', 'product')
        
    def __str__(self):
        return f"{self.quantity} x {self.product.name}"
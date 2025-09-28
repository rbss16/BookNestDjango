from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.forms import inlineformset_factory 
from .models import Products, ProductImage, AuthUser as CustomUser 


# --- Product Form ---
class ProductForm(forms.ModelForm):
    """Form to handle creation and editing of Products."""
    class Meta:
        model = Products
        fields = ['name', 'price', 'description', 'stock'] 
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter product name'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter price'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Enter product description', 'rows': 4}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter stock quantity'}),
        }


# --- Product Image FormSet ---
ProductImageFormSet = inlineformset_factory(
    parent_model=Products,      
    model=ProductImage,         
    fields=('image',),          
    extra=1,                    # One empty form for new upload
    max_num=1,                  # Limit total forms processed to 1
    can_delete=False,           # Disable delete checkbox
    widgets={
        'image': forms.FileInput(attrs={'class': 'form-control'})
    }
)


# --- Custom User Creation Form ---
class CustomUserCreationForm(UserCreationForm):
    """A custom form for creating new users."""
    email = forms.EmailField(
        label="Email Address",
        max_length=254,
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter your email'})
    )

    class Meta(UserCreationForm.Meta):
        model = CustomUser 
        fields = UserCreationForm.Meta.fields + ('email',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        placeholders = {
            'username': 'Enter username',
            'password': 'Enter a strong password',
            'password2': 'Confirm your password',
        }
        
        for field_name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
            if field_name in placeholders:
                field.widget.attrs.update({'placeholder': placeholders[field_name]})
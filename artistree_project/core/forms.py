from django import forms
from .models import VenuePost, Bid, Availability, Musician, Vendor,AvailabilityBid
from django.contrib.auth.models import User


USER_TYPE_CHOICES = (
    ('artist', 'Artist'),
    ('vendor', 'Vendor'),
)


class SignupForm(forms.ModelForm):
    user_type = forms.ChoiceField(choices=USER_TYPE_CHOICES, widget=forms.RadioSelect)
    password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["username", "email", "password"]


class LoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput)


# Profile forms for musicians and vendor

class MusicianProfileForm(forms.ModelForm):
    class Meta:
        model = Musician
        fields = [
            'stage_name', 
            'genre', 
            'bio', 
            'profile_image',
            # Social Media Fields
            'instagram_url',
            'youtube_url',
            'spotify_url',
            'soundcloud_url',
            'tiktok_url',
            'twitter_url',
            'facebook_url',
            'website_url'
        ]
        widgets = {
            'stage_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your stage name'
            }),
            'genre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Hip-Hop, Jazz, Rock'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Tell venues about yourself, your experience, and your music...'
            }),
            'profile_image': forms.FileInput(attrs={
                'class': 'form-control'
            }),
            'instagram_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://instagram.com/yourusername'
            }),
            'youtube_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://youtube.com/@yourchannel'
            }),
            'spotify_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://open.spotify.com/artist/...'
            }),
            'soundcloud_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://soundcloud.com/yourusername'
            }),
            'tiktok_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://tiktok.com/@yourusername'
            }),
            'twitter_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://twitter.com/yourusername'
            }),
            'facebook_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://facebook.com/yourpage'
            }),
            'website_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://yourwebsite.com'
            }),
        }


class VendorProfileForm(forms.ModelForm):
    class Meta:
        model = Vendor
        fields = ["business_name", "description", "location", "price", "availability_calendar", "logo_image"]


# Forms for vendors model

class VenuePostForm(forms.ModelForm):
    class Meta:
        model = VenuePost
        fields = ["title", "description", "location", "event_date", "budget", "is_open"]
        widgets = {
            "event_date": forms.DateInput(attrs={"type": "date"}),
        }


class VendorAvailabilityForm(forms.ModelForm):
    class Meta:
        model = Availability
        fields = ["date", "is_available", "budget"]  # Added "budget" here
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "is_available": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "budget": forms.NumberInput(attrs={
                "class": "form-control", 
                "placeholder": "e.g., 500.00", 
                "step": "0.01",
                "min": "0"
            }),  # Added budget widget
        }
        labels = {
            'date': 'Date',
            'is_available': 'Available?',
            'budget': 'Budget/Price ($)',
        }
        
class BidForm(forms.ModelForm):
    class Meta:
        model = Bid
        fields = ["bid_amount", "message"]
        widgets = {
            "bid_amount": forms.NumberInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your bid amount",
                "min": 1,
            }),
            "message": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Optional message to the vendor (e.g., your style, experience, etc.)"
            }),
        }

    def __init__(self, *args, **kwargs):
        self.post = kwargs.pop("post", None)
        super().__init__(*args, **kwargs)

        # Optional dynamic label
        if self.post:
            self.fields["bid_amount"].label = f"Your Bid Amount (Vendor posted budget: ${self.post.budget})"

    def clean_bid_amount(self):
        amount = self.cleaned_data["bid_amount"]

        if amount <= 0:
            raise forms.ValidationError("Bid amount must be greater than zero.")

        # Optional: enforce minimum/maximum rules
        if self.post:
            if amount > self.post.budget:
                raise forms.ValidationError(f"Your bid cannot exceed the vendor's posted budget (${self.post.budget}).")

        return amount
    
#availbility bid form 
class AvailabilityBidForm(forms.ModelForm): 
    class Meta:
        model = AvailabilityBid
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'maxlength': 200,
                'placeholder': 'Optional: Tell the vendor why you\'re interested (max 200 characters)...'
            }),
        }
        labels = {
            'message': 'Message to Vendor',
        }
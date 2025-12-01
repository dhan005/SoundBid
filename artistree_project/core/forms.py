from django import forms
from .models import VenuePost, Bid, Availability, Musician, Vendor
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


#profile forms for musicians and vendor

class MusicianProfileForm(forms.ModelForm):
    class Meta:
        model = Musician
        fields = ['stage_name', 'bio', 'genre', 'profile_image']


class VendorProfileForm(forms.ModelForm):
    class Meta:
        model = Vendor
        fields = ["business_name", "description", "location", "price", "availability_calendar","logo_image"]


#forms for vendors model

class VenuePostForm(forms.ModelForm):
    class Meta:
        model = VenuePost
        fields = ["title", "description", "location", "event_date", "budget", "is_open"]
        widgets = {
            "event_date": forms.DateInput(attrs={"type": "date"}),
        }

class BidForm(forms.ModelForm):
    class Meta:
        model = Bid
        fields = ["bid_amount", "message"]

class AvailabilityForm(forms.ModelForm):
    class Meta:
        model = Availability
        fields = ["date", "is_available"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"})
        }

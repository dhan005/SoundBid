from django.db import models
from django.contrib.auth.models import User
from django.conf import settings
from django.urls import reverse

USER_TYPE_CHOICES = (
    ("artist", "Artist"),
    ("vendor", "Vendor"),
)


class Musician(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    stage_name = models.CharField(max_length=100)
    genre = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    profile_image = models.ImageField(upload_to="profile_images/", blank=True, null=True)
    
    # NEW: Social Media Links
    instagram_url = models.URLField(max_length=200, blank=True, null=True, help_text="Your Instagram profile URL")
    youtube_url = models.URLField(max_length=200, blank=True, null=True, help_text="Your YouTube channel URL")
    spotify_url = models.URLField(max_length=200, blank=True, null=True, help_text="Your Spotify artist URL")
    soundcloud_url = models.URLField(max_length=200, blank=True, null=True, help_text="Your SoundCloud profile URL")
    tiktok_url = models.URLField(max_length=200, blank=True, null=True, help_text="Your TikTok profile URL")
    twitter_url = models.URLField(max_length=200, blank=True, null=True, help_text="Your Twitter/X profile URL")
    facebook_url = models.URLField(max_length=200, blank=True, null=True, help_text="Your Facebook page URL")
    website_url = models.URLField(max_length=200, blank=True, null=True, help_text="Your personal website URL")

    def __str__(self):
        return self.stage_name or self.user.username

class Vendor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    business_name = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField()
    location = models.CharField(max_length=255, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    availability_calendar = models.DateField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    logo_image = models.ImageField(upload_to="profile_images/", blank=True, null=True)

    def __str__(self):
        return self.business_name or self.user.username


class VenuePost(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="posts")
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200)
    event_date = models.DateField()
    budget = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    is_open = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} — {self.vendor.business_name}"

    def get_absolute_url(self):
        return reverse("vendor_post_detail", args=[str(self.id)])

class Availability(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="availabilities")
    date = models.DateField()
    is_available = models.BooleanField(default=True)
    budget = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # NEW FIELD

    class Meta:
        unique_together = ("vendor", "date")
        ordering = ["date"]

    def __str__(self):
        return f"{self.vendor.business_name} - {self.date} ({'available' if self.is_available else 'busy'})"

class Bid(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    )
    musician = models.ForeignKey(Musician, on_delete=models.CASCADE, related_name="bids")
    venue_post = models.ForeignKey(VenuePost, on_delete=models.CASCADE, related_name="bids")
    bid_amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    def __str__(self):
        return f"Bid {self.bid_amount} by {self.musician} on {self.venue_post}"


#add available date bid
class AvailabilityBid(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
        ("audition_requested", "Audition Requested"),
        ("audition_accepted", "Audition Accepted"),
        ("audition_declined", "Audition Declined"),
    )
    musician = models.ForeignKey(Musician, on_delete=models.CASCADE, related_name="availability_bids")
    availability = models.ForeignKey(Availability, on_delete=models.CASCADE, related_name="bids")
    message = models.TextField(max_length=200, blank=True, help_text="Optional message (max 200 characters)")
    timestamp = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="pending")
    
    # NEW FIELDS
    vendor_response = models.TextField(max_length=500, blank=True, help_text="Vendor's response/notes")
    rejection_reason = models.TextField(max_length=500, blank=True, help_text="Reason for rejection")
    suggested_date = models.DateField(null=True, blank=True, help_text="Alternative date suggested by vendor")
    audition_date = models.DateTimeField(null=True, blank=True, help_text="Scheduled audition date/time")
    audition_location = models.CharField(max_length=200, blank=True, help_text="Audition location/details")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('musician', 'availability')
        ordering = ['-timestamp']

    def __str__(self):
        return f"Availability Bid by {self.musician} for {self.availability.vendor} on {self.availability.date}"
#from django.contrib import admin
#from .models import Musician,Vendor,Bid,VenuePost
# Register your models here.
#admin.site.register(Musician)
#admin.site.register(Vendor)
#admin.site.register(Bid)
#admin.site.register(VenuePost)

from django.contrib import admin
from .models import Musician, Vendor, VenuePost, Availability, Bid

@admin.register(Musician)
class MusicianAdmin(admin.ModelAdmin):
    list_display = ("stage_name", "user")

@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ("business_name", "user", "price","logo_image")

@admin.register(VenuePost)
class VenuePostAdmin(admin.ModelAdmin):
    list_display = ("title", "vendor", "event_date", "budget", "is_open")

@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = ("vendor", "date", "is_available")

@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
    list_display = ("musician", "venue_post", "bid_amount", "status", "timestamp")
    list_filter = ("status",)

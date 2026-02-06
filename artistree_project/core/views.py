from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count
from django.utils import timezone
from django.utils.timezone import now
from django.urls import reverse
from datetime import date
import calendar
from openai import OpenAI
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

from .forms import (
    SignupForm, LoginForm, MusicianProfileForm, VendorProfileForm,
    VenuePostForm, BidForm, VendorAvailabilityForm, AvailabilityBidForm
)
from .models import (
    Musician, Vendor, VenuePost, Bid, Availability, AvailabilityBid
)
from .decorators import musician_required, vendor_required


def home(request):
    return render(request, "core/home.html")


def about(request):
    return render(request, "core/about.html")


def vendors(request):
    # Get all vendors with their availability dates
    vendors_list = Vendor.objects.all().prefetch_related('availabilities')
    
    context = {
        'vendors': vendors_list,
    }
    return render(request, "core/vendors.html", context)


def contact(request):
    return render(request, "core/contact.html")


# ============================================
# AUTHENTICATION VIEWS
# ============================================

def signup(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            user_type = form.cleaned_data["user_type"]
            if user_type == "artist":
                Musician.objects.create(user=user, stage_name=user.username)
            else:
                Vendor.objects.create(user=user, business_name=user.username)
            login(request, user)
            return redirect("dashboard")
    else:
        form = SignupForm()
    return render(request, "core/signup.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                username=form.cleaned_data['username'], 
                password=form.cleaned_data['password']
            )
            if user is not None:
                login(request, user)
                
                # Respect next parameter
                next_url = request.GET.get('next') or None
                if next_url:
                    return redirect(next_url)

                # Otherwise use role_redirect
                return redirect(reverse('role_redirect'))
            else:
                messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()

    return render(request, "core/login.html", {"form": form})


@login_required 
def logout_page(request): 
    return render(request, 'core/logout_page.html')


def logout_user(request): 
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("logout_success")


def logout_success(request):
    return render(request, 'core/logout_success.html')


@login_required
def role_redirect(request):
    user = request.user

    # Check if user has a related Vendor object
    if hasattr(user, 'vendor'):
        return redirect('dashboard')

    # Check if user has a related Musician object
    elif hasattr(user, 'musician'):
        return redirect('dashboard')

    else:
        # fallback if no profile exists
        return redirect('/')


# ============================================
# PROFILE VIEWS
# ============================================

@login_required
def musician(request):
    profile = get_object_or_404(Musician, user=request.user)
    return render(request, "core/musician_profile.html", {"profile": profile})


@login_required
def vendor(request):
    profile = get_object_or_404(Vendor, user=request.user)
    return render(request, "core/vendor_profile.html", {
        "profile": profile,
        "vendor": profile
    })


@login_required
def edit_musician_profile(request):
    profile = get_object_or_404(Musician, user=request.user)

    if request.method == "POST":
        form = MusicianProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("musician_profile")
        else:
            messages.error(request, "Please correct the errors below.")
            print("Form errors:", form.errors)
    else:
        form = MusicianProfileForm(instance=profile)

    return render(request, "core/edit_musician_profile.html", {"form": form})


@login_required
def edit_vendor_profile(request):
    profile = get_object_or_404(Vendor, user=request.user)

    if request.method == "POST":
        form = VendorProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("vendor_profile")
    else:
        form = VendorProfileForm(instance=profile)

    return render(request, "core/edit_vendor_profile.html", {"form": form})


def vendor_profile(request, vendor_id):
    vendor = get_object_or_404(Vendor, id=vendor_id)
    vendor_posts = VenuePost.objects.filter(vendor=vendor)

    return render(request, "core/vendor_profile.html", {
        "vendor": vendor,
        "profile": vendor,
        "vendor_posts": vendor_posts,
    })


# ============================================
# UNIFIED DASHBOARD
# ============================================

@login_required
def dashboard(request):
    user = request.user
    tab = request.GET.get("tab", "profile")

    context = {
        "tab": tab,
        "hide_navbar": True
    }

    # =========================
    # MUSICIAN USER
    # =========================
    if hasattr(user, "musician"):
        musician = user.musician
        context["role"] = "musician"
        context["profile"] = musician
        context["musician"] = musician

        # Get open posts
        posts = VenuePost.objects.filter(is_open=True).order_by("event_date")

        # Apply filters if on vendors tab
        if tab == "vendors":
            search = request.GET.get("search", "")
            budget_min = request.GET.get("budget_min")
            budget_max = request.GET.get("budget_max")
            location = request.GET.get("location")
            event_date = request.GET.get("event_date")

            if search:
                posts = posts.filter(title__icontains=search)
            if budget_min:
                posts = posts.filter(budget__gte=budget_min)
            if budget_max:
                posts = posts.filter(budget__lte=budget_max)
            if location:
                posts = posts.filter(location__icontains=location)
            if event_date:
                posts = posts.filter(event_date=event_date)

            context.update({
                "search": search,
                "budget_min": budget_min,
                "budget_max": budget_max,
                "location": location,
                "event_date": event_date,
            })

        context["open_posts"] = posts
        context["posts"] = posts

        # Bids
        context["my_bids"] = musician.bids.select_related("venue_post").order_by("-timestamp")
        musician_bids = Bid.objects.filter(musician=musician)
        context["bids_by_post"] = {bid.venue_post.id: bid for bid in musician_bids}

        # Availability bids
        availability_bids = AvailabilityBid.objects.filter(
            musician=musician
        ).exclude(status="cancelled")

        context["availability_bids_by_id"] = {
            bid.availability.id: bid for bid in availability_bids
        }
        context["my_availability_bids"] = availability_bids

        # =========================
        # AVAILABILITY BID STATISTICS (BAR CHART)
        # =========================
        status_order = ["pending", "accepted", "rejected", "cancelled"]
        label_map = {
            "pending": "Pending",
            "accepted": "Accepted",
            "rejected": "Rejected",
            "cancelled": "Cancelled",
        }

        status_counts = (
            AvailabilityBid.objects
            .filter(musician=musician)
            .values("status")
            .annotate(count=Count("status"))
        )

        labels = []
        values = []

        for status in status_order:
            labels.append(label_map[status])
            value = next(
                (item["count"] for item in status_counts if item["status"] == status),
                0
            )
            values.append(value)

        context["avail_bid_labels"] = labels
        context["avail_bid_values"] = values

        # Vendors
        context["all_vendors"] = Vendor.objects.all().prefetch_related("availabilities")

    # =========================
    # VENDOR USER
    # =========================
    elif hasattr(user, "vendor"):
        vendor = user.vendor
        context["role"] = "vendor"
        context["profile"] = vendor
        context["vendor"] = vendor

        posts = vendor.posts.order_by("-created_at")
        context["posts"] = posts
        context["incoming_bids"] = Bid.objects.filter(
            venue_post__vendor=vendor
        ).order_by("-timestamp")
        context["availabilities"] = vendor.availabilities.order_by("date")[:30]
        
        # =========================
        # AVAILABILITY BID STATISTICS FOR VENDOR
        # =========================
        vendor_avail_bids = AvailabilityBid.objects.filter(
            availability__vendor=vendor
        )
        
        # For incoming_bids tab - get all availability bids
        context["incoming_avail_bids"] = vendor_avail_bids.select_related(
            'musician', 'availability'
        ).order_by('-timestamp')
        
        # Count by status
        status_order = ["pending", "accepted", "rejected", "cancelled"]
        label_map = {
            "pending": "Pending",
            "accepted": "Accepted",
            "rejected": "Rejected",
            "cancelled": "Cancelled",
        }
        
        status_counts = vendor_avail_bids.values("status").annotate(count=Count("status"))
        
        vendor_avail_labels = []
        vendor_avail_values = []
        
        for status in status_order:
            vendor_avail_labels.append(label_map[status])
            value = next(
                (item["count"] for item in status_counts if item["status"] == status),
                0
            )
            vendor_avail_values.append(value)
        
        context["vendor_avail_bid_labels"] = vendor_avail_labels
        context["vendor_avail_bid_values"] = vendor_avail_values
        
        # Count total availability bids by status for stat cards
        context["avail_bids_pending"] = vendor_avail_bids.filter(status="pending").count()
        context["avail_bids_accepted"] = vendor_avail_bids.filter(status="accepted").count()
        context["avail_bids_rejected"] = vendor_avail_bids.filter(status="rejected").count()
        context["avail_bids_audition"] = vendor_avail_bids.filter(
            status__in=["audition_requested", "audition_accepted"]
        ).count()
        
        # =========================
        # BIDS PER POST CHART DATA
        # =========================
        post_titles = []
        bid_counts = []
        
        for p in posts:
            post_titles.append(p.title)
            bid_counts.append(p.bids.count())
        
        context["post_titles"] = post_titles
        context["bid_counts"] = bid_counts
        
        # =========================
        # MONTHLY POSTS CHART DATA (Last 6 Months)
        # =========================
        monthly_labels = []
        monthly_values = []
        
        today = now().date()
        current_year = today.year
        current_month = today.month
        
        for i in range(6):
            month = current_month - i
            year = current_year
            if month <= 0:
                month += 12
                year -= 1
            label = now().replace(year=year, month=month, day=1).strftime("%b")
            monthly_labels.append(label)
            monthly_values.append(
                posts.filter(created_at__year=year, created_at__month=month).count()
            )
        
        monthly_labels.reverse()
        monthly_values.reverse()
        
        context["monthly_labels"] = monthly_labels
        context["monthly_values"] = monthly_values
        
        # =========================
        # CALENDAR DATA
        # =========================
        cal = calendar.Calendar()
        year = today.year
        month = today.month
        
        month_days = cal.monthdatescalendar(year, month)
        
        # Build availability dictionary for quicker access
        vendor_dates = {
            a.date: a.is_available for a in vendor.availabilities.all()
        }
        
        # Attach availability flags into calendar grid
        calendar_data = []
        for week in month_days:
            week_row = []
            for d in week:
                week_row.append({
                    "date": d,
                    "in_month": d.month == month,
                    "is_available": vendor_dates.get(d, None),
                })
            calendar_data.append(week_row)
        
        context["calendar_data"] = calendar_data
        context["month_name"] = calendar.month_name[month]
        context["year"] = year
        
        edit_id = request.GET.get("edit")
        if edit_id:
            try:
                context["editing"] = Availability.objects.get(id=edit_id, vendor=vendor)
            except Availability.DoesNotExist:
                pass

    return render(request, "core/dashboard.html", context)


# ============================================
# LEGACY DASHBOARD VIEWS (Keep for backwards compatibility)
# ============================================

@login_required
@musician_required
def musician_dashboard(request):
    musician = request.user.musician

    posts = VenuePost.objects.filter(is_open=True).order_by("event_date")
    my_bids = musician.bids.select_related("venue_post").order_by("-timestamp")

    # BID STATUS DISTRIBUTION
    bid_status_count = my_bids.values("status").annotate(count=Count("status"))

    status_order = ["Pending", "Accepted", "Rejected"]
    bid_status_labels_clean = []
    bid_status_values_clean = []

    for s in status_order:
        bid_status_labels_clean.append(s)
        value = next((item["count"] for item in bid_status_count
                      if item["status"].lower() == s.lower()), 0)
        bid_status_values_clean.append(value)

    # MONTHLY BID ACTIVITY
    monthly_labels = []
    monthly_values = []

    today = now().date()
    current_year = today.year
    current_month = today.month

    for i in range(6):
        month = current_month - i
        year = current_year

        if month <= 0:
            month += 12
            year -= 1

        label = now().replace(year=year, month=month, day=1).strftime("%b")
        monthly_labels.append(label)

        monthly_count = my_bids.filter(timestamp__year=year, timestamp__month=month).count()
        monthly_values.append(monthly_count)

    monthly_labels.reverse()
    monthly_values.reverse()

    return render(
        request,
        "core/musician_dashboard.html",
        {
            "posts": posts,
            "my_bids": my_bids,
            "bid_status_labels": bid_status_labels_clean,
            "bid_status_values": bid_status_values_clean,
            "monthly_labels": monthly_labels,
            "monthly_values": monthly_values,
        },
    )


@login_required
@vendor_required
def vendor_dashboard(request):
    vendor = request.user.vendor

    posts = vendor.posts.order_by("-created_at")
    incoming_bids = Bid.objects.filter(venue_post__vendor=vendor).order_by("-timestamp")
    availabilities = vendor.availabilities.filter(date__gte=date.today()).order_by("date")[:30]

    # Chart data
    post_titles = []
    bid_counts = []

    for p in posts:
        post_titles.append(p.title)
        bid_counts.append(p.bids.count())

    monthly_labels = []
    monthly_values = []

    today = now().date()
    current_year = today.year
    current_month = today.month

    for i in range(6):
        month = current_month - i
        year = current_year
        if month <= 0:
            month += 12
            year -= 1
        label = now().replace(year=year, month=month, day=1).strftime("%b")
        monthly_labels.append(label)
        monthly_values.append(
            posts.filter(created_at__year=year, created_at__month=month).count()
        )

    monthly_labels.reverse()
    monthly_values.reverse()

    # Calendar
    cal = calendar.Calendar()
    year = today.year
    month = today.month

    month_days = cal.monthdatescalendar(year, month)

    vendor_dates = {
        a.date: a.is_available for a in vendor.availabilities.all()
    }

    calendar_data = []
    for week in month_days:
        week_row = []
        for d in week:
            week_row.append({
                "date": d,
                "in_month": d.month == month,
                "is_available": vendor_dates.get(d, None),
            })
        calendar_data.append(week_row)

    return render(
        request,
        "core/vendor_dashboard.html",
        {
            "vendor": vendor,
            "posts": posts,
            "incoming_bids": incoming_bids,
            "availabilities": availabilities,
            "post_titles": post_titles,
            "bid_counts": bid_counts,
            "monthly_labels": monthly_labels,
            "monthly_values": monthly_values,
            "calendar_data": calendar_data,
            "month_name": calendar.month_name[month],
            "year": year,
        },
    )


# ============================================
# MUSICIAN BIDDING VIEWS
# ============================================

@login_required
@musician_required
def submit_bid(request, post_id):
    musician = request.user.musician
    post = get_object_or_404(VenuePost, id=post_id)

    # Prevent duplicate bids
    existing = Bid.objects.filter(musician=musician, venue_post=post).first()
    if existing:
        messages.error(request, "You already placed a bid on this post.")
        return redirect("/dashboard/?tab=vendors")

    if request.method == "POST":
        form = BidForm(request.POST, post=post)
        if form.is_valid():
            bid = form.save(commit=False)
            bid.musician = musician
            bid.venue_post = post
            bid.save()
            messages.success(request, "Bid submitted successfully!")
            return redirect("/dashboard/?tab=vendors")
    else:
        form = BidForm(post=post, initial={"bid_amount": post.budget})

    return render(request, "core/submit_bid.html", {
        "form": form,
        "post": post,
    })


@login_required
@musician_required
def submit_availability_bid(request, availability_id):
    musician = request.user.musician
    availability = get_object_or_404(Availability, id=availability_id)
    
    # Check if there's an existing bid (including cancelled ones)
    existing = AvailabilityBid.objects.filter(
        musician=musician, 
        availability=availability
    ).first()
    
    if existing:
        # If the bid was cancelled, reactivate it instead of creating a new one
        if existing.status == 'cancelled':
            if request.method == "POST":
                message = request.POST.get('message', '')
                existing.message = message[:200]
                existing.status = 'pending'
                existing.save()
                messages.success(request, f"Booking request resubmitted for {availability.date.strftime('%B %d, %Y')}!")
                return redirect("/dashboard/?tab=vendors")
        else:
            # Bid already exists and is active
            messages.error(request, "You already placed a bid on this date.")
            return redirect("/dashboard/?tab=vendors")
    
    # No existing bid - create a new one
    if request.method == "POST":
        message = request.POST.get('message', '')
        
        bid = AvailabilityBid.objects.create(
            musician=musician,
            availability=availability,
            message=message[:200]
        )
        
        messages.success(request, f"Booking request submitted for {availability.date.strftime('%B %d, %Y')}!")
        return redirect("/dashboard/?tab=vendors")
    
    messages.error(request, "Invalid request method.")
    return redirect("/dashboard/?tab=vendors")


@login_required
@musician_required
def cancel_availability_bid(request, bid_id):
    musician = request.user.musician
    bid = get_object_or_404(AvailabilityBid, id=bid_id, musician=musician)
    
    if bid.status == "pending":
        bid.status = "cancelled"
        bid.save()
        messages.success(request, "Your bid has been cancelled.")
    else:
        messages.error(request, f"Cannot cancel a bid with status: {bid.status}")
    
    return redirect("/dashboard/?tab=vendors")


@login_required
@musician_required
def respond_to_audition(request, bid_id):
    musician = request.user.musician
    bid = get_object_or_404(AvailabilityBid, id=bid_id, musician=musician)
    
    if request.method == "POST":
        action = request.POST.get("action")
        
        if action == "accept_audition":
            bid.status = "audition_accepted"
            bid.save()
            messages.success(request, "You've accepted the audition request!")
            
        elif action == "decline_audition":
            bid.status = "audition_declined"
            bid.save()
            messages.info(request, "You've declined the audition request.")
            
        elif action == "accept_suggested_date":
            # Create a new bid for the suggested date
            try:
                new_availability = Availability.objects.get(
                    vendor=bid.availability.vendor,
                    date=bid.suggested_date
                )
                # Check if musician already bid on this date
                existing_bid = AvailabilityBid.objects.filter(
                    musician=musician,
                    availability=new_availability
                ).exclude(status='cancelled').first()
                
                if not existing_bid:
                    AvailabilityBid.objects.create(
                        musician=musician,
                        availability=new_availability,
                        message=f"Accepting suggested date from previous bid"
                    )
                    messages.success(request, "New bid placed for suggested date!")
                else:
                    messages.warning(request, "You already have a bid for that date.")
            except Availability.DoesNotExist:
                messages.error(request, "The suggested date is no longer available.")
        
        return redirect("/dashboard/?tab=venues")
    
    return redirect("/dashboard/?tab=venues")


@login_required
def musician_vendor_list(request):
    musician = request.user.musician

    posts = VenuePost.objects.filter(
        is_open=True,
        event_date__gte=timezone.now().date()
    ).order_by("-created_at")

    # FILTERS
    search = request.GET.get("search", "")
    budget_min = request.GET.get("budget_min")
    budget_max = request.GET.get("budget_max")
    location = request.GET.get("location")
    event_date = request.GET.get("event_date")

    if search:
        posts = posts.filter(title__icontains=search)
    if budget_min:
        posts = posts.filter(budget__gte=budget_min)
    if budget_max:
        posts = posts.filter(budget__lte=budget_max)
    if location:
        posts = posts.filter(location__icontains=location)
    if event_date:
        posts = posts.filter(event_date=event_date)

    # BIDS by the musician
    musician_bids = Bid.objects.filter(musician=musician)
    bids_by_post = {bid.venue_post.id: bid for bid in musician_bids}

    return render(request, "core/musician_vendor_list.html", {
        "posts": posts,
        "bids_by_post": bids_by_post,
        "search": search,
        "budget_min": budget_min,
        "budget_max": budget_max,
        "location": location,
        "event_date": event_date,
    })


# ============================================
# VENDOR POST & BID MANAGEMENT VIEWS
# ============================================

@login_required
@vendor_required
def create_post(request):
    vendor = request.user.vendor
    if request.method == "POST":
        form = VenuePostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.vendor = vendor
            post.save()
            messages.success(request, "Venue post created.")
            return redirect("vendor_dashboard")
    else:
        form = VenuePostForm()
    return render(request, "core/create_post.html", {"form": form})


@login_required
@vendor_required
def manage_bid(request, bid_id):
    vendor = request.user.vendor
    bid = get_object_or_404(Bid, id=bid_id, venue_post__vendor=vendor)
    
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "accept":
            bid.status = "accepted"
            bid.save()
            # Optionally close the post
            bid.venue_post.is_open = False
            bid.venue_post.save()
            messages.success(request, "Bid accepted.")
        elif action == "reject":
            bid.status = "rejected"
            bid.save()
            messages.info(request, "Bid rejected.")
        return redirect("vendor_dashboard")
    
    return render(request, "core/manage_bid.html", {"bid": bid})


@login_required
@vendor_required
def manage_availability_bid(request, bid_id):
    vendor = request.user.vendor
    bid = get_object_or_404(AvailabilityBid, id=bid_id, availability__vendor=vendor)
    
    if request.method == "POST":
        action = request.POST.get("action")
        
        if action == "approve":
            bid.status = "accepted"
            bid.vendor_response = request.POST.get("vendor_response", "")
            bid.save()
            messages.success(request, f"Bid from {bid.musician.stage_name} has been approved!")
            
        elif action == "request_audition":
            bid.status = "audition_requested"
            bid.audition_date = request.POST.get("audition_date")
            bid.audition_location = request.POST.get("audition_location", "")
            bid.vendor_response = request.POST.get("vendor_response", "")
            bid.save()
            messages.success(request, f"Audition request sent to {bid.musician.stage_name}!")
            
        elif action == "deny":
            bid.status = "rejected"
            bid.rejection_reason = request.POST.get("rejection_reason", "")
            bid.save()
            messages.info(request, f"Bid from {bid.musician.stage_name} has been rejected.")
            
        elif action == "suggest_date":
            bid.status = "rejected"
            bid.rejection_reason = request.POST.get("rejection_reason", "")
            bid.suggested_date = request.POST.get("suggested_date")
            bid.save()
            messages.info(request, f"Alternative date suggested to {bid.musician.stage_name}.")
        
        return redirect("/dashboard/?tab=incoming_bids")
    
    return redirect("/dashboard/?tab=incoming_bids")


# ============================================
# VENDOR AVAILABILITY MANAGEMENT
# ============================================

@login_required
@vendor_required
def vendor_availability(request):
    vendor = request.user.vendor
    
    # Check if we're editing an existing availability
    edit_id = request.GET.get('edit')
    editing = None
    if edit_id:
        try:
            editing = Availability.objects.get(id=edit_id, vendor=vendor)
        except Availability.DoesNotExist:
            messages.error(request, "Availability not found.")
            return redirect("/dashboard/?tab=availability")

    if request.method == "POST":
        availability_id = request.POST.get('availability_id')
        
        if availability_id:
            # UPDATE existing availability
            try:
                availability = Availability.objects.get(id=availability_id, vendor=vendor)
                form = VendorAvailabilityForm(request.POST, instance=availability)
                if form.is_valid():
                    form.save()
                    messages.success(request, "Availability updated successfully!")
                else:
                    messages.error(request, "Please correct the errors in the form.")
                    print("Form errors:", form.errors)
            except Availability.DoesNotExist:
                messages.error(request, "Availability not found.")
        else:
            # CREATE new availability
            form = VendorAvailabilityForm(request.POST)
            if form.is_valid():
                availability = form.save(commit=False)
                availability.vendor = vendor
                availability.save()
                messages.success(request, "Availability added!")
            else:
                messages.error(request, "Please correct the errors in the form.")
                print("Form errors:", form.errors)
        
        return redirect("/dashboard/?tab=availability")
    
    else:
        form = VendorAvailabilityForm(instance=editing) if editing else VendorAvailabilityForm()

    # All dates this vendor has added
    availabilities = Availability.objects.filter(vendor=vendor).order_by("date")

    return render(request, "core/tabs/vendor_availability.html", {
        "form": form,
        "availabilities": availabilities,
        "editing": editing,
    })


@login_required
@vendor_required
def delete_availability(request, availability_id):
    availability = get_object_or_404(Availability, id=availability_id, vendor=request.user.vendor)
    availability.delete()
    messages.success(request, "Availability removed.")
    return redirect("vendor_dashboard")

#musician profile
def musician_profile(request, musician_id):
    musician = get_object_or_404(Musician, id=musician_id)
    
    # Get musician's bid history (optional - for vendors to see track record)
    musician_bids = Bid.objects.filter(musician=musician).select_related('venue_post')
    
    context = {
        "musician": musician,
        "profile": musician,
        "musician_bids": musician_bids,
    }
    
    return render(request, "core/musician_profile.html", context)



#openAI - Sona 
from openai import OpenAI
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

@login_required
def sona_chat(request):
    """Render SONA chat interface"""
    return render(request, 'core/sona_chat.html')

@csrf_exempt
def sona_api(request):
    """Handle SONA chat messages - no login required so anyone can ask questions"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '')
        conversation_history = data.get('history', [])
        
        # Initialize OpenAI client
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        # Build conversation
        messages = [
            {
                "role": "system",
                "content": """You are SONA, the friendly AI assistant for SoundBid - a marketplace connecting musicians with venues.

**About SoundBid:**
SoundBid is a platform where musicians can find gigs and venues can find talented performers.

**For Musicians:**
- Create a profile with your bio, genre, and social media links
- Browse venue posts by location, budget, and date
- Place bids on performance opportunities
- Set your availability calendar so venues can book you directly
- Track your bids (pending, accepted, rejected)
- View your dashboard with all your opportunities

**For Venues:**
- Create a business profile with location and details
- Post performance opportunities with dates, budgets, and requirements
- Review incoming bids from musicians
- Set available dates for musicians to bid on
- Accept or reject bids
- Request auditions before finalizing bookings
- View musician profiles and social media

**Key Features:**
- Bidding system for gigs
- Availability calendar for both parties
- Profile management with social media integration
- Dashboard for tracking all activities
- Direct messaging between musicians and venues

**Common Questions:**
- "How do I sign up?" → Click "Sign Up" button, choose Musician or Venue
- "How do I find gigs?" → Browse the Venue page or go to Dashboard > Vendors tab
- "How do I post a gig?" → Go to Dashboard > Your Posts > Create New Post
- "What's the bidding process?" → Musicians submit bids, venues review and accept/reject
- "Can I see musician profiles?" → Yes, venues can view full profiles including social media
- "How do I set my availability?" → Dashboard > Availability tab

Be helpful, friendly, and concise. Use emojis occasionally to be personable. If someone asks about features not mentioned, say you're not sure but they can explore the platform or contact support."""
            }
        ]
        
        # Add conversation history
        for msg in conversation_history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add current message
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        # Call OpenAI API
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Cheaper and faster than gpt-4
            messages=messages,
            max_tokens=500,
            temperature=0.7
        )
        
        assistant_message = response.choices[0].message.content
        
        return JsonResponse({
            'message': assistant_message,
            'success': True
        })
        
    except Exception as e:
        print(f"SONA API Error: {e}")
        return JsonResponse({
            'error': 'Sorry, I encountered an error. Please try again.',
            'success': False
        }, status=500)
from django.shortcuts import render, redirect
from .forms import SignupForm, LoginForm
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Musician,Vendor, VenuePost, Musician, Bid, Availability
from .forms import MusicianProfileForm, VendorProfileForm,VenuePostForm, BidForm, AvailabilityForm
from django.contrib import messages
from django.utils import timezone
from datetime import date
from .decorators import musician_required, vendor_required
from django.db.models import Count
from django.utils.timezone import now



def home(request):
    return render(request, "core/home.html")




def about(request):
    return render(request, "core/about.html")




def vendors(request):
    return render(request, "core/vendors.html")




def contact(request):
    return render(request, "core/contact.html")




#update sign up 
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
            if user_type == "artist":
                return redirect("musician_dashboard")
            return redirect("vendor_dashboard")
    else:
        form = SignupForm()
    return render(request, "core/signup.html", {"form": form})

def login_view(request):
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(username=form.cleaned_data['username'], password=form.cleaned_data['password'])
            if user is not None:
                login(request, user)
                
                # Respect next parameter
                next_url = request.GET.get('next') or None
                if next_url:
                    return redirect(next_url)

                # Otherwise use role_redirect
                from django.urls import reverse
                return redirect(reverse('role_redirect'))

            else:
                messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()

    return render(request, "core/login.html", {"form": form})





@login_required
def role_redirect(request):
    user = request.user

    # Check if user has a related Vendor object
    if hasattr(user, 'vendor'):
        return redirect('vendor_profile')  # your vendor page

    # Check if user has a related Musician object
    elif hasattr(user, 'musician'):
        return redirect('musician_profile')  # your musician page

    else:
        # fallback if no profile exists
        return redirect('/')
#profile pages for musicians and vendors
@login_required
def musician(request):
    profile = get_object_or_404(Musician, user=request.user)
    return render(request, "core/musician_profile.html", {"profile": profile})

@login_required
def vendor(request):
    profile = get_object_or_404(Vendor, user=request.user)
    return render(request, "core/vendor_profile.html", {"profile": profile})

#edit profile pages 
@login_required
def edit_musician_profile(request):
    profile = get_object_or_404(Musician, user=request.user)

    if request.method == "POST":
        form = MusicianProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect("musician_profile")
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
            return redirect("vendor_profile")
    else:
        form = VendorProfileForm(instance=profile)

    return render(request, "core/edit_vendor_profile.html", {"form": form})


###### users dashboard and information

@login_required
@musician_required
def musician_dashboard(request):
    musician = request.user.musician

    # Existing logic
    posts = VenuePost.objects.filter(is_open=True).order_by("event_date")
    my_bids = musician.bids.select_related("venue_post").order_by("-timestamp")

    # ============================================
    # 1. BID STATUS DISTRIBUTION (Pie Chart)
    # ============================================
    bid_status_count = my_bids.values("status").annotate(count=Count("status"))

    bid_status_labels = [item["status"].capitalize() for item in bid_status_count]
    bid_status_values = [item["count"] for item in bid_status_count]

    # Ensure empty statuses show as zero (optional but cleaner)
    status_order = ["Pending", "Accepted", "Rejected"]
    bid_status_labels_clean = []
    bid_status_values_clean = []

    for s in status_order:
        bid_status_labels_clean.append(s)
        value = next((item["count"] for item in bid_status_count
                      if item["status"].lower() == s.lower()), 0)
        bid_status_values_clean.append(value)

    # ============================================
    # 2. MONTHLY BID ACTIVITY (Last 6 Months)
    # ============================================
    monthly_labels = []
    monthly_values = []

    today = now().date()
    current_year = today.year
    current_month = today.month

    for i in range(6):
        # Calculate month (go backward)
        month = current_month - i
        year = current_year

        if month <= 0:
            month += 12
            year -= 1

        # Label (e.g., "Jan", "Feb")
        label = now().replace(year=year, month=month, day=1).strftime("%b")
        monthly_labels.append(label)

        # Count bids for that month
        monthly_count = my_bids.filter(timestamp__year=year, timestamp__month=month).count()
        monthly_values.append(monthly_count)

    # Reverse chronological order → oldest to newest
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
@musician_required
def submit_bid(request, post_id):
    musician = request.user.musician
    post = get_object_or_404(VenuePost, id=post_id)
    # prevent double-bid by same musician on same post (optional)
    existing = Bid.objects.filter(musician=musician, venue_post=post).first()
    if existing:
        messages.error(request, "You already placed a bid on this post.")
        return redirect("musician_dashboard")

    if request.method == "POST":
        form = BidForm(request.POST)
        if form.is_valid():
            bid = form.save(commit=False)
            bid.musician = musician
            bid.venue_post = post
            bid.save()
            messages.success(request, "Bid submitted!")
            return redirect("musician_dashboard")
    else:
        form = BidForm(initial={"bid_amount": post.budget})
    return render(request, "core/submit_bid.html", {"form": form, "post": post})

@login_required
@vendor_required
def vendor_dashboard(request):
    vendor = request.user.vendor
    posts = vendor.posts.order_by("-created_at")
    incoming_bids = Bid.objects.filter(venue_post__vendor=vendor).order_by("-timestamp")
    availabilities = vendor.availabilities.filter(date__gte=date.today()).order_by("date")[:30]
    return render(request, "core/vendor_dashboard.html", {
        "vendor": vendor, "posts": posts, "incoming_bids": incoming_bids, "availabilities": availabilities
    })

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
            # optionally close the post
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
def availability_manage(request):
    vendor = request.user.vendor
    if request.method == "POST":
        form = AvailabilityForm(request.POST)
        if form.is_valid():
            av = form.save(commit=False)
            av.vendor = vendor
            av.save()
            messages.success(request, "Availability updated.")
            return redirect("availability_manage")
    else:
        form = AvailabilityForm()
    availabilities = vendor.availabilities.order_by("-date")[:60]
    return render(request, "core/availability_manage.html", {"form": form, "availabilities": availabilities})

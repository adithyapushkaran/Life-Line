from functools import wraps
from django.shortcuts import redirect, render

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.contrib.auth import authenticate, login as auth_login, logout


# Role helpers & decorators

def _is_rescuer(user):
    return user.is_authenticated and user.groups.filter(name='rescue').exists()


def _is_admin(user):
    return user.is_authenticated and (user.is_superuser or user.groups.filter(name='admin').exists() or not _is_rescuer(user))


def _dashboard_for_user(user):
    return 'rescue_dashboard' if _is_rescuer(user) else 'dashboard'


def admin_required(view_func):
    @wraps(view_func)
    @login_required(login_url='login')
    def _wrapped(request, *args, **kwargs):
        if not _is_admin(request.user):
            return redirect('rescue_dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped


def rescuer_required(view_func):
    @wraps(view_func)
    @login_required(login_url='rescue_login')
    def _wrapped(request, *args, **kwargs):
        if not (_is_rescuer(request.user) or request.user.is_superuser):
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped

def signup(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname', '').strip()
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not password:
            return render(request, 'register.html', {'error': 'Username and password are required.'})
        if confirm_password and password != confirm_password:
            return render(request, 'register.html', {'error': 'Passwords do not match.'})
        if User.objects.filter(username=username).exists():
            return render(request, 'register.html', {'error': 'Username already exists.'})

        user = User.objects.create_user(username=username, password=password, first_name=fullname)
        role = 'rescue' if request.POST.get('role', 'admin').strip().lower() == 'rescue' else 'admin'
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
        user.save()

        return render(request, 'login.html', {'message': 'User created successfully. Please log in.'})

    return render(request, 'register.html')

def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        user = authenticate(request, username=username, password=password)

        if user is not None:    
            auth_login(request, user)
            return redirect(_dashboard_for_user(user))
        else:
            return render(request, 'login.html', {'error': 'Invalid username or password.'})

    return render(request, 'login.html')

def user_logout(request):
    logout(request)
    return render(request, 'login.html', {'message': 'Logged out successfully.'})


# Webapp views

def index(request):
    return render(request, 'welcome.html')


@admin_required
def dashboard(request):
    return render(request, 'dashboard.html')


@admin_required
def disaster(request):
    return render(request, 'disaster.html')


@admin_required
def village(request):
    return render(request, 'village.html')


@admin_required
def hospital(request):
    return render(request, 'hospital.html')


@admin_required
def resource(request):
    return render(request, 'resource.html')


@admin_required
def villages(request):
    return render(request, 'villages.html')


@admin_required
def edit_village(request):
    return render(request, 'edit_village.html')


@admin_required
def resources(request):
    return render(request, 'resources.html')


@admin_required
def edit_resource(request):
    return render(request, 'edit_resource.html')


@admin_required
def assign_task(request):
    return render(request, 'assign_task.html')


@admin_required
def success(request):
    return render(request, 'success.html')


@admin_required
def village_success(request):
    return render(request, 'village_success.html')


def rescue_login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            if not (_is_rescuer(user) or user.is_superuser):
                return render(request, 'rescue_login.html', {'error': 'Access denied: Rescuer role required.'})
            auth_login(request, user)
            return redirect('rescue_dashboard')
        return render(request, 'rescue_login.html', {'error': 'Invalid username or password.'})

    return render(request, 'rescue_login.html')


@rescuer_required
def rescue_dashboard(request):
    return render(request, 'rescue_dashboard.html')


@rescuer_required
def rescue_disasters(request):
    return render(request, 'rescue_disasters.html')


@rescuer_required
def rescue_villages(request):
    return render(request, 'rescue_villages.html')


@rescuer_required
def rescue_tasks(request):
    return render(request, 'rescue_tasks.html')

def register(request):
    return render(request, 'register.html')






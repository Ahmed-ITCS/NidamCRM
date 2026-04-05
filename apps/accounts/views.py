from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.urls import reverse_lazy
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta

from apps.crm.models import Customer, Interaction
from apps.quotations.models import Quotation
from apps.invoices.models import Invoice

from .forms import LoginForm, RegisterForm, UserProfileForm, UserManagementForm, CustomPasswordResetForm, CustomSetPasswordForm
from .decorators import role_required

User = get_user_model()


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.get_full_name()}!')
        return redirect(request.GET.get('next', 'dashboard'))
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def dashboard_view(request):
    user = request.user
    context = {'user': user}

    if user.is_manager:
        context.update({
            'total_customers': Customer.objects.count(),
            'total_quotations': Quotation.objects.count(),
            'total_invoices': Invoice.objects.count(),
            'pending_invoices': Invoice.objects.filter(status='pending').count(),
            'overdue_invoices': Invoice.objects.filter(status='overdue').count(),
            'recent_customers': Customer.objects.order_by('-created_at')[:5],
            'recent_quotations': Quotation.objects.order_by('-created_at')[:5],
            'recent_invoices': Invoice.objects.order_by('-created_at')[:5],
            'recent_interactions': Interaction.objects.order_by('-created_at')[:5],
            'draft_quotations': Quotation.objects.filter(status='draft').count(),
            'accepted_quotations': Quotation.objects.filter(status='accepted').count(),
        })
    elif user.is_customer_role:
        try:
            customer = Customer.objects.get(user=user)
            context.update({
                'customer': customer,
                'my_quotations': Quotation.objects.filter(customer=customer).order_by('-created_at')[:5],
                'my_invoices': Invoice.objects.filter(customer=customer).order_by('-created_at')[:5],
            })
        except Customer.DoesNotExist:
            pass

    return render(request, 'accounts/dashboard.html', context)


@login_required
def profile_view(request):
    form = UserProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated successfully.')
        return redirect('profile')
    return render(request, 'accounts/profile.html', {'form': form})


@login_required
@role_required('admin')
def user_list_view(request):
    users = User.objects.all().order_by('first_name')
    query = request.GET.get('q', '')
    role_filter = request.GET.get('role', '')
    if query:
        users = users.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(email__icontains=query))
    if role_filter:
        users = users.filter(role=role_filter)
    return render(request, 'accounts/user_list.html', {
        'users': users, 'query': query, 'role_filter': role_filter, 'roles': User.Role.choices
    })


@login_required
@role_required('admin')
def user_create_view(request):
    from .forms import RegisterForm
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.role = request.POST.get('role', 'sales')
        user.save()
        messages.success(request, f'User {user.get_full_name()} created successfully.')
        return redirect('user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Create User', 'roles': User.Role.choices})


@login_required
@role_required('admin')
def user_edit_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    form = UserManagementForm(request.POST or None, instance=user_obj)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'User updated successfully.')
        return redirect('user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Edit User', 'user_obj': user_obj})


@login_required
@role_required('admin')
def user_delete_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        user_obj.delete()
        messages.success(request, 'User deleted successfully.')
        return redirect('user_list')
    return render(request, 'accounts/user_confirm_delete.html', {'user_obj': user_obj})


class CustomPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    template_name = 'accounts/password_reset.html'
    success_url = reverse_lazy('password_reset_done')
    email_template_name = 'accounts/password_reset_email.html'


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    form_class = CustomSetPasswordForm
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('password_reset_complete')

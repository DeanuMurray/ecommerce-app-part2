from django.urls import path, include, reverse_lazy
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='logout'),
    # Override PasswordResetView to use namespaced success_url
    path(
        'password_reset/',
        PasswordResetView.as_view(
            success_url=reverse_lazy('accounts:password_reset_done')
        ),
        name='password_reset',
    ),
    # Override PasswordResetConfirmView too: its default success_url hardcodes
    # 'password_reset_complete' without the 'accounts' namespace, which breaks
    # reverse() because urls.py includes this app under app_name='accounts'.
    path(
        'reset/<uidb64>/<token>/',
        PasswordResetConfirmView.as_view(
            success_url=reverse_lazy('accounts:password_reset_complete')
        ),
        name='password_reset_confirm',
    ),
    # Django built-in auth views (login, password reset done/complete, etc.)
    path('', include('django.contrib.auth.urls')),
]

"""
URL-маршруты для API аутентификации и авторизации.
"""

from django.urls import path
from . import views

urlpatterns = [
    # Аутентификация
    path('auth/register/', views.RegisterView.as_view(), name='register'),
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path('auth/logout/', views.LogoutView.as_view(), name='logout'),
    path('auth/me/', views.MeView.as_view(), name='me'),

    # Профиль пользователя
    path('auth/profile/', views.ProfileView.as_view(), name='profile'),
    path('auth/change-password/', views.ChangePasswordView.as_view(), name='change-password'),

    # Роли
    path('roles/', views.RoleListView.as_view(), name='role-list'),
    path('roles/<int:role_id>/', views.RoleDetailView.as_view(), name='role-detail'),

    # Управление пользователями (admin)
    path('admin/users/', views.AdminUserListView.as_view(), name='admin-user-list'),
    path('admin/users/<uuid:user_id>/', views.AdminUserDetailView.as_view(), name='admin-user-detail'),

    # Бизнес-элементы
    path('elements/', views.BusinessElementListView.as_view(), name='element-list'),

    # Правила доступа
    path('access-rules/', views.AccessRuleListView.as_view(), name='access-rule-list'),
    path('access-rules/<int:rule_id>/', views.AccessRuleDetailView.as_view(), name='access-rule-detail'),

    # Mock-views для бизнес-объектов
    path('products/', views.ProductListView.as_view(), name='product-list'),
    path('orders/', views.OrderListView.as_view(), name='order-list'),
    path('shops/', views.ShopListView.as_view(), name='shop-list'),
]

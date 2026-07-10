"""
Модуль проверки прав доступа.
"""

from django.http import JsonResponse
from django.contrib.auth.models import AnonymousUser
from .models import AccessRule, BusinessElement


def get_user_access_rules(user, element_name):
    """Получить правила доступа пользователя для бизнес-элемента."""
    if not user or isinstance(user, AnonymousUser) or not hasattr(user, 'role') or not user.role:
        return None

    try:
        element = BusinessElement.objects.get(name=element_name)
        rule = AccessRule.objects.get(role=user.role, element=element)
        return rule
    except (BusinessElement.DoesNotExist, AccessRule.DoesNotExist):
        return None


def check_permission(user, element_name, permission_type, is_owner=False):
    """Проверить, имеет ли пользователь определенное право доступа."""
    rule = get_user_access_rules(user, element_name)

    if rule is None:
        return False

    if permission_type == 'read':
        return rule.read_all_permission or (is_owner and rule.read_permission)
    elif permission_type == 'create':
        return rule.create_permission
    elif permission_type == 'update':
        return rule.update_all_permission or (is_owner and rule.update_permission)
    elif permission_type == 'delete':
        return rule.delete_all_permission or (is_owner and rule.delete_permission)

    return False


def check_auth(request):
    """Проверить аутентификацию пользователя."""
    if not request.user or isinstance(request.user, AnonymousUser):
        return JsonResponse({'error': 'Необходима аутентификация. Ошибка 401.'}, status=401)
    return None


def check_admin(request):
    """Проверить, является ли пользователь администратором."""
    auth_error = check_auth(request)
    if auth_error:
        return auth_error

    if not hasattr(request.user, 'role') or not request.user.role or request.user.role.name != 'admin':
        return JsonResponse(
            {'error': 'Доступ запрещен. Требуются права администратора. Ошибка 403.'},
            status=403
        )
    return None


def check_permission_or_403(request, element_name, permission_type):
    """Проверить право доступа пользователя."""
    auth_error = check_auth(request)
    if auth_error:
        return auth_error

    if not check_permission(request.user, element_name, permission_type):
        return JsonResponse(
            {'error': f'Доступ запрещен. Нет прав на {permission_type} для {element_name}. Ошибка 403.'},
            status=403
        )
    return None

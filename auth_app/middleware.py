"""
Middleware для JWT аутентификации.

Перехватывает каждый запрос, извлекает JWT токен из заголовка Authorization
и устанавливает request.user для дальнейшей обработки.
"""

from django.http import JsonResponse
from .models import User, UserSession


class JWTAuthenticationMiddleware:
    """
    Middleware для аутентификации пользователей через JWT токены.
    Токен передается в заголовке Authorization: Bearer {token}
    """

    # URL-ы, не требующие аутентификации
    EXEMPT_URLS = [
        '/api/auth/register/',
        '/api/auth/login/',
        '/api/',
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # По умолчанию анонимный пользователь
        request.user = None
        request.user_payload = None

        # Проверяем, не является ли URL исключением
        path = request.path
        if any(path.startswith(url) for url in self.EXEMPT_URLS) and path != '/api/auth/me/':
            # Для login и register пропускаем аутентификацию
            if path in ['/api/auth/login/', '/api/auth/register/']:
                response = self.get_response(request)
                return response

        # Извлекаем токен из заголовка Authorization
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')

        if auth_header.startswith('Bearer '):
            token = auth_header[7:]  # Убираем "Bearer "

            # Декодируем токен
            payload = User.decode_token(token)

            if payload is None:
                # Токен невалидный или истекший
                if path not in self.EXEMPT_URLS:
                    return JsonResponse(
                        {'error': 'Токен невалидный или истекший. Пожалуйста, войдите заново.'},
                        status=401
                    )
            else:
                # Проверяем, существует ли пользователь и активен ли он
                try:
                    user = User.objects.get(id=payload['user_id'], is_active=True)
                    request.user = user
                    request.user_payload = payload

                    # Проверяем активность сессии
                    session = UserSession.objects.filter(
                        user=user,
                        token=token,
                        is_active=True
                    ).first()

                    if session and not session.is_expired:
                        request.session_obj = session
                    else:
                        # Сессия истекла или не найдена
                        if path not in self.EXEMPT_URLS:
                            return JsonResponse(
                                {'error': 'Сессия истекла. Пожалуйста, войдите заново.'},
                                status=401
                            )
                except User.DoesNotExist:
                    if path not in self.EXEMPT_URLS:
                        return JsonResponse(
                            {'error': 'Пользователь не найден.'},
                            status=401
                        )

        response = self.get_response(request)
        return response

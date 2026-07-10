"""
Кастомная аутентификация для DRF через JWT токены.
"""

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import User, UserSession


class JWTAuthentication(BaseAuthentication):
    """
    Аутентификация через JWT токен в заголовке Authorization: Bearer {token}
    """

    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')

        if not auth_header.startswith('Bearer '):
            return None

        token = auth_header[7:]

        # Декодируем токен
        payload = User.decode_token(token)
        if payload is None:
            raise AuthenticationFailed('Токен невалидный или истекший.')

        try:
            user = User.objects.get(id=payload['user_id'], is_active=True)
        except User.DoesNotExist:
            raise AuthenticationFailed('Пользователь не найден.')

        # Проверяем сессию
        session = UserSession.objects.filter(
            user=user,
            token=token,
            is_active=True
        ).first()

        if not session or session.is_expired:
            raise AuthenticationFailed('Сессия истекла.')

        # Сохраняем сессию в request для logout
        request.session_obj = session

        return (user, token)

    def authenticate_header(self, request):
        return 'Bearer'

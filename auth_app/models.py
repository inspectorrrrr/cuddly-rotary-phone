"""
Модели для системы аутентификации и авторизации.

Схема БД:
- User: Пользователи системы
- Role: Роли пользователей (admin, manager, user, guest)
- BusinessElement: Бизнес-элементы (ресурсы) к которым применяются права доступа
- AccessRule: Правила доступа ролей к бизнес-элементам
- UserSession: Сессии пользователей для отслеживания активных сессий
"""

import uuid
from datetime import datetime, timedelta
from django.db import models
from django.conf import settings
import bcrypt
import jwt


class Role(models.Model):
    """
    Роли пользователей в системе.
    Предопределенные роли: admin, manager, user, guest
    """
    name = models.CharField(max_length=50, unique=True, verbose_name='Название роли')
    description = models.TextField(blank=True, verbose_name='Описание')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        return self.name


class User(models.Model):
    """
    Пользователь системы.
    Пароль хранится в захешированном виде с использованием bcrypt.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, verbose_name='Email')
    password_hash = models.CharField(max_length=128, verbose_name='Хеш пароля')
    first_name = models.CharField(max_length=100, verbose_name='Имя')
    last_name = models.CharField(max_length=100, blank=True, verbose_name='Фамилия')
    patronymic = models.CharField(max_length=100, blank=True, verbose_name='Отчество')
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, related_name='users', verbose_name='Роль')
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.email})"

    def set_password(self, raw_password):
        """Установить пароль (хеширование с bcrypt)."""
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(raw_password.encode('utf-8'), salt).decode('utf-8')

    def check_password(self, raw_password):
        """Проверить пароль."""
        return bcrypt.checkpw(
            raw_password.encode('utf-8'),
            self.password_hash.encode('utf-8')
        )

    def generate_token(self):
        """Сгенерировать JWT токен для пользователя."""
        payload = {
            'user_id': str(self.id),
            'email': self.email,
            'role': self.role.name if self.role else 'guest',
            'exp': datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS),
            'iat': datetime.utcnow(),
        }
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

    @staticmethod
    def decode_token(token):
        """Декодировать JWT токен."""
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None


class BusinessElement(models.Model):
    """
    Бизнес-элементы (ресурсы) приложения.
    Определяют, к каким объектам применяются правила доступа.
    """
    name = models.CharField(max_length=100, unique=True, verbose_name='Название элемента')
    description = models.TextField(blank=True, verbose_name='Описание')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Бизнес-элемент'
        verbose_name_plural = 'Бизнес-элементы'

    def __str__(self):
        return self.name


class AccessRule(models.Model):
    """
    Правила доступа ролей к бизнес-элементам.
    Определяет, какие действия может выполнять определенная роль
    с определенным типом ресурсов.
    """
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='access_rules', verbose_name='Роль')
    element = models.ForeignKey(BusinessElement, on_delete=models.CASCADE, related_name='access_rules', verbose_name='Бизнес-элемент')

    # Права на чтение
    read_permission = models.BooleanField(default=False, verbose_name='Чтение своих')
    read_all_permission = models.BooleanField(default=False, verbose_name='Чтение всех')

    # Права на создание
    create_permission = models.BooleanField(default=False, verbose_name='Создание')

    # Права на обновление
    update_permission = models.BooleanField(default=False, verbose_name='Обновление своих')
    update_all_permission = models.BooleanField(default=False, verbose_name='Обновление всех')

    # Права на удаление
    delete_permission = models.BooleanField(default=False, verbose_name='Удаление своих')
    delete_all_permission = models.BooleanField(default=False, verbose_name='Удаление всех')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Правило доступа'
        verbose_name_plural = 'Правила доступа'
        unique_together = ('role', 'element')

    def __str__(self):
        return f"{self.role.name} -> {self.element.name}"


class UserSession(models.Model):
    """
    Сессии пользователей для отслеживания активных сессий.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sessions', verbose_name='Пользователь')
    token = models.TextField(verbose_name='JWT токен')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(verbose_name='Время истечения')
    is_active = models.BooleanField(default=True, verbose_name='Активна')

    class Meta:
        verbose_name = 'Сессия пользователя'
        verbose_name_plural = 'Сессии пользователей'

    def __str__(self):
        return f"Сессия {self.user.email} от {self.created_at}"

    @property
    def is_expired(self):
        """Проверить, истекла ли сессия."""
        from django.utils import timezone
        return timezone.now() > self.expires_at

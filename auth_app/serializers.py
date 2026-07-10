"""
Сериализаторы для API аутентификации и авторизации.
"""

from rest_framework import serializers
from .models import User, Role, BusinessElement, AccessRule


class RegisterSerializer(serializers.Serializer):
    """Сериализатор для регистрации пользователя."""
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    password_confirm = serializers.CharField(min_length=8, write_only=True)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    patronymic = serializers.CharField(max_length=100, required=False, allow_blank=True)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует.")
        return value

    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({"password_confirm": "Пароли не совпадают."})
        return data


class LoginSerializer(serializers.Serializer):
    """Сериализатор для входа в систему."""
    email = serializers.EmailField()
    password = serializers.CharField()


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для отображения данных пользователя."""
    role_name = serializers.CharField(source='role.name', read_only=True, default=None)

    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'patronymic',
                  'role', 'role_name', 'is_active', 'created_at', 'updated_at')
        read_only_fields = ('id', 'email', 'is_active', 'created_at', 'updated_at')


class UserUpdateSerializer(serializers.Serializer):
    """Сериализатор для обновления данных пользователя."""
    first_name = serializers.CharField(max_length=100, required=False)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    patronymic = serializers.CharField(max_length=100, required=False, allow_blank=True)


class ChangePasswordSerializer(serializers.Serializer):
    """Сериализатор для смены пароля."""
    old_password = serializers.CharField()
    new_password = serializers.CharField(min_length=8)
    new_password_confirm = serializers.CharField(min_length=8)

    def validate(self, data):
        if data['new_password'] != data['new_password_confirm']:
            raise serializers.ValidationError({"new_password_confirm": "Пароли не совпадают."})
        return data


class RoleSerializer(serializers.ModelSerializer):
    """Сериализатор для ролей."""
    class Meta:
        model = Role
        fields = ('id', 'name', 'description', 'created_at')
        read_only_fields = ('id', 'created_at')


class BusinessElementSerializer(serializers.ModelSerializer):
    """Сериализатор для бизнес-элементов."""
    class Meta:
        model = BusinessElement
        fields = ('id', 'name', 'description', 'created_at')
        read_only_fields = ('id', 'created_at')


class AccessRuleSerializer(serializers.ModelSerializer):
    """Сериализатор для правил доступа."""
    role_name = serializers.CharField(source='role.name', read_only=True)
    element_name = serializers.CharField(source='element.name', read_only=True)

    class Meta:
        model = AccessRule
        fields = ('id', 'role', 'role_name', 'element', 'element_name',
                  'read_permission', 'read_all_permission',
                  'create_permission',
                  'update_permission', 'update_all_permission',
                  'delete_permission', 'delete_all_permission',
                  'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')


class AccessRuleUpdateSerializer(serializers.Serializer):
    """Сериализатор для обновления правил доступа."""
    read_permission = serializers.BooleanField(required=False)
    read_all_permission = serializers.BooleanField(required=False)
    create_permission = serializers.BooleanField(required=False)
    update_permission = serializers.BooleanField(required=False)
    update_all_permission = serializers.BooleanField(required=False)
    delete_permission = serializers.BooleanField(required=False)
    delete_all_permission = serializers.BooleanField(required=False)

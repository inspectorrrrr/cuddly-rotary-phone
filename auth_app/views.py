"""
Представления (views) для API системы аутентификации и авторизации.

Включает:
- Регистрация, вход, выход пользователей
- Управление профилем пользователя
- Управление ролями, бизнес-элементами и правилами доступа (для админа)
- Mock-views для бизнес-объектов (товары, заказы, магазины)
"""

import json
from datetime import timedelta
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import User, Role, BusinessElement, AccessRule, UserSession
from .serializers import (
    RegisterSerializer, LoginSerializer, UserSerializer,
    UserUpdateSerializer, ChangePasswordSerializer,
    RoleSerializer, BusinessElementSerializer,
    AccessRuleSerializer, AccessRuleUpdateSerializer
)
from .permissions import check_auth, check_admin, check_permission, check_permission_or_403


def parse_json_body(request):
    """Парсинг JSON тела запроса."""
    try:
        return json.loads(request.body) if request.body else {}
    except json.JSONDecodeError:
        return {}


def error_response(message, code=400):
    """Создать ответ с ошибкой."""
    return Response({'error': message}, status=code)


# Токен в заголовке для Swagger
AUTH_HEADER = openapi.Parameter(
    'Authorization',
    openapi.IN_HEADER,
    description='JWT токен (Bearer {token})',
    type=openapi.TYPE_STRING,
    required=True,
)


# ==================== Аутентификация ====================

class RegisterView(APIView):
    """
    Регистрация нового пользователя.
    POST /api/auth/register/
    """
    authentication_classes = []
    permission_classes = []

    @swagger_auto_schema(
        request_body=RegisterSerializer,
        responses={
            201: openapi.Response('Пользователь создан', UserSerializer),
            400: 'Ошибка валидации',
        },
        operation_description='Регистрация нового пользователя',
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user = User(
            email=serializer.validated_data['email'],
            first_name=serializer.validated_data['first_name'],
            last_name=serializer.validated_data.get('last_name', ''),
            patronymic=serializer.validated_data.get('patronymic', ''),
        )
        user.set_password(serializer.validated_data['password'])

        default_role, _ = Role.objects.get_or_create(name='user', defaults={'description': 'Обычный пользователь'})
        user.role = default_role
        user.save()

        return Response({
            'message': 'Пользователь успешно зарегистрирован.',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """
    Вход в систему.
    POST /api/auth/login/
    """
    authentication_classes = []
    permission_classes = []

    @swagger_auto_schema(
        request_body=LoginSerializer,
        responses={
            200: openapi.Response('Успешный вход', LoginSerializer),
            401: 'Неверный email или пароль',
            403: 'Аккаунт деактивирован',
        },
        operation_description='Вход в систему по email и паролю',
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(email=serializer.validated_data['email'])
        except User.DoesNotExist:
            return error_response('Неверный email или пароль.', status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return error_response('Аккаунт деактивирован.', status.HTTP_403_FORBIDDEN)

        if not user.check_password(serializer.validated_data['password']):
            return error_response('Неверный email или пароль.', status.HTTP_401_UNAUTHORIZED)

        token = user.generate_token()

        UserSession.objects.create(
            user=user,
            token=token,
            expires_at=timezone.now() + timedelta(hours=24)
        )

        return Response({
            'message': 'Вход выполнен успешно.',
            'token': token,
            'user': UserSerializer(user).data
        })


class LogoutView(APIView):
    """
    Выход из системы.
    POST /api/auth/logout/
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: 'Выход выполнен успешно',
            401: 'Необходима аутентификация',
        },
        operation_description='Выход из системы. Текущая сессия деактивируется.',
    )
    def post(self, request):
        error = check_auth(request)
        if error:
            return error

        if hasattr(request, 'session_obj'):
            request.session_obj.is_active = False
            request.session_obj.save()

        return Response({'message': 'Выход выполнен успешно.'})


class MeView(APIView):
    """
    Получение информации о текущем пользователе.
    GET /api/auth/me/
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: UserSerializer,
            401: 'Необходима аутентификация',
        },
        operation_description='Получить данные текущего авторизованного пользователя',
    )
    def get(self, request):
        error = check_auth(request)
        if error:
            return error

        return Response({'user': UserSerializer(request.user).data})


# ==================== Управление профилем ====================

class ProfileView(APIView):
    """
    Управление профилем пользователя.
    GET /api/auth/profile/ - получить профиль
    PUT /api/auth/profile/ - обновить профиль
    DELETE /api/auth/profile/ - удалить аккаунт (мягкое удаление)
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: UserSerializer,
            401: 'Необходима аутентификация',
        },
        operation_description='Получить профиль текущего пользователя',
    )
    def get(self, request):
        error = check_auth(request)
        if error:
            return error

        return Response({'user': UserSerializer(request.user).data})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=UserUpdateSerializer,
        responses={
            200: openapi.Response('Профиль обновлен', UserSerializer),
            400: 'Ошибка валидации',
            401: 'Необходима аутентификация',
        },
        operation_description='Обновить данные профиля (имя, фамилия, отчество)',
    )
    def put(self, request):
        error = check_auth(request)
        if error:
            return error

        serializer = UserUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        for field, value in serializer.validated_data.items():
            setattr(user, field, value)
        user.save()

        return Response({
            'message': 'Профиль обновлен.',
            'user': UserSerializer(user).data
        })

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: 'Аккаунт удален (деактивирован)',
            401: 'Необходима аутентификация',
        },
        operation_description='Мягкое удаление аккаунта (is_active=False)',
    )
    def delete(self, request):
        error = check_auth(request)
        if error:
            return error

        user = request.user
        user.is_active = False
        user.save()

        UserSession.objects.filter(user=user, is_active=True).update(is_active=False)

        return Response({'message': 'Аккаунт удален (деактивирован).'})


class ChangePasswordView(APIView):
    """
    Смена пароля.
    POST /api/auth/change-password/
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=ChangePasswordSerializer,
        responses={
            200: 'Пароль успешно изменен',
            400: 'Неверный пароль или пароли не совпадают',
            401: 'Необходима аутентификация',
        },
        operation_description='Смена пароля текущего пользователя',
    )
    def post(self, request):
        error = check_auth(request)
        if error:
            return error

        serializer = ChangePasswordSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user

        if not user.check_password(serializer.validated_data['old_password']):
            return error_response('Неверный текущий пароль.', status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data['new_password'])
        user.save()

        return Response({'message': 'Пароль успешно изменен.'})


# ==================== Управление ролями (admin) ====================

class RoleListView(APIView):
    """
    Управление ролями.
    GET /api/roles/ - список ролей
    POST /api/roles/ - создать роль (admin)
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: RoleSerializer(many=True),
            401: 'Необходима аутентификация',
        },
        operation_description='Получить список всех ролей',
    )
    def get(self, request):
        error = check_auth(request)
        if error:
            return error

        roles = Role.objects.all()
        return Response({'roles': RoleSerializer(roles, many=True).data})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=RoleSerializer,
        responses={
            201: openapi.Response('Роль создана', RoleSerializer),
            400: 'Ошибка валидации',
            403: 'Требуются права администратора',
        },
        operation_description='Создать новую роль (только admin)',
    )
    def post(self, request):
        error = check_admin(request)
        if error:
            return error

        serializer = RoleSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        role = Role.objects.create(**serializer.validated_data)
        return Response({
            'message': 'Роль создана.',
            'role': RoleSerializer(role).data
        }, status=status.HTTP_201_CREATED)


class RoleDetailView(APIView):
    """
    Управление конкретной ролью.
    GET /api/roles/{id}/ - получить роль
    PUT /api/roles/{id}/ - обновить роль (admin)
    DELETE /api/roles/{id}/ - удалить роль (admin)
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: RoleSerializer,
            401: 'Необходима аутентификация',
            404: 'Роль не найдена',
        },
        operation_description='Получить роль по ID',
    )
    def get(self, request, role_id):
        error = check_auth(request)
        if error:
            return error

        try:
            role = Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            return error_response('Роль не найдена.', status.HTTP_404_NOT_FOUND)

        return Response({'role': RoleSerializer(role).data})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=RoleSerializer,
        responses={
            200: openapi.Response('Роль обновлена', RoleSerializer),
            400: 'Ошибка валидации',
            403: 'Требуются права администратора',
            404: 'Роль не найдена',
        },
        operation_description='Обновить роль (только admin)',
    )
    def put(self, request, role_id):
        error = check_admin(request)
        if error:
            return error

        try:
            role = Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            return error_response('Роль не найдена.', status.HTTP_404_NOT_FOUND)

        serializer = RoleSerializer(role, data=request.data, partial=True)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        for field, value in serializer.validated_data.items():
            setattr(role, field, value)
        role.save()

        return Response({
            'message': 'Роль обновлена.',
            'role': RoleSerializer(role).data
        })

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: 'Роль удалена',
            403: 'Требуются права администратора',
            404: 'Роль не найдена',
        },
        operation_description='Удалить роль (только admin)',
    )
    def delete(self, request, role_id):
        error = check_admin(request)
        if error:
            return error

        try:
            role = Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            return error_response('Роль не найдена.', status.HTTP_404_NOT_FOUND)

        role.delete()
        return Response({'message': 'Роль удалена.'})


# ==================== Управление пользователями (admin) ====================

class AdminUserListView(APIView):
    """
    Управление пользователями (для админа).
    GET /api/admin/users/ - список пользователей
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: UserSerializer(many=True),
            403: 'Требуются права администратора',
        },
        operation_description='Получить список всех пользователей (только admin)',
    )
    def get(self, request):
        error = check_admin(request)
        if error:
            return error

        users = User.objects.all()
        return Response({'users': UserSerializer(users, many=True).data})


class AdminUserDetailView(APIView):
    """
    Управление конкретным пользователем (для админа).
    PUT /api/admin/users/{id}/ - обновить пользователя
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'role': openapi.Schema(type=openapi.TYPE_INTEGER, description='ID роли'),
                'is_active': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Активен'),
            },
        ),
        responses={
            200: openapi.Response('Пользователь обновлен', UserSerializer),
            403: 'Требуются права администратора',
            404: 'Пользователь не найден',
        },
        operation_description='Обновить пользователя (роль, is_active). Только admin.',
    )
    def put(self, request, user_id):
        error = check_admin(request)
        if error:
            return error

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return error_response('Пользователь не найден.', status.HTTP_404_NOT_FOUND)

        data = request.data

        if 'role' in data:
            try:
                role = Role.objects.get(id=data['role'])
                user.role = role
            except Role.DoesNotExist:
                return error_response('Роль не найдена.', status.HTTP_404_NOT_FOUND)

        if 'is_active' in data:
            user.is_active = data['is_active']

        user.save()

        return Response({
            'message': 'Пользователь обновлен.',
            'user': UserSerializer(user).data
        })


# ==================== Управление бизнес-элементами (admin) ====================

class BusinessElementListView(APIView):
    """
    Управление бизнес-элементами.
    GET /api/elements/ - список элементов
    POST /api/elements/ - создать элемент (admin)
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: BusinessElementSerializer(many=True),
            401: 'Необходима аутентификация',
        },
        operation_description='Получить список всех бизнес-элементов',
    )
    def get(self, request):
        error = check_auth(request)
        if error:
            return error

        elements = BusinessElement.objects.all()
        return Response({'elements': BusinessElementSerializer(elements, many=True).data})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=BusinessElementSerializer,
        responses={
            201: openapi.Response('Элемент создан', BusinessElementSerializer),
            400: 'Ошибка валидации',
            403: 'Требуются права администратора',
        },
        operation_description='Создать новый бизнес-элемент (только admin)',
    )
    def post(self, request):
        error = check_admin(request)
        if error:
            return error

        serializer = BusinessElementSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        element = BusinessElement.objects.create(**serializer.validated_data)
        return Response({
            'message': 'Бизнес-элемент создан.',
            'element': BusinessElementSerializer(element).data
        }, status=status.HTTP_201_CREATED)


# ==================== Управление правилами доступа (admin) ====================

class AccessRuleListView(APIView):
    """
    Управление правилами доступа.
    GET /api/access-rules/ - список правил
    POST /api/access-rules/ - создать правило (admin)
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: AccessRuleSerializer(many=True),
            403: 'Требуются права администратора',
        },
        operation_description='Получить список всех правил доступа (только admin)',
    )
    def get(self, request):
        error = check_admin(request)
        if error:
            return error

        rules = AccessRule.objects.select_related('role', 'element').all()
        return Response({'access_rules': AccessRuleSerializer(rules, many=True).data})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=AccessRuleSerializer,
        responses={
            201: openapi.Response('Правило создано', AccessRuleSerializer),
            400: 'Ошибка валидации или правило уже существует',
            403: 'Требуются права администратора',
        },
        operation_description='Создать новое правило доступа (только admin)',
    )
    def post(self, request):
        error = check_admin(request)
        if error:
            return error

        serializer = AccessRuleSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        role_id = serializer.validated_data['role']
        element_id = serializer.validated_data['element']
        if AccessRule.objects.filter(role_id=role_id, element_id=element_id).exists():
            return error_response('Правило для этой роли и элемента уже существует.', status.HTTP_400_BAD_REQUEST)

        rule = AccessRule.objects.create(**serializer.validated_data)
        return Response({
            'message': 'Правило доступа создано.',
            'access_rule': AccessRuleSerializer(rule).data
        }, status=status.HTTP_201_CREATED)


class AccessRuleDetailView(APIView):
    """
    Управление конкретным правилом доступа.
    GET /api/access-rules/{id}/ - получить правило
    PUT /api/access-rules/{id}/ - обновить правило (admin)
    DELETE /api/access-rules/{id}/ - удалить правило (admin)
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: AccessRuleSerializer,
            403: 'Требуются права администратора',
            404: 'Правило не найдено',
        },
        operation_description='Получить правило доступа по ID (только admin)',
    )
    def get(self, request, rule_id):
        error = check_admin(request)
        if error:
            return error

        try:
            rule = AccessRule.objects.select_related('role', 'element').get(id=rule_id)
        except AccessRule.DoesNotExist:
            return error_response('Правило не найдено.', status.HTTP_404_NOT_FOUND)

        return Response({'access_rule': AccessRuleSerializer(rule).data})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=AccessRuleUpdateSerializer,
        responses={
            200: openapi.Response('Правило обновлено', AccessRuleSerializer),
            400: 'Ошибка валидации',
            403: 'Требуются права администратора',
            404: 'Правило не найдено',
        },
        operation_description='Обновить правило доступа (только admin)',
    )
    def put(self, request, rule_id):
        error = check_admin(request)
        if error:
            return error

        try:
            rule = AccessRule.objects.get(id=rule_id)
        except AccessRule.DoesNotExist:
            return error_response('Правило не найдено.', status.HTTP_404_NOT_FOUND)

        serializer = AccessRuleUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        for field, value in serializer.validated_data.items():
            setattr(rule, field, value)
        rule.save()

        return Response({
            'message': 'Правило доступа обновлено.',
            'access_rule': AccessRuleSerializer(rule).data
        })

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: 'Правило удалено',
            403: 'Требуются права администратора',
            404: 'Правило не найдено',
        },
        operation_description='Удалить правило доступа (только admin)',
    )
    def delete(self, request, rule_id):
        error = check_admin(request)
        if error:
            return error

        try:
            rule = AccessRule.objects.get(id=rule_id)
        except AccessRule.DoesNotExist:
            return error_response('Правило не найдено.', status.HTTP_404_NOT_FOUND)

        rule.delete()
        return Response({'message': 'Правило доступа удалено.'})


# ==================== Mock Views для бизнес-объектов ====================

PRODUCTS = [
    {'id': 1, 'name': 'Ноутбук', 'price': 50000, 'owner_id': None},
    {'id': 2, 'name': 'Смартфон', 'price': 30000, 'owner_id': None},
    {'id': 3, 'name': 'Планшет', 'price': 25000, 'owner_id': None},
]

ORDERS = [
    {'id': 1, 'product_id': 1, 'quantity': 1, 'status': 'completed', 'owner_id': None},
    {'id': 2, 'product_id': 2, 'quantity': 2, 'status': 'pending', 'owner_id': None},
]

SHOPS = [
    {'id': 1, 'name': 'Магазин Электроника', 'address': 'ул. Ленина, 1', 'owner_id': None},
    {'id': 2, 'name': 'Магазин Техника', 'address': 'ул. Пушкина, 10', 'owner_id': None},
]


class ProductListView(APIView):
    """
    Mock-View для товаров.
    GET /api/products/ - список товаров
    POST /api/products/ - создать товар
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: 'Список товаров',
            401: 'Необходима аутентификация',
            403: 'Доступ запрещен',
        },
        operation_description='Получить список товаров',
    )
    def get(self, request):
        error = check_permission_or_403(request, 'products', 'read')
        if error:
            return error

        rule = None
        if request.user.role:
            try:
                element = BusinessElement.objects.get(name='products')
                rule = AccessRule.objects.get(role=request.user.role, element=element)
            except (BusinessElement.DoesNotExist, AccessRule.DoesNotExist):
                pass

        if rule and rule.read_all_permission:
            products = PRODUCTS
        else:
            products = [p for p in PRODUCTS if p['owner_id'] == str(request.user.id)]

        return Response({'products': products})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['name', 'price'],
            properties={
                'name': openapi.Schema(type=openapi.TYPE_STRING, description='Название товара'),
                'price': openapi.Schema(type=openapi.TYPE_INTEGER, description='Цена'),
            },
        ),
        responses={
            201: 'Товар создан',
            401: 'Необходима аутентификация',
            403: 'Доступ запрещен',
        },
        operation_description='Создать новый товар',
    )
    def post(self, request):
        error = check_permission_or_403(request, 'products', 'create')
        if error:
            return error

        data = request.data
        new_product = {
            'id': len(PRODUCTS) + 1,
            'name': data.get('name', 'Без названия'),
            'price': data.get('price', 0),
            'owner_id': str(request.user.id)
        }
        PRODUCTS.append(new_product)

        return Response({
            'message': 'Товар создан.',
            'product': new_product
        }, status=status.HTTP_201_CREATED)


class OrderListView(APIView):
    """
    Mock-View для заказов.
    GET /api/orders/ - список заказов
    POST /api/orders/ - создать заказ
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: 'Список заказов',
            401: 'Необходима аутентификация',
            403: 'Доступ запрещен',
        },
        operation_description='Получить список заказов',
    )
    def get(self, request):
        error = check_permission_or_403(request, 'orders', 'read')
        if error:
            return error

        rule = None
        if request.user.role:
            try:
                element = BusinessElement.objects.get(name='orders')
                rule = AccessRule.objects.get(role=request.user.role, element=element)
            except (BusinessElement.DoesNotExist, AccessRule.DoesNotExist):
                pass

        if rule and rule.read_all_permission:
            orders = ORDERS
        else:
            orders = [o for o in ORDERS if o['owner_id'] == str(request.user.id)]

        return Response({'orders': orders})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['product_id'],
            properties={
                'product_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='ID товара'),
                'quantity': openapi.Schema(type=openapi.TYPE_INTEGER, description='Количество', default=1),
            },
        ),
        responses={
            201: 'Заказ создан',
            401: 'Необходима аутентификация',
            403: 'Доступ запрещен',
        },
        operation_description='Создать новый заказ',
    )
    def post(self, request):
        error = check_permission_or_403(request, 'orders', 'create')
        if error:
            return error

        data = request.data
        new_order = {
            'id': len(ORDERS) + 1,
            'product_id': data.get('product_id'),
            'quantity': data.get('quantity', 1),
            'status': 'pending',
            'owner_id': str(request.user.id)
        }
        ORDERS.append(new_order)

        return Response({
            'message': 'Заказ создан.',
            'order': new_order
        }, status=status.HTTP_201_CREATED)


class ShopListView(APIView):
    """
    Mock-View для магазинов.
    GET /api/shops/ - список магазинов
    POST /api/shops/ - создать магазин
    """

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        responses={
            200: 'Список магазинов',
            401: 'Необходима аутентификация',
            403: 'Доступ запрещен',
        },
        operation_description='Получить список магазинов',
    )
    def get(self, request):
        error = check_permission_or_403(request, 'shops', 'read')
        if error:
            return error

        rule = None
        if request.user.role:
            try:
                element = BusinessElement.objects.get(name='shops')
                rule = AccessRule.objects.get(role=request.user.role, element=element)
            except (BusinessElement.DoesNotExist, AccessRule.DoesNotExist):
                pass

        if rule and rule.read_all_permission:
            shops = SHOPS
        else:
            shops = [s for s in SHOPS if s['owner_id'] == str(request.user.id)]

        return Response({'shops': shops})

    @swagger_auto_schema(
        manual_parameters=[AUTH_HEADER],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['name'],
            properties={
                'name': openapi.Schema(type=openapi.TYPE_STRING, description='Название магазина'),
                'address': openapi.Schema(type=openapi.TYPE_STRING, description='Адрес'),
            },
        ),
        responses={
            201: 'Магазин создан',
            401: 'Необходима аутентификация',
            403: 'Доступ запрещен',
        },
        operation_description='Создать новый магазин',
    )
    def post(self, request):
        error = check_permission_or_403(request, 'shops', 'create')
        if error:
            return error

        data = request.data
        new_shop = {
            'id': len(SHOPS) + 1,
            'name': data.get('name', 'Без названия'),
            'address': data.get('address', ''),
            'owner_id': str(request.user.id)
        }
        SHOPS.append(new_shop)

        return Response({
            'message': 'Магазин создан.',
            'shop': new_shop
        }, status=status.HTTP_201_CREATED)

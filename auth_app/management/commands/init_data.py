"""
Management command для инициализации тестовых данных.

Создает:
- Роли: admin, manager, user, guest
- Бизнес-элементы: users, products, orders, shops, access_rules
- Правила доступа для каждой роли
- Тестовых пользователей
"""

from django.core.management.base import BaseCommand
from auth_app.models import Role, User, BusinessElement, AccessRule


class Command(BaseCommand):
    help = 'Инициализация тестовых данных для системы авторизации'

    def handle(self, *args, **options):
        self.stdout.write('Создание ролей...')

        # Создаем роли
        roles = {}
        role_data = [
            ('admin', 'Администратор - полный доступ ко всем ресурсам'),
            ('manager', 'Менеджер - расширенные права для управления контентом'),
            ('user', 'Пользователь - базовые права для работы с собственными данными'),
            ('guest', 'Гость - минимальные права только на чтение'),
        ]

        for name, description in role_data:
            role, created = Role.objects.get_or_create(name=name, defaults={'description': description})
            roles[name] = role
            status = 'создана' if created else 'уже существует'
            self.stdout.write(f'  Роль "{name}" - {status}')

        self.stdout.write('\nСоздание бизнес-элементов...')

        # Создаем бизнес-элементы
        elements = {}
        element_data = [
            ('users', 'Пользователи системы'),
            ('products', 'Товары'),
            ('orders', 'Заказы'),
            ('shops', 'Магазины'),
            ('access_rules', 'Правила доступа'),
        ]

        for name, description in element_data:
            element, created = BusinessElement.objects.get_or_create(
                name=name, defaults={'description': description}
            )
            elements[name] = element
            status = 'создан' if created else 'уже существует'
            self.stdout.write(f'  Элемент "{name}" - {status}')

        self.stdout.write('\nСоздание правил доступа...')

        # Правила доступа для admin - полный доступ ко всему
        admin_rules = {
            'users': {'read_permission': True, 'read_all_permission': True, 'create_permission': True,
                      'update_permission': True, 'update_all_permission': True,
                      'delete_permission': True, 'delete_all_permission': True},
            'products': {'read_permission': True, 'read_all_permission': True, 'create_permission': True,
                         'update_permission': True, 'update_all_permission': True,
                         'delete_permission': True, 'delete_all_permission': True},
            'orders': {'read_permission': True, 'read_all_permission': True, 'create_permission': True,
                       'update_permission': True, 'update_all_permission': True,
                       'delete_permission': True, 'delete_all_permission': True},
            'shops': {'read_permission': True, 'read_all_permission': True, 'create_permission': True,
                      'update_permission': True, 'update_all_permission': True,
                      'delete_permission': True, 'delete_all_permission': True},
            'access_rules': {'read_permission': True, 'read_all_permission': True, 'create_permission': True,
                             'update_permission': True, 'update_all_permission': True,
                             'delete_permission': True, 'delete_all_permission': True},
        }

        # Правила доступа для manager
        manager_rules = {
            'users': {'read_permission': True, 'read_all_permission': True, 'create_permission': False,
                      'update_permission': True, 'update_all_permission': False,
                      'delete_permission': False, 'delete_all_permission': False},
            'products': {'read_permission': True, 'read_all_permission': True, 'create_permission': True,
                         'update_permission': True, 'update_all_permission': True,
                         'delete_permission': True, 'delete_all_permission': False},
            'orders': {'read_permission': True, 'read_all_permission': True, 'create_permission': True,
                       'update_permission': True, 'update_all_permission': True,
                       'delete_permission': False, 'delete_all_permission': False},
            'shops': {'read_permission': True, 'read_all_permission': True, 'create_permission': True,
                      'update_permission': True, 'update_all_permission': True,
                      'delete_permission': False, 'delete_all_permission': False},
            'access_rules': {'read_permission': True, 'read_all_permission': False, 'create_permission': False,
                             'update_permission': False, 'update_all_permission': False,
                             'delete_permission': False, 'delete_all_permission': False},
        }

        # Правила доступа для user
        user_rules = {
            'users': {'read_permission': True, 'read_all_permission': False, 'create_permission': False,
                      'update_permission': True, 'update_all_permission': False,
                      'delete_permission': True, 'delete_all_permission': False},
            'products': {'read_permission': True, 'read_all_permission': True, 'create_permission': False,
                         'update_permission': False, 'update_all_permission': False,
                         'delete_permission': False, 'delete_all_permission': False},
            'orders': {'read_permission': True, 'read_all_permission': False, 'create_permission': True,
                       'update_permission': True, 'update_all_permission': False,
                       'delete_permission': True, 'delete_all_permission': False},
            'shops': {'read_permission': True, 'read_all_permission': True, 'create_permission': False,
                      'update_permission': False, 'update_all_permission': False,
                      'delete_permission': False, 'delete_all_permission': False},
            'access_rules': {'read_permission': False, 'read_all_permission': False, 'create_permission': False,
                             'update_permission': False, 'update_all_permission': False,
                             'delete_permission': False, 'delete_all_permission': False},
        }

        # Правила доступа для guest
        guest_rules = {
            'users': {'read_permission': False, 'read_all_permission': False, 'create_permission': False,
                      'update_permission': False, 'update_all_permission': False,
                      'delete_permission': False, 'delete_all_permission': False},
            'products': {'read_permission': True, 'read_all_permission': True, 'create_permission': False,
                         'update_permission': False, 'update_all_permission': False,
                         'delete_permission': False, 'delete_all_permission': False},
            'orders': {'read_permission': False, 'read_all_permission': False, 'create_permission': False,
                       'update_permission': False, 'update_all_permission': False,
                       'delete_permission': False, 'delete_all_permission': False},
            'shops': {'read_permission': True, 'read_all_permission': True, 'create_permission': False,
                      'update_permission': False, 'update_all_permission': False,
                      'delete_permission': False, 'delete_all_permission': False},
            'access_rules': {'read_permission': False, 'read_all_permission': False, 'create_permission': False,
                             'update_permission': False, 'update_all_permission': False,
                             'delete_permission': False, 'delete_all_permission': False},
        }

        all_rules = {
            'admin': admin_rules,
            'manager': manager_rules,
            'user': user_rules,
            'guest': guest_rules,
        }

        for role_name, rules in all_rules.items():
            for element_name, permissions in rules.items():
                rule, created = AccessRule.objects.get_or_create(
                    role=roles[role_name],
                    element=elements[element_name],
                    defaults=permissions
                )
                if created:
                    self.stdout.write(f'  Правило: {role_name} -> {element_name} создано')

        self.stdout.write('\nСоздание тестовых пользователей...')

        # Создаем тестовых пользователей
        users_data = [
            {
                'email': 'admin@example.com',
                'password': 'admin123456',
                'first_name': 'Админ',
                'last_name': 'Админов',
                'patronymic': 'Админович',
                'role': 'admin',
            },
            {
                'email': 'manager@example.com',
                'password': 'manager123456',
                'first_name': 'Менеджер',
                'last_name': 'Менеджеров',
                'patronymic': 'Менеджерович',
                'role': 'manager',
            },
            {
                'email': 'user@example.com',
                'password': 'user123456',
                'first_name': 'Пользователь',
                'last_name': 'Пользователев',
                'patronymic': 'Пользователевич',
                'role': 'user',
            },
            {
                'email': 'guest@example.com',
                'password': 'guest123456',
                'first_name': 'Гость',
                'last_name': 'Гостев',
                'patronymic': 'Гостевич',
                'role': 'guest',
            },
        ]

        for user_data in users_data:
            if not User.objects.filter(email=user_data['email']).exists():
                user = User(
                    email=user_data['email'],
                    first_name=user_data['first_name'],
                    last_name=user_data['last_name'],
                    patronymic=user_data['patronymic'],
                    role=roles[user_data['role']],
                )
                user.set_password(user_data['password'])
                user.save()
                self.stdout.write(f'  Пользователь {user_data["email"]} создан (пароль: {user_data["password"]})')
            else:
                self.stdout.write(f'  Пользователь {user_data["email"]} уже существует')

        self.stdout.write(self.style.SUCCESS('\nИнициализация данных завершена!'))
        self.stdout.write('\nТестовые учетные записи:')
        self.stdout.write('  admin@example.com / admin123456 (Администратор)')
        self.stdout.write('  manager@example.com / manager123456 (Менеджер)')
        self.stdout.write('  user@example.com / user123456 (Пользователь)')
        self.stdout.write('  guest@example.com / guest123456 (Гость)')

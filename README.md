# Система аутентификации и авторизации

Backend-приложение с собственной системой аутентификации и авторизации на Django REST Framework.

## Описание системы

### Архитектура

Приложение реализует собственную систему управления доступом (RBAC - Role-Based Access Control) без использования встроенных возможностей Django auth.

### Схема базы данных

```
┌───────────────┐         ┌───────────────────┐
│     Role      │         │       User        │
├───────────────┤         ├───────────────────┤
│ id            │◄────────│ role_id           │
│ name          │         │ id (UUID)         │
│ description   │         │ email             │
│ created_at    │         │ password_hash     │
└───────────────┘         │ first_name        │
       │                  │ last_name         │
       │                  │ patronymic        │
       │                  │ is_active         │
       │                  │ created_at        │
       │                  │ updated_at        │
       │                  └───────────────────┘
       │                         │
       │                         │ 1:N
       │                         ▼
       │                  ┌───────────────────┐
       │                  │    UserSession    │
       │                  ├───────────────────┤
       │                  │ id (UUID)         │
       │                  │ user_id           │
       │                  │ token             │
       │                  │ created_at        │
       │                  │ expires_at        │
       │                  │ is_active         │
       │                  └───────────────────┘
       │
       ▼
┌─────────────────────────┐    ┌───────────────────┐
│       AccessRule        │    │  BusinessElement  │
├─────────────────────────┤    ├───────────────────┤
│ id                      │    │ id                │
│ role_id                 │◄───│ name              │
│ element_id              │───►│ description       │
│ read_permission         │    │ created_at        │
│ read_all_permission     │    └───────────────────┘
│ create_permission       │
│ update_permission       │
│ update_all_permission   │
│ delete_permission       │
│ delete_all_permission   │
│ created_at              │
│ updated_at              │
└─────────────────────────┘
```

### Модели

1. **Role** - Роли пользователей
   - `admin` - Администратор (полный доступ)
   - `manager` - Менеджер (расширенные права)
   - `user` - Пользователь (базовые права)
   - `guest` - Гость (минимальные права)

2. **User** - Пользователи системы
   - UUID идентификатор
   - Email (уникальный)
   - Пароль (хешированный через bcrypt)
   - ФИО
   - Связь с ролью
   - Статус is_active (для мягкого удаления)

3. **BusinessElement** - Бизнес-элементы (ресурсы)
   - `users` - Пользователи системы
   - `products` - Товары
   - `orders` - Заказы
   - `shops` - Магазины
   - `access_rules` - Правила доступа

4. **AccessRule** - Правила доступа
   - Связь роль <-> бизнес-элемент
   - Булевые флаги прав:
     - `read_permission` / `read_all_permission`
     - `create_permission`
     - `update_permission` / `update_all_permission`
     - `delete_permission` / `delete_all_permission`

5. **UserSession** - Сессии пользователей
   - JWT токен
   - Время истечения
   - Статус активности

### Система аутентификации

- **Регистрация**: Создание нового пользователя с хешированием пароля (bcrypt)
- **Login**: Проверка email/пароль, генерация JWT токена, создание сессии
- **Logout**: Деактивация текущей сессии
- **JWT токен**: Содержит user_id, email, role, exp, iat

### Система авторизации

- Проверка прав доступа через middleware и кастомную аутентификацию DRF
- Разделение прав на "свои" и "все" объекты
- HTTP статусы:
  - `401` - Не авторизован (не определен пользователь)
  - `403` - Запрещено (нет прав на ресурс)

## Установка и запуск

### 1. Клонирование репозитория

```bash
git clone https://github.com/inspectorrrrr/cuddly-rotary-phone.git
cd cuddly-rotary-phone
```

### 2. Создание виртуального окружения

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка окружения

Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Отредактируйте `.env` — укажите свои SECRET_KEY, JWT_SECRET и параметры БД.

### 5. Настройка PostgreSQL

```bash
# Создайте базу данных и пользователя
sudo -u postgres psql
CREATE DATABASE auth_db;
CREATE USER auth_user WITH PASSWORD 'auth_password';
GRANT ALL PRIVILEGES ON DATABASE auth_db TO auth_user;
GRANT ALL ON SCHEMA public TO auth_user;
ALTER USER auth_user CREATEDB;
\q
```

### 6. Миграции и инициализация данных

```bash
python manage.py migrate
python manage.py init_data
```

### 7. Запуск сервера

```bash
python manage.py runserver
```

Сервер будет доступен по адресу: `http://127.0.0.1:8000/`

## Документация API

После запуска сервера доступна интерактивная документация:

- **Swagger UI**: <http://127.0.0.1:8000/swagger/>
- **ReDoc**: <http://127.0.0.1:8000/redoc/>

## API Endpoints

### Аутентификация

| Метод | URL | Описание |
|-------|-----|----------|
| POST | `/api/auth/register/` | Регистрация |
| POST | `/api/auth/login/` | Вход |
| POST | `/api/auth/logout/` | Выход |
| GET | `/api/auth/me/` | Текущий пользователь |

### Профиль

| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/api/auth/profile/` | Получить профиль |
| PUT | `/api/auth/profile/` | Обновить профиль |
| DELETE | `/api/auth/profile/` | Удалить аккаунт |
| POST | `/api/auth/change-password/` | Сменить пароль |

### Управление (admin)

| Метод | URL | Описание |
|-------|-----|----------|
| GET/POST | `/api/roles/` | Список/создание ролей |
| GET/PUT/DELETE | `/api/roles/{id}/` | Управление ролью |
| GET | `/api/admin/users/` | Список пользователей |
| PUT | `/api/admin/users/{id}/` | Управление пользователем |
| GET/POST | `/api/elements/` | Список/создание элементов |
| GET/POST | `/api/access-rules/` | Список/создание правил |
| GET/PUT/DELETE | `/api/access-rules/{id}/` | Управление правилом |

### Бизнес-объекты (mock)

| Метод | URL | Описание |
|-------|-----|----------|
| GET/POST | `/api/products/` | Товары |
| GET/POST | `/api/orders/` | Заказы |
| GET/POST | `/api/shops/` | Магазины |

## Тестовые учетные записи

После выполнения `python manage.py init_data` создаются пользователи:

| Email | Пароль | Роль |
|-------|--------|------|
| admin@example.com | admin123456 | Администратор |
| manager@example.com | manager123456 | Менеджер |
| user@example.com | user123456 | Пользователь |
| guest@example.com | guest123456 | Гость |

## Примеры использования

### Регистрация

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "password123",
    "password_confirm": "password123",
    "first_name": "Иван",
    "last_name": "Иванов"
  }'
```

### Вход

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "admin123456"
  }'
```

### Получение списка товаров (с токеном)

```bash
curl -X GET http://127.0.0.1:8000/api/products/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### Создание правила доступа (admin)

```bash
curl -X POST http://127.0.0.1:8000/api/access-rules/ \
  -H "Authorization: Bearer ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "role": 2,
    "element": 2,
    "read_permission": true,
    "read_all_permission": true,
    "create_permission": true
  }'
```

## Структура проекта

```text
├── auth_app/                  # Основное приложение
│   ├── management/            # Management-команды
│   │   └── commands/
│   │       └── init_data.py   # Инициализация тестовых данных
│   ├── migrations/            # Миграции БД
│   ├── authentication.py      # Кастомная JWT-аутентификация DRF
│   ├── middleware.py           # JWT middleware
│   ├── models.py              # Модели: User, Role, AccessRule и др.
│   ├── permissions.py         # Проверка прав доступа
│   ├── serializers.py         # Сериализаторы DRF
│   ├── urls.py                # URL-маршруты API
│   └── views.py               # Представления API
├── auth_project/              # Django проект
│   ├── settings.py            # Настройки
│   ├── urls.py                # Корневые URL (API + Swagger)
│   └── wsgi.py
├── .env.example               # Пример переменных окружения
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Технологии

- Python 3.x
- Django 6.x
- Django REST Framework
- PostgreSQL
- JWT (PyJWT)
- bcrypt
- drf-yasg (Swagger)

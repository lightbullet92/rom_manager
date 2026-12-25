# Архитектура и структура проекта ROM Manager

> Файл генерируется автоматически скриптом `gen_arch.py`.

```text
rom_manager/
├── backend/                                          # Серверная часть приложения (Python + FastAPI)
│   ├── core/                                         # Ядро приложения и общие службы
│   │   ├── __init__.py
│   │   ├── audit.py                                  # Хелпер записи событий аудита из HTTP-запросов
│   │   ├── config.py                                 # Единые пути и загрузка JSON-конфигов
│   │   ├── database.py                               # Реэкспорт функций БД SQLite
│   │   ├── db_audit.py                               # Запись, чтение и очистка журнала аудита
│   │   ├── db_init.py                                # Подключение и создание таблиц SQLite
│   │   ├── db_users.py                               # CRUD-операции для локальных пользователей
│   │   ├── disc_contents.py                          # Чтение дерева файлов и папок с диска (isoinfo)
│   │   ├── drive_manager.py                          # Опрос /dev/sr*, ioctl-проверка носителя и управление лотком
│   │   ├── drives_watcher.py                         # Фоновый мониторинг дисков с рассылкой по WebSocket
│   │   ├── i18n.py                                   # Мультиязычность и рендеринг шаблонов
│   │   ├── license_hwid.py                           # Вычисление аппаратного идентификатора сервера (Hardware ID)
│   │   ├── license_manager.py                        # Фасад статуса лицензии и проверка прав доступа модулей
│   │   ├── license_verify.py                         # Криптографическая проверка подписи Ed25519 и срока действия лицензии
│   │   ├── middleware.py                             # Middleware проверки сессии и защиты маршрутов
│   │   ├── task_locks.py                             # Реестр блокировок устройств и ресурсов (asyncio.Lock)
│   │   ├── task_manager.py                           # Менеджер очереди задач и фасад управления задачами
│   │   ├── task_models.py                            # Модель фоновой задачи (TaskItem)
│   │   ├── task_queue.py                             # Реэкспорт TaskItem и экземпляра task_manager
│   │   ├── task_runner.py                            # Исполнитель жизненного цикла задачи и рассылка прогресса по WS
│   │   └── ws_manager.py                             # Менеджер активных WebSocket-соединений
│   ├── modules/
│   │   ├── admin/                                    # Панель администрирования (/api/admin)
│   │   │   ├── __init__.py
│   │   │   ├── router.py                             # Агрегатор подроутеров админки
│   │   │   ├── router_audit.py                       # Просмотр и очистка журнала аудита
│   │   │   ├── router_branding.py                    # Application title and logo customization API
│   │   │   ├── router_license.py                     # License file (.lic) status, upload, and removal API
│   │   │   ├── router_settings.py                    # Настройки входа, сессий и тест AD/LDAP
│   │   │   ├── router_system.py                      # API мониторинга сервера, сети br0, диагностики и питания
│   │   │   ├── router_update.py                      # API проверки и установки обновлений (Git и .tar.gz)
│   │   │   ├── router_users.py                       # Управление локальными пользователями
│   │   │   ├── schemas.py                            # Pydantic-модели запросов
│   │   │   ├── system_metrics.py                     # Сбор метрик Uptime, CPU Load, RAM и дискового пространства
│   │   │   ├── system_network.py                     # Чтение, валидация и запись конфигурации моста br0
│   │   │   └── system_updater.py                     # Логика обновления из Git-репозитория и пакетов .tar.gz
│   │   ├── auth/                                     # Гибридная аутентификация (/api/auth)
│   │   │   ├── __init__.py
│   │   │   ├── auth_config.py                        # Чтение и сохранение backend/settings/auth.json
│   │   │   ├── auth_ldap.py                          # Проверка пользователей в AD / LDAP и маппинг группы админов
│   │   │   ├── auth_session.py                       # Формирование HTTP-only cookie сессии
│   │   │   ├── auth_tokens.py                        # Хеширование паролей (bcrypt) и подпись сессий
│   │   │   ├── dependencies.py                       # Зависимости FastAPI (проверка сессии и роли admin)
│   │   │   ├── router.py                             # Агрегатор подроутеров авторизации
│   │   │   ├── router_login.py                       # /login и /logout
│   │   │   ├── router_register.py                    # /register (локальная регистрация)
│   │   │   ├── schemas.py                            # Pydantic-модели запросов
│   │   │   └── security.py                           # Реэкспорт функций безопасности
│   │   ├── burner/                                   # Прожиг, чтение, очистка RW, ISO, архивы и хеши (/api/burner)
│   │   │   ├── __init__.py
│   │   │   ├── archive_iso_packer.py                 # Упаковка томов архива в отдельные ISO-образы
│   │   │   ├── archive_runner.py                     # Запуск процессов 7z с отслеживанием прогресса
│   │   │   ├── iso_runner.py                         # Запуск процесса genisoimage с отслеживанием прогресса
│   │   │   ├── merge_validator.py                    # Валидация последовательности и имён томов многотомного архива
│   │   │   ├── router.py                             # Агрегатор подроутеров
│   │   │   ├── router_archive.py                     # /archive, /extract
│   │   │   ├── router_archive_merge.py               # API-эндпоинт объединения томов многотомного архива
│   │   │   ├── router_archive_ops.py                 # API-эндпоинты создания и распаковки архивов
│   │   │   ├── router_checksum.py                    # /checksum (SHA256 / MD5)
│   │   │   ├── router_disc.py                        # /rip, /burn, /erase
│   │   │   ├── router_iso.py                         # Агрегатор подроутеров сборки ISO
│   │   │   ├── router_iso_storage.py                 # Сборка ISO из папки и выделения (/create-iso/folder, /selection)
│   │   │   ├── router_iso_upload.py                  # Сборка ISO из загруженных файлов (/create-iso/upload)
│   │   │   ├── schemas.py                            # Pydantic-модели запросов
│   │   │   ├── utils.py                              # Валидация путей и определение типа носителя
│   │   │   ├── worker_archive.py                     # Воркеры многотомной архивации и распаковки
│   │   │   ├── worker_burn.py                        # Воркер записи дисков (wodim / growisofs)
│   │   │   ├── worker_checksum.py                    # Воркер расчёта и сверки SHA256 / MD5
│   │   │   ├── worker_erase.py                       # Воркер очистки RW (wodim / dvd+rw-format)
│   │   │   ├── worker_iso.py                         # Воркеры сборки ISO из папок и выделенных элементов
│   │   │   ├── worker_merge.py                       # Воркер проверки и склейки многотомных архивов (.001, .002...)
│   │   │   └── worker_rip.py                         # Воркер снятия образов (ddrescue / dd)
│   │   ├── drives/                                   # API приводов (/api/drives, /contents, /eject, /load)
│   │   │   ├── __init__.py
│   │   │   └── router.py
│   │   ├── files/                                    # API библиотеки образов (/api/files)
│   │   │   ├── __init__.py
│   │   │   └── router.py
│   │   ├── pages/                                    # HTML-страницы и локализованный рендер Markdown
│   │   │   └── router.py
│   │   ├── storage/                                  # Проводник и сетевые шары (/api/storage)
│   │   │   ├── __init__.py
│   │   │   ├── mount_manager.py                      # Фасад управления сетевыми подключениями
│   │   │   ├── mount_ops.py                          # Операции монтирования, отключения и автозапуска шар
│   │   │   ├── mount_os.py                           # Системные вызовы mount (SMB/NFS) и umount
│   │   │   ├── mount_queries.py                      # Опрос статуса и формирование списка шар пользователя
│   │   │   ├── mount_store.py                        # Хранение mounts.json и mounted_shares.json
│   │   │   ├── router.py                             # Главный роутер /api/storage
│   │   │   ├── router_browse.py                      # Агрегатор подроутеров просмотра и передачи файлов
│   │   │   ├── router_dir_ops.py                     # Создание папок (/mkdir) и переименование (/rename)
│   │   │   ├── router_files.py                       # Главный роутер файловых операций
│   │   │   ├── router_item_ops.py                    # Удаление (/item) и копирование ISO в библиотеку (/copy-to-files)
│   │   │   ├── router_list.py                        # Просмотр содержимого директорий (/browse)
│   │   │   ├── router_manage.py                      # Агрегатор подроутеров управления структурой
│   │   │   ├── router_mounts.py                      # /mounts* (подключение/отключение шар)
│   │   │   ├── router_transfer.py                    # Скачивание (/download) и загрузка (/upload) файлов
│   │   │   ├── schemas.py                            # Pydantic-модели запросов
│   │   │   └── storage_utils.py                      # Валидация прав и путей внутри data/files/ и data/mounts/
│   │   ├── system/
│   │   ├── tasks/                                    # API очереди задач (/api/tasks)
│   │   │   ├── __init__.py
│   │   │   └── router.py
│   │   ├── ws/                                       # WebSocket-маршрут (/ws/events)
│   │   │   └── router.py
│   │   └── __init__.py
│   ├── settings/                                     # Рабочие конфигурации (генерируются через init.py)
│   │   ├── db/
│   │   │   └── database.json
│   │   ├── nginx/
│   │   │   └── rom_man.conf
│   │   ├── proxy/
│   │   │   └── proxy.json
│   │   ├── systemd/
│   │   │   └── rom_man.service
│   │   ├── auth.json
│   │   ├── mounts.json
│   │   └── settings.json
│   ├── templates/                                    # Шаблоны конфигураций для init.py
│   │   ├── auth/
│   │   │   └── auth.template.json
│   │   ├── db/
│   │   │   └── database.template.json
│   │   ├── nginx/
│   │   │   ├── rom_man.conf.tpl
│   │   │   └── rom_man.template.conf
│   │   └── systemd/
│   │       ├── rom_man.service.tpl
│   │       └── rom_man.template.service
│   ├── main.py                                       # Точка входа FastAPI и сборка приложения
│   └── requirements.txt                              # Зависимости Python
├── checks/                                           # Модули проверки здоровья системы (для healthcheck.py)
│   ├── check_assets.py                               # Проверка шаблонов, скриптов, стилей и логотипа фронтенда
│   ├── check_docs.py                                 # Проверка документации Markdown и JSON-словарей архитектуры
│   ├── check_env.py                                  # Проверка библиотек Python, FastAPI и консольных утилит
│   ├── check_runtime.py                              # Проверка JSON-конфигов, SQLite, приводов, шар и HTTP
│   ├── check_system.py                               # Проверка прав пользователя rom_man, групп и системных директорий
│   └── reporter.py                                   # Счётчики ошибок/предупреждений и вывод логов
├── data/                                             # Рабочие данные, БД, образы и точки монтирования
│   ├── content/                                      # Локализованные Markdown-блоки для HTML-страниц (pages/{ru,en}/*.md)
│   ├── db/                                           # База данных SQLite (rom_manager.db)
│   ├── files/                                        # Персональные хранилища ISO-образов пользователей
│   ├── img/                                          # Логотип Logo.png (используется для шапки и favicon)
│   ├── mounts/                                       # Персональные точки монтирования сетевых папок (SMB/NFS)
│   ├── tmp_iso_build/                                # Временная директория для сборки ISO и томов
│   └── mounted_shares.json                           # Актуальное состояние примонтированных шар
├── frontend/                                         # Клиентская часть (HTML-шаблоны, CSS, JS, локализации)
│   ├── locales/                                      # Модульные переводы интерфейса (ru/, en/)
│   │   ├── en/
│   │   │   ├── auth.json
│   │   │   ├── common.json
│   │   │   ├── drives.json
│   │   │   ├── images.json
│   │   │   ├── settings.json
│   │   │   ├── storage.json
│   │   │   ├── tasks.json
│   │   │   └── zz_uploads.json
│   │   └── ru/
│   │       ├── auth.json
│   │       ├── common.json
│   │       ├── drives.json
│   │       ├── images.json
│   │       ├── settings.json
│   │       ├── storage.json
│   │       ├── tasks.json
│   │       └── zz_uploads.json
│   ├── pages/                                        # HTML-шаблоны Jinja2
│   │   ├── bundled/                                  # Основные HTML-страницы (index, images, storage, tasks, settings, system, login)
│   │   │   ├── images.html
│   │   │   ├── index.html
│   │   │   ├── login.html
│   │   │   ├── settings.html
│   │   │   ├── storage.html
│   │   │   ├── system.html
│   │   │   └── tasks.html
│   │   ├── parts/                                    # Переиспользуемые компоненты и модальные окна
│   │   │   ├── footer.html
│   │   │   ├── header.html
│   │   │   ├── modal_archive.html                    # Модальное окно архивации и разбиения на тома
│   │   │   ├── modal_burn.html                       # Модальное окно записи ISO на привод
│   │   │   ├── modal_delete_confirm.html             # Модальное окно подтверждения удаления
│   │   │   ├── modal_disc_contents.html              # Модальное окно просмотра содержимого диска
│   │   │   ├── modal_erase.html                      # Модальное окно очистки перезаписываемых дисков
│   │   │   ├── modal_mount.html                      # Модальное окно подключения сетевой шары
│   │   │   ├── modal_storage_burn.html               # Модальное окно прожига ISO из проводника
│   │   │   ├── nav.html
│   │   │   ├── page_markdown.html                    # Блок автоподгрузки локализованного Markdown-описания страницы
│   │   │   └── settings_system.html                  # Блок мониторинга сервера, сети br0, диагностики и питания
│   │   └── templates/                                # Базовый макет base.html
│   │       └── base.html
│   ├── scripts/                                      # Общие скрипты и модульные подпапки страниц
│   │   ├── dist/                                     # Автогенерируемые JS-бандлы страниц (build_assets.py)
│   │   ├── drives/                                   # Модули страницы управления приводами
│   │   │   ├── drives.js
│   │   │   ├── drives_actions.js
│   │   │   ├── drives_burn_modal.js                  # Модальное окно записи ISO на привод
│   │   │   ├── drives_contents_modal.js              # Модальное окно просмотра дерева файлов на диске
│   │   │   └── drives_erase_modal.js                 # Модальное окно очистки перезаписываемых дисков
│   │   ├── images/                                   # Модули страницы библиотеки образов
│   │   │   ├── images_build.js
│   │   │   ├── images_delete.js                      # Подтверждение и удаление ISO-образов
│   │   │   ├── images_list.js                        # Загрузка и рендер таблицы доступных образов
│   │   │   └── images_upload.js                      # Загрузка готовых ISO и сборка образов из файлов
│   │   ├── login/                                    # Модули страницы входа и регистрации
│   │   │   └── login.js                              # Переключение вкладок и отправка форм входа/регистрации
│   │   ├── settings/                                 # Модули панели администрирования
│   │   │   ├── settings.js                           # Точка входа и инициализация страницы настроек
│   │   │   ├── settings_audit.js                     # Загрузка и очистка журнала аудита
│   │   │   ├── settings_auth.js                      # Управление настройками входа и проверка AD/LDAP
│   │   │   ├── settings_system.js                    # Мониторинг ресурсов, настройка br0 и управление питанием
│   │   │   └── settings_users.js                     # CRUD-управление локальными пользователями
│   │   ├── storage/                                  # Модули сетевого проводника и шар
│   │   │   ├── storage.js
│   │   │   ├── storage_archive.js                    # Логика модального окна архивации и распаковки
│   │   │   ├── storage_browser.js                    # Навигация по директориям и состояние проводника
│   │   │   ├── storage_burn.js                       # Логика прожига ISO из проводника
│   │   │   ├── storage_delete.js                     # Подтверждение и удаление файлов/папок
│   │   │   ├── storage_fs_actions.js                 # Создание папок и переименование объектов
│   │   │   ├── storage_iso_actions.js                # Упаковка в ISO, копирование в образы и расчёт хешей
│   │   │   ├── storage_mount_actions.js              # Подключение, отключение и удаление существующих шар
│   │   │   ├── storage_mount_modal.js                # Модальное окно и форма подключения новой сетевой шары
│   │   │   ├── storage_mounts.js                     # Загрузка и рендер карточек сетевых шар
│   │   │   ├── storage_selection.js                  # Массовое выделение элементов и сборка единого ISO
│   │   │   ├── storage_selection_merge.js            # Проверка томов архива и отправка задачи склейки из проводника
│   │   │   ├── storage_table.js                      # Рендер таблицы файлов и кнопок действий проводника
│   │   │   └── storage_upload.js                     # Прямая и Drag & Drop загрузка файлов
│   │   ├── system/                                   # Модули страницы лицензирования, обновлений и брендинга
│   │   │   ├── system.js                             # Точка входа и инициализация страницы системы и лицензии
│   │   │   ├── system_branding.js                    # Управление названием приложения и загрузкой логотипа
│   │   │   ├── system_license.js                     # Отображение Hardware ID, активация и удаление лицензии (.lic)
│   │   │   └── system_update.js                      # Логика проверки и установки обновлений (Git и .tar.gz)
│   │   ├── tasks/                                    # Модули очереди фоновых задач
│   │   │   ├── tasks.js
│   │   │   ├── tasks_actions.js
│   │   │   └── tasks_ws.js
│   │   ├── utils.js
│   │   └── ws_client.js
│   └── styles/                                       # Общие стили темы и модульные подпапки страниц
│       ├── dist/                                     # Автогенерируемые CSS-бандлы страниц (build_assets.py)
│       ├── drives/                                   # Стили карточек оптических приводов
│       │   └── drives.css
│       ├── images/                                   # Модули стилей страницы образов
│       │   ├── images_forms.css                      # Стили карточек и форм загрузки/сборки ISO
│       │   └── images_table.css                      # Стили таблицы доступных ISO-образов
│       ├── login/                                    # Стили страницы входа и регистрации
│       │   └── login.css                             # Оформление карточки и форм авторизации
│       ├── markdown/                                 # Модули стилей документации
│       │   ├── markdown_body.css                     # Типографика и оформление элементов Markdown
│       │   └── markdown_card.css                     # Стили сворачиваемых карточек документации
│       ├── modals/                                   # Модули стилей модальных окон
│       │   ├── modals_base.css                       # Базовый каркас, размеры и формы модальных окон
│       │   ├── modals_contents.css                   # Стили окна просмотра содержимого диска
│       │   └── modals_delete.css                     # Стили окна подтверждения удаления
│       ├── settings/                                 # Модули стилей настроек
│       │   ├── settings_audit.css                    # Стили таблицы журнала аудита
│       │   ├── settings_auth.css                     # Стили настроек сессий и Active Directory
│       │   ├── settings_base.css                     # Общая сетка, формы и таблицы панели настроек
│       │   ├── settings_system.css                   # Стили панели системного мониторинга и сетевого моста br0
│       │   └── settings_users.css                    # Стили таблицы локальных пользователей
│       ├── storage/                                  # Модули стилей хранилища
│       │   ├── storage_browser.css                   # Стили таблицы проводника и кнопок действий
│       │   ├── storage_mounts.css                    # Стили карточек сетевых шар
│       │   └── storage_upload.css                    # Стили зоны Drag & Drop и прогресс-бара загрузки
│       ├── system/                                   # Стили страницы лицензирования, обновлений и брендинга
│       │   └── system.css                            # Оформление карточек лицензии, обновлений и брендинга
│       ├── tasks/                                    # Стили очереди фоновых задач
│       │   └── tasks.css
│       ├── base.css                                  # Базовые переменные темы и макет страницы
│       ├── components.css
│       ├── footer.css
│       ├── header.css
│       ├── nav.css
│       └── theme.css                                 # Цветовые переменные светлой и тёмной тем интерфейса
├── installer/                                        # Модули инициализации, генерации конфигов и документации
│   ├── arch_dicts/                                   # Модульные JSON-словари описаний по языкам (ru/, en/)
│   │   ├── en/
│   │   │   ├── backend.json
│   │   │   ├── frontend.json
│   │   │   ├── root.json
│   │   │   └── tools.json
│   │   └── ru/
│   │       ├── backend.json
│   │       ├── frontend.json
│   │       ├── root.json
│   │       └── tools.json
│   ├── arch_descriptions.py                          # Загрузчик и объединитель словарей описаний для gen_arch.py
│   ├── config_setup.py                               # Создание/чтение settings.json, auth.json, proxy.json, database.json
│   └── template_render.py                            # Подстановка переменных в шаблоны Nginx и systemd
├── licensing/                                        # Генератор ключей Ed25519, выпуск лицензий и сборка дистрибутива
│   ├── export_appliance.sh                           # Скрипт сборки чистого клиентского или открытого (--open) дистрибутива
│   ├── generate_keys.py                              # Генератор пары ключей Ed25519 (private_key.pem и public_key.pem)
│   ├── issue_license.py                              # CLI-утилита выпуска подписанных файлов лицензий (.lic)
│   └── public_key.pem                                # Публичный ключ проверки подписи лицензий
├── .gitignore                                        # Исключения для Git
├── ARCHITECTURE.en.md                                # Архитектура и дерево файлов проекта (EN)
├── ARCHITECTURE.md                                   # Архитектура и дерево файлов проекта (RU)
├── build_assets.py                                   # Скрипт автосборки JS и CSS бандлов фронтенда
├── fix_perms.sh                                      # Скрипт сборки фронтенда, обновления архитектуры и прав
├── gen_arch.py                                       # Скрипт автогенерации ARCHITECTURE.md и ARCHITECTURE.en.md
├── healthcheck.py                                    # Точка входа диагностики здоровья проекта
├── init.py                                           # Точка входа инициализации и генерации конфигов
├── INSTRUCTIONS.en.md                                # Руководство пользователя (EN)
├── INSTRUCTIONS.md                                   # Руководство пользователя (RU)
├── LICENSE                                           # Лицензия на программное обеспечение (MIT License)
├── README.en.md                                      # Инструкция по развёртыванию и обслуживанию (EN)
├── README.md                                         # Инструкция по развёртыванию и обслуживанию (RU)
├── smoke_test.py                                     # Скрипт быстрого функционального тестирования API и воркеров
└── VERSION                                           # Текущая версия программного обеспечения
```

# ROM Manager

**ROM Manager** — корпоративный веб-сервер и программно-аппаратный комплекс для централизованного управления оптическими приводами (`CD` / `DVD` / `Blu-ray`), библиотекой ISO-образов и сетевыми хранилищами (`SMB/CIFS`, `NFS`) на базе Linux.

## Основные возможности

* **Управление оптическими приводами:** мониторинг подключённых приводов (`/dev/sr*`) в реальном времени через WebSocket, управление лотком (`eject` / `load`), просмотр дерева файлов на диске без монтирования (`isoinfo`).
* **Чтение, запись и очистка дисков:**
    * Снятие ISO-образов с дисков (`ddrescue` с восстановлением сбойных секторов и резервным `dd`).
    * Запись ISO-образов на однократные и перезаписываемые носители (`wodim` для CD, `growisofs` для DVD и BD).
    * Быстрая и полная очистка перезаписываемых дисков (`CD-RW`, `DVD-RW`, `DVD+RW`, `BD-RE`).
* **Работа с ISO и архивами:**
    * Загрузка готовых образов и сборка новых ISO с поддержкой длинных русских имён и глубокой вложенности каталогов (`genisoimage` с флагами `-iso-level 3 -joliet-long -D -allow-limited-size`).
    * Многотомная архивация (`7z`, `zip`) с возможностью автоматической упаковки каждого тома в отдельный ISO-образ под размер носителя.
    * Расчёт и сверка контрольных сумм `SHA256` и `MD5` для файлов и записанных дисков.
* **Сетевой проводник и многопользовательская изоляция:**
    * Подключение и автомонтирование сетевых шар `SMB/CIFS` и `NFS`.
    * Персональное изолированное пространство для каждого пользователя (`data/files/<user>/` и `data/mounts/<user>/`).
* **Гибридная авторизация, лицензирование и администрирование:**
    * Локальная база пользователей (`SQLite` + `bcrypt`) и интеграция с корпоративным каталогом **Active Directory / LDAP** с маппингом группы администраторов.
    * Журнал аудита действий пользователей, переключатель светлой и тёмной тем интерфейса, поддержка мультиязычности (`RU` / `EN`) и локальных Markdown-блоков для страниц (`data/content/pages/`).
    * Панель системного мониторинга (`Uptime`, `CPU`, `RAM`, `Disk`), настройка сетевого моста `br0` (`DHCP` / `Static IP`), выгрузка диагностического архива `.zip` и управление питанием сервера.
    * Модульное криптографическое лицензирование (`Ed25519` + привязка к `Hardware ID`), онлайн-обновление из Git-репозитория, офлайн-обновление через `.tar.gz` релизы и настройка брендинга (логотип и название организации).

## Системные зависимости и сеть (Debian / Ubuntu)

```bash
apt update
apt install -y python3 python3-venv nginx cifs-utils nfs-common bridge-utils \
  wodim growisofs dvd+rw-tools genisoimage gddrescue p7zip-full eject
```

Для безопасного управления сетевым интерфейсом из веб-панели рекомендуется выделить сетевой мост `br0` в отдельный файл `/etc/network/interfaces.d/br0` (при включённом `source /etc/network/interfaces.d/*` в `/etc/network/interfaces`):

```text
auto br0
iface br0 inet dhcp
    bridge_ports enp3s0
    bridge_stp off
    bridge_fd 0
    bridge_maxwait 0
```

## Установка и первичная настройка

1. Создайте системного пользователя и выдайте доступ к приводам:

```bash
useradd -r -m -d /var/lib/rom_man -s /usr/sbin/nologin rom_man
usermod -aG cdrom rom_man
```

2. Создайте виртуальное окружение Python и установите зависимости:

```bash
cd /ftpsd/PYTHON/rom_manager
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
```

3. Запустите интерактивный мастер инициализации (создаст конфигурации, сервис `systemd` и конфиг `Nginx`):

```bash
.venv/bin/python init.py
```

4. Настройте права `sudoers` для монтирования шар, настройки сети `br0`, чтения логов и управления питанием:

```bash
cat << 'EOF' > /etc/sudoers.d/rom_manager
rom_man ALL=(ALL) NOPASSWD: /usr/bin/mount, /usr/bin/umount, /bin/mount, /bin/umount, /usr/bin/systemctl restart rom_man.service, /usr/bin/systemctl reboot, /usr/bin/systemctl poweroff, /usr/bin/journalctl, /usr/sbin/ifdown, /usr/sbin/ifup, /sbin/ifdown, /sbin/ifup, /usr/bin/tee /etc/network/interfaces.d/br0, /usr/bin/cp /etc/network/interfaces.d/br0 /etc/network/interfaces.d/br0.bak
EOF
chmod 0440 /etc/sudoers.d/rom_manager
```

5. Соберите бандлы фронтенда, обновите права и запустите службу:

```bash
./fix_perms.sh -r
```

## Обслуживание, тестирование и сборка дистрибутива

* **Сборка фронтенда, пересборка `ARCHITECTURE.md` и обновление прав:**

```bash
./fix_perms.sh      # без перезапуска службы
./fix_perms.sh -r   # с перезапуском rom_man.service
```

* **Диагностика здоровья системы (зависимости, права, утилиты, БД, HTTP):**

```bash
.venv/bin/python healthcheck.py
```

* **Сквозной функциональный тест API и фоновых воркеров:**

```bash
.venv/bin/python smoke_test.py
```
* **Выпуск лицензий и сборка клиентских пакетов (`licensing/`):**
```bash
.venv/bin/python licensing/generate_keys.py           # генерация ключей Ed25519 (один раз)
.venv/bin/python licensing/issue_license.py --help    # выпуск именной лицензии (.lic)
./licensing/export_appliance.sh                       # сборка клиентского пакета без приватных ключей
./licensing/export_appliance.sh --open                # сборка открытого пакета без ограничений модулей
```

Подробное дерево файлов и модулей проекта описано в файле [ARCHITECTURE.md](ARCHITECTURE.md).

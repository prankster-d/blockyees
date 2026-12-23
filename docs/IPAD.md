# Blockyees на физическом iPad

Цель — частная установка для проверки на зарегистрированном iPad с iPadOS 17 или новее. Публикация в магазине и загрузка в App Store Connect не нужны.

## Что можно сделать из Windows

1. На iPad открыть «Настройки → Основные → Об этом устройстве». Проверить название модели и версию iPadOS. Если версия ниже 17, текущая сборка несовместима. Возможность обновления проверить отдельно.
2. В [Actions → iPad device SDK](https://github.com/prankster-d/blockyees/actions/workflows/ipad-device.yml) выбрать **Run workflow → main** или открыть запуск по нужному коммиту. На macOS проверяются Release, SDK iphoneos, архитектура arm64, семейство iPad и декларации iCloud. Подпись отключена. Результат — сводка и журнал, IPA нет.
3. Проверить [тесты симулятора](https://github.com/prankster-d/blockyees/actions/workflows/ios.yml) на том же SHA. Даже если в артефактах есть Debug-iphonesimulator/Blockyees.app, установить его на iPad нельзя.
4. Для установки получить приватно подписанный IPA по шагам ниже. Подключение в Проводнике позволяет увидеть устройство, но не подтверждает сопряжение для установки приложений. Копирование в DCIM не устанавливает IPA.

## До сборки на Mac

Нужны доверенный Mac (можно удалённый), Xcode с поддержкой целевой версии iPadOS, XcodeGen, Python 3 и команда Apple Developer Program с правами на приложение и устройства. Бесплатная Personal Team не обеспечивает этот маршрут с iCloud Documents и Ad Hoc. Если доступа нет, можно выполнять проверки Actions. Поддержка iCloud остаётся включённой.

- Зарегистрировать UDID конкретного iPad в [Devices](https://developer.apple.com/account/resources/devices/list). Получить его локально через Finder на Mac или через Windows по инструкции ниже. Серийный номер и идентификатор Windows не подходят. Не помещать UDID в Git, чат, журнал Actions или параметры workflow.
- В [Identifiers](https://developer.apple.com/account/resources/identifiers/list) проверить, что команда владеет явным App ID для `app.blockyees.notebooks`. Для него включить iCloud Documents и связать контейнер `iCloud.app.blockyees.notebooks`. Наличие строк в проекте не подтверждает регистрацию у Apple.
- Если идентификаторы заняты, до первой установки согласовать свои. В `project.yml` сверить PRODUCT_BUNDLE_IDENTIFIER, оба списка контейнеров в entitlements и ключ NSUbiquitousContainers в Info.plist. Оставить CloudDocuments. Тип файла `app.blockyees.notebook` — отдельный идентификатор. Приложение открывает первый ubiquity-контейнер. Смена Bundle ID создаёт другое приложение, смена контейнера меняет доступные записи.
- На Mac должны быть доступны действующие средства подписи команды. Для обычной автоматической архивации Xcode может потребоваться Apple Development и соответствующий профиль. Для экспорта Release Testing нужны Apple Distribution с закрытым ключом в связке ключей и профиль Ad Hoc этой команды с правильным App ID, сертификатом, возможностями iCloud и UDID. После изменения возможностей или списка устройств обновить профиль и заново экспортировать IPA. Использовать только уже разрешённые средства подписи. Если Xcode предлагает создать недостающие ключи или изменить доступ, остановиться и согласовать это отдельно.

## Подписанная сборка на доверенном Mac

В чистой копии проверенного коммита выполнить из корня проекта

```sh
git status --short
git rev-parse HEAD
xcodebuild -version
xcodegen generate
open Blockyees.xcodeproj
```

1. В target **Blockyees → Signing & Capabilities** выбрать свою Team для Release. В проекте DEVELOPMENT_TEAM намеренно пуст. Выбрать согласованный режим управления подписью, сверить Bundle Identifier, iCloud Documents и контейнер. Повторная генерация проекта сбросит локальные изменения Xcode.
2. Выбрать схему **Blockyees**, назначение **Any iOS Device (arm64)** и **Product → Archive** с конфигурацией Release. Не передавать CODE_SIGNING_ALLOWED=NO. Ошибки подписи устранить до экспорта.
3. В Organizer открыть архив → **Distribute App → Release Testing** (в прежних версиях Ad Hoc) → проверить команду, профиль и устройства → **Export** в приватную папку вне Git. Не выбирать App Store Connect. Сохранить SHA исходников, версию и номер сборки рядом с файлом.
4. Проверить свой экспорт на Mac. При изменении идентификаторов добавить к первой команде `--bundle` и `--container` с фактическими значениями. Ввести UDID только локально в терминале.

```sh
python3 scripts/check_ipad.py --ipa /private/path/Blockyees.ipa
shasum -a 256 /private/path/Blockyees.ipa
```

Скрипт проверяет подпись через codesign, платформу, Bundle ID, подписанные entitlements iCloud, соответствие команды и App ID профилю, срок профиля, отсутствие отладочного доступа и наличие iPad. Это предварительная проверка. Решение о допустимости профиля, сертификата и прав принимает устройство. Проверить выведенную минимальную версию ОС.

Репозиторий публичный. Профиль внутри IPA содержит идентификаторы устройств. Не загружать IPA, архив, профиль, ключи или логи подписи в Releases, артефакты Actions или Git. Передать только IPA по закрытому каналу на Windows, сверить SHA-256 с Mac. Размещённый GitHub runner не видит USB этого ПК. Подписанный экспорт на нём потребовал бы отдельной настройки доступа к подписи и приватной доставки. Этот workflow их не использует. Не подключать Mac с ключами как общий runner публичного проекта.

## Установка по USB из Windows

Это сторонний маршрут через [pymobiledevice3](https://github.com/doronz88/pymobiledevice3/blob/master/docs/installation.md). Совместимость конкретной версии утилиты и iPadOS проверить на устройстве. Сначала обеспечить работу Apple Mobile Device Service и драйвера по инструкции проекта для Windows. При отсутствии службы проверить установку поддерживаемого пакета Apple для Windows. Не устанавливать второй конфликтующий комплект драйверов.

Подключить по USB только целевой iPad, разблокировать, подтвердить «Доверять» на своём компьютере. В PowerShell при наличии Python и после согласования установки сторонней утилиты выполнить

```powershell
Get-Service -DisplayName 'Apple Mobile Device Service'
python -m venv "$env:LOCALAPPDATA\BlockyeesTools"
$python = "$env:LOCALAPPDATA\BlockyeesTools\Scripts\python.exe"
& $python -m pip install pymobiledevice3
& $python -m pymobiledevice3 apps install --help
& $python -m pymobiledevice3 lockdown info | ConvertFrom-Json | Select-Object ProductType, ProductVersion, UniqueDeviceID
```

Последняя команда выводит UDID только для локальной регистрации. Не пересылать вывод. При ошибке сопряжения или нескольких устройствах остановиться и проверить подключение. После экспорта сохранить IPA в закрытой локальной папке. Следующие команды выполнять по очереди, установку запускать только после совпадения хеша.

```powershell
$ipa = Read-Host 'Полный путь к подписанному Blockyees.ipa без кавычек'
Get-FileHash -LiteralPath $ipa -Algorithm SHA256
& $python -m pymobiledevice3 apps install $ipa
```

При отказе проверить регистрацию UDID, срок профиля, права iCloud и доверие компьютеру. Не переподписывать сторонними сервисами. Если система требует Developer Mode, см. [инструкцию Apple](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device). Пункт может появиться только после начала сопряжения с Xcode. Запасной официальный путь — подключить iPad к Mac и установить экспорт через Apple Configurator или инструменты Xcode.

## Приёмка

Открыть Blockyees, создать блокнот, нарисовать штрих, добавить слой, закрыть и повторно запустить приложение. Проверить рисунок и возможность его править. Перед заменой существующей установки экспортировать важные блокноты, не удалять приложение для устранения ошибки подписи. Для проверки iCloud включить iCloud Drive и синхронизацию в приложении, проверить двусторонний обмен и конфликт на двух устройствах с одной учётной записью на тестовом блокноте.

Источники — [экспорт Xcode](https://developer.apple.com/documentation/xcode/distributing-apps-to-your-development-devices), [профиль Ad Hoc](https://developer.apple.com/help/account/provisioning-profiles/create-an-ad-hoc-provisioning-profile), [доступные возможности Apple](https://developer.apple.com/help/account/reference/supported-capabilities-ios/), [команда установки IPA](https://github.com/doronz88/pymobiledevice3/blob/master/pymobiledevice3/cli/apps.py).

# Скіл THub для агентів

Українська · [English](README.en.md)

Скіл навчає Claude (та інших агентів для роботи з кодом) працювати з GraphQL API **THub** (Trends Hunters Hub). Він охоплює токени, отримання схеми, прийом на комісію та посилання на підписання, товари, контрагентів, продажі, виплати, касу і звіти.

```
.claude-plugin/marketplace.json          маркетплейс "thub-agent-skill"
plugins/thub-api/
  .claude-plugin/plugin.json             плагін "thub-api"
  skills/thub-graphql/
    SKILL.md                             з цього файлу агент починає
    references/*.md                      подробиці за розділами (агент читає за потреби)
    scripts/thub_gql.py                  клієнт без залежностей: запит, схема, завантаження файлу
    examples/*.graphql                   готові запити
```

Сам скіл написаний англійською: так його однаково добре читають Claude та інші агенти. Відповідати вам агент буде мовою, якою ви до нього звертаєтеся.

## 1. Отримайте API-токен

1. Увійдіть у THub (тестовий стенд: https://thub.digitalspace.studio).
2. Відкрийте **Налаштування профілю** (меню під аватаром) → розділ **API-токени** → **Видати токен**. Дайте токену назву, наприклад «Claude — ноутбук».
3. Одразу скопіюйте токен `crm_at_…`: повторно його не покажуть.
4. Сторінка **Підключення до API** (`/settings/api`) показує адреси API того сервера, на якому ви працюєте.

Токен діє **з вашими правами**, і кожна дія фіксується в аудиті під вашим ім'ям з позначкою агента. Зберігайте токен як пароль. Якщо він міг потрапити до сторонніх, відкличте його в тому ж розділі.

### macOS і Linux

Задайте змінні в терміналі (у файл `~/.zshrc` або `~/.bashrc`, а не у файл у репозиторії):

```bash
export THUB_API_URL=https://thub.digitalspace.studio
export THUB_API_TOKEN=crm_at_...
```

Перевірка:

```bash
python3 plugins/thub-api/skills/thub-graphql/scripts/thub_gql.py query '{ me { name role } }'
```

### Windows

Claude Code на Windows виконує команди в Git Bash, тож приклади зі скіла працюють без змін. Відрізняються дві речі:

- **Python**: встановіть Python 3.8 або новіший з python.org і під час встановлення поставте галочку «Add python.exe to PATH». Запускайте його як `python` або `py -3`. Команда `python3` на Windows часто відкриває Microsoft Store замість Python.
- **Змінні**: задайте їх один раз для свого користувача Windows (у PowerShell), потім перезапустіть Claude Code і термінал:

  ```powershell
  setx THUB_API_URL "https://thub.digitalspace.studio"
  setx THUB_API_TOKEN "crm_at_..."
  ```

  Інший спосіб: блок `"env"` в особистому файлі `%USERPROFILE%\.claude\settings.json`. Не кладіть токен у `.claude/settings.json` проєкту: цей файл потрапляє в git.

Перевірка в PowerShell:

```powershell
python plugins\thub-api\skills\thub-graphql\scripts\thub_gql.py query "{ me { name role } }"
```

Скрипт сам виводить текст у UTF-8, тож кирилиця відображається правильно в будь-якій консолі Windows.

## 2. Встановлення в Claude Code

Виконайте в Claude Code дві команди з Git-адресою цього репозиторію:

```
/plugin marketplace add <Git-адреса цього репозиторію>
/plugin install thub-api@thub-agent-skill
```

Якщо Claude Code попросить, перезапустіть його. Скіл `thub-graphql` підключається сам, коли в завданні йдеться про THub, його API, товари, продажі, виплати тощо. Оновлення: `/plugin marketplace update thub-agent-skill`.

Без маркетплейсу: скопіюйте папку `plugins/thub-api/skills/thub-graphql` у `~/.claude/skills/` (тільки для вас) або в `.claude/skills/` проєкту (для всієї команди).

### Claude Desktop

У застосунку Claude Desktop є два режими, і скіл у них працює по-різному.

**Вкладка Code (рекомендовано).** Це той самий Claude Code, лише у вікні застосунку. Скрипт виконується на вашому комп'ютері й бачить ваші змінні `THUB_API_URL` і `THUB_API_TOKEN`.

1. Задайте змінні, як описано в розділі 1. На Windows задайте їх через `setx` або в системних змінних середовища: Desktop не читає профіль PowerShell. Потім повністю закрийте й знову відкрийте Desktop.
2. Відкрийте вкладку **Code**, натисніть **+** біля поля введення → **Add plugins**, додайте маркетплейс за Git-адресою цього репозиторію та встановіть `thub-api`. Можна й так: введіть ті самі команди `/plugin …`, що й вище, або скопіюйте папку `thub-graphql` у `~/.claude/skills/`.
3. Сесії у WSL плагінів не підтримують, тому на Windows запускайте звичайну локальну сесію.

**Звичайний чат (поки не радимо).** Скіл можна завантажити ZIP-архівом: **Customize → Skills → + → Upload a skill**. В архіві в корені має лежати папка `thub-graphql/`, а в ній `SKILL.md`. Для цього потрібна увімкнена функція виконання коду (**Settings → Capabilities**). Але в чаті скрипт виконується в пісочниці Anthropic, а не на вашому комп'ютері:
- він не бачить ваших змінних середовища, тож токен довелося б вставляти в чат, а так робити не можна;
- вихід в інтернет до `thub.digitalspace.studio` має дозволити власник організації (Team/Enterprise: **Organization settings → Capabilities → network egress**, список дозволених доменів). На особистих тарифах дозволити довільний домен, схоже, не можна.

Для роботи з THub із чату правильніше зробити MCP-конектор з авторизацією. Його поки немає.

## 3. Інші агенти

Скіл — це звичайна папка з файлом `SKILL.md`, тому він працює всюди, де агент читає скіли або файли інструкцій:

- **Codex, Cursor та інші агенти, що читають `.agents/skills`**: скопіюйте `plugins/thub-api/skills/thub-graphql` у `.agents/skills/thub-graphql` свого проєкту.
- **Агенти, що читають `AGENTS.md`**: додайте рядок на зразок
  `For anything about the THub API read path/to/thub-graphql/SKILL.md first, then the reference it points to.`
- **Скрипти й боти**: `scripts/thub_gql.py` не має залежностей, потрібен лише Python 3.8 або новіший.

## 4. Схема API

Команда `thub_gql.py introspect --sdl > thub.graphql` зберігає актуальну схему. Для цього потрібен дійсний токен: без нього сервер відповість помилкою `UNAUTHENTICATED`. Якщо сервер ще не віддає схему (`INTROSPECTION_DISABLED`), візьміть файл `apps/api/schema.graphql` з репозиторію THub тієї версії, що розгорнута на сервері.

## Безпека

- На тестовому стенді лежать реальні дані клієнтів. Не створюйте там тестових записів без погодження.
- Скіл велить агенту питати вашого підтвердження перед будь-якою дією, що рухає гроші, товар або документи.
- Ніколи не комітьте токени. Файли `.env*` уже виключені в `.gitignore`.

## Супровід

Усі приклади перевірені за схемою THub. Після змін в API перевірте їх знову: кожен блок `graphql` у документації та кожен файл `examples/*.graphql` мають проходити `graphql.validate` з актуальним `apps/api/schema.graphql`. Потім підніміть `version` у `plugins/thub-api/.claude-plugin/plugin.json`.

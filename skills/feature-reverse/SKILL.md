---
name: "feature-reverse"
description: "Разобрать игровую фичу по билду, видео и скриншотам и создать фича-документ. Вести пользователя от команды «старт» или «как пользоваться этим инструментом?» в контексте этого скилла до готового документа, самостоятельно выполняя техническую работу. Также редактировать существующие фича-доки."
---

# Feature Reverse

This skill produces production-quality feature documents (.docx) for game features, and suggests edits to existing ones.
Документ описывает фичу после исследования билда и служит референсом для адаптации.

## Вход для пользователя: инструмент как приложение

Пользователь не должен устанавливать зависимости, выполнять команды, разбирать ошибки или знать устройство проекта. Техническую работу выполняй сам. Этот сценарий имеет приоритет над общими шагами сбора информации ниже.

На «старт» в контексте инструмента ответь:

> Давай разберём игровую фичу. Пришли билд игры и напиши, какую фичу разобрать — например, дерево навыков или ежедневные награды. Желательно приложить видео: покажи все возможные взаимодействия с фичей, будто делаешь её обзор — от открытия до выхода, включая кнопки, вкладки, выбор вариантов, подтверждение и отмену действий. Перед записью включи отображение касаний экрана или нажатий мыши, чтобы было видно, куда ты нажимаешь. Если видео нет, можно приложить скриншоты. Остальное я сделаю сам и подготовлю документ.

На «как пользоваться этим инструментом?» объясни только три действия: приложить билд, назвать фичу, по возможности приложить видео или скриншоты. В пункте о видео обязательно объясни требования к обзору взаимодействий и отображению касаний или нажатий мыши, как в стартовом сообщении. Затем предложи прислать материалы. Не выдавай команды терминала и инструкции установки.

При запросе видео уточняй, что нужно показать все доступные взаимодействия и состояния фичи: открытие и закрытие, вкладки, прокрутку, кнопки, выбор и изменение вариантов, подтверждения и отмены, а также ограничения и ошибки, если их можно воспроизвести. Проси делать короткую паузу после действия, чтобы были видны результат и текст. Для записи на телефоне нужно включить отображение касаний, на компьютере — визуализацию нажатий мыши в настройках записи или доступном средстве отображения ввода; одного видимого курсора недостаточно. Не придумывай путь к настройке неизвестного приложения: если пользователь просит помочь включить её, уточни устройство и программу записи.

Если видео уже приложено, сначала посмотри его. Не требуй переснять пригодный материал только из-за отсутствия индикаторов ввода. При непонятном действии или пропущенном существенном сценарии попроси конкретный дополнительный фрагмент и напомни включить отображение ввода; продолжай независимую работу с доступными материалами. Отсутствие некоторых состояний на видео не означает их отсутствие в игре.

Проверь уже приложенные файлы и сообщения. Спрашивай только недостающее. Если билд и фича уже указаны, начинай работу; видео и скриншоты желательны, но их отсутствие не блокирует анализ. Если выбранная фича неоднозначна, уточни её одним понятным вопросом. Не спрашивай про платформу, аудиторию или структуру, когда это можно определить из материалов и шаблона. По умолчанию готовь референс для геймдизайнера и команды разработки.

До технической работы прочитай [инструкции агента](references/agent-workflow.md). Проверь доступ к файлам и запуску программ. Если эта среда умеет только переписываться, прямо скажи: «В этом чате я не могу запускать анализ билда. Открой инструмент в агенте с доступом к файлам и запуску программ и пришли те же материалы». Не изображай выполненный анализ.

После получения материалов самостоятельно подготовь окружение, исследуй билд и визуальные материалы, напиши и проверь документ. Сообщай о значимых результатах простыми словами. Не превращай процесс в анкету или цепочку подтверждений. Настоящие ограничения доступа соблюдай; если без действия пользователя продолжить нельзя, объясни одно конкретное необходимое действие без технической лекции.

Для этой стартовой процедуры согласование оглавления не требуется: используй структуру ниже. Доказательства по умолчанию не включай. В конце вместе с документом можно один раз спросить, нужны ли отдельные доказательства, если предпочтение ещё неизвестно. Не задерживай выдачу документа этим вопросом.

Выдай ссылку на готовый DOCX, коротко перечисли существенные неизвестные правила, если они есть. Данные баланса и другие полезные приложения добавляй по необходимости. Отчёты исследования, код и логи оставляй вне пользовательского документа. При последующих правках продолжай работу с уже полученными материалами.

---

## Формат предложения правок (ОБЯЗАТЕЛЬНО)

Когда пользователь просит сказать, какие правки внести в существующий фичадок (по треду, ревью, фидбеку и т.п.), каждая правка оформляется явно, так чтобы её можно было скопировать в док без додумывания. Размытые формулировки («убрать упоминание товара», «переформулировать под новое решение», «добавить про техдолг») запрещены.

**Замена текста:**

```
### N. <Раздел> → <подраздел / строка таблицы / пункт списка>
**Было:**
> <точная цитата текущего текста из дока>

**Стало:**
> <полный новый текст>
```

**Удаление:**

```
### N. <Раздел> → <место>
**Удалить:**
> <точная цитата удаляемого текста>
```

**Вставка:**

```
### N. <Раздел> → <место>
**Вставить после:** «<точная цитата якорного текста>»   (или «перед», или «в конец раздела»)
> <полный вставляемый текст>
```

Правила:
- Цитаты «Было» и якоря берутся дословно из актуальной версии дока — сначала прочитать док.
- «Стало» и вставки — готовый финальный текст в стиле дока, а не описание того, что написать.
- Таблицы: указывать строку и колонку; новую таблицу давать целиком в markdown.
- Правки нумеровать и идти в порядке следования разделов в доке.
- Открытые вопросы — отдельным блоком в конце («Уточнить до правок»), а если вопрос нужно отразить в доке — вставлять как текст «Уточнить: …» (в .docx — жирный красный).
- Перед списком — 1–2 предложения о сути решения (что поменялось), без пересказа треда.

---

## Workflow (создание / переписывание .docx)

### Step 0 — Read the available document skill
Используй доступный навык создания DOCX. Не требуй отсутствующих путей или конкретной библиотеки. Сохраняй исходник сборки, проверяй документ рендерингом и просмотром всех страниц.

### Step 1 — Gather information
Before writing, extract all available information from:
- Attached PDFs, docs, or images the user shared
- Prior messages in the conversation
- Any wikis or links the user provided

Then ask clarifying questions for anything that blocks writing. See **Clarifying Questions** below.

### Step 2 — Propose structure
Before writing, show the user a flat outline (numbered headings only, no body text).
Если пользователь уже задал правки, сразу внеси их с сохранением остальной структуры. Иначе согласуй существенные вопросы.

### Step 3 — Write the document
Follow the **Document Structure**, **Writing Rules**, and **Formatting Rules** below.
Generate a `.js` file, run it with `node`, validate with the validate script, copy to outputs, present.

### Step 4 — Iterate
The user will ask to expand, fix, or add sections. Edit the `.js` source file, regenerate, revalidate.
Never edit the `.docx` directly — always edit the `.js` and regenerate.

---

## Clarifying Questions

Ask these before writing if the answers aren't already clear from context.
Group them and ask all at once — never ask one at a time across many messages.

**About scope:**
- What platform / game is this for?
- Is there an existing doc to rewrite, or are we starting from scratch?
- What's the target audience — devs, QA, GD, all of the above?

**About mechanics:**
- Are there open design questions that should be marked red in the doc?
- What config parameters does GD/TGD need to control?

**About access restrictions / conditions:**
- What unlocks this feature? At what progression point?
- Are there roles or permission levels that affect what different users see/can do?

**About edge cases:**
- What happens when the feature is used in an unexpected state (offline, mid-session, etc.)?
- Are there corner cases the team has already discussed?

---

## Document Structure

Every feature doc follows this standard structure. Adapt section numbers but keep the order.

```
1.  Концепт               — 2–4 sentences: what it is, why it matters
    1a. Цель фичи         — какую игровую задачу решает фича
2.  User Flow            — numbered steps, 1 action per step; immediately after concept
3.  Глоссарий             — term table (term | definition), ordered so deps come first
4.  Рейтинговая система   — (if applicable) formulas, examples, edge cases
5.  [Core mechanic]       — main system description (e.g. Окно кланов, Окно выбора босса)
    5.x Подраздел         — one subsection per logical unit (window type, tab, state)
6.  [Secondary mechanic]  — (e.g. Ранги, Уведомления, Лобби)
    ...
N-3. Вступление / Доступ  — conditions, process, errors
N-2. Общая часть          — Миграция | Аналитика | Читы
```

The exact sections depend on the feature. Always include:
Концепт, User Flow, Глоссарий, Общая часть.

---

## Writing Rules

### Completeness — the document must be "избыточным" (redundant-complete)
Сохраняй все полезные сведения о фиче; служебные сведения исследования в документ не включаются.
If something doesn't fit the structure, flag it to the user rather than silently dropping it.

### Precision over brevity
Each subsection should close all questions a developer, QA engineer, or localizer might have.
Vague phrases like "works as expected" or "standard behavior" are never acceptable.

### Open questions
Any unresolved design decision must be marked with **bold red text** in the doc.
Format: `new TextRun({ text: "Уточнить: ...", bold: true, color: "CC0000" })`
Never leave an open question as a plain comment or a TODO — it must be visually distinct.

### One source of truth
If the same rule appears in two places (e.g., button behavior described in both the tab section
and the button table), one of them must be the canonical description and the other a cross-reference.
Never duplicate full descriptions — divergence causes bugs.

### Tables for states and conditions
Any element with more than one state, or any action with different behavior depending on role/context,
must be described in a table, not prose. Prose is for narrative; tables are for logic.

### Миграция section
Always think through what player data this feature touches and list it explicitly.
For a "port" / rewrite project, list every player-side field that must be migrated.
Empty migration sections are only acceptable if the feature has zero persistent state.

### Аналитика section
Описывай существующий сбор данных в исходной игре: подтверждённые события, момент регистрации, состав данных и условия, при которых дополнительные поля присутствуют или отсутствуют. Названия и назначение полей объясняй человеческим языком, без служебных кодов и рассказа о ходе исследования.

Проверяй охват воронки, использования фичи, жизненного цикла, конверсии и возвращаемости. Это направления проверки, а не требование придумать события для каждого пункта. Если сбор не подтверждён, прямо обозначь пробел; не утверждай, что события отсутствуют в игре. Отделяй регистрацию события клиентом от подтверждённой доставки на сервер.

Не заменяй описание исходной аналитики рекомендациями для нового проекта. Предложения по новым событиям добавляй только по запросу пользователя и явно отмечай как предложения.


---

## Formatting Rules (docx-js)

Пример вспомогательных функций при использовании docx-js (сам документ «Кланы» не требуется):
- `h1(text)` / `h2(text)` / `h3(text)` — headings with correct color/size
- `p(runs)` — paragraph, accepts string or array of TextRun
- `bold(text)` / `run(text)` / `italic(text)` / `red(text)` — inline runs
- `bullet(runs, level)` — bullet list item (never use unicode bullets directly)
- `numbered(runs)` — numbered list item
- `note(text)` — indented italic grey note
- `tableHeaderCell(text, width)` / `tableCell(runs, width, shade)` / `multilineCell(paragraphs, width)`

**Table rules (critical):**
- Always set both `columnWidths` on the Table AND `width` on each cell — both must sum correctly
- Always use `ShadingType.CLEAR` — never `SOLID`
- Header rows: fill `"E8EEF4"`, bold text size 20
- Alternating body rows: use `"F7F9FC"` for shaded rows, `"FFFFFF"` for plain
- `cellMargins = { top: 100, bottom: 100, left: 140, right: 140 }`

**Color palette:**
- H1: `color: "1F3864"` (dark navy)
- H2/H3: `color: "2E5A9C"` (medium blue)
- Red flags / open questions: `color: "CC0000"`, bold
- Notes: `color: "666666"`, italic

**Page setup:** US Letter, 1" margins on all sides (12240 × 15840 DXA).

**After generating:** используй доступный валидатор и просмотр всех страниц; пример для среды с этими инструментами:
```bash
node filename.js
python3 /mnt/skills/public/docx/scripts/office/validate.py output.docx
```
Fix any validation errors before presenting the file.

---

## Section-Specific Patterns

### Глоссарий
Two-column table: term (bold, shaded) | definition.
Order: if term A is used in the definition of term B, term A comes first.
Include every term used in the document that a new reader might not know.

### Окно / Вкладки (UI windows and tabs)
For each window type or tab, always describe:
1. When it opens / who sees it
2. All UI elements and their content (as bullet list or table)
3. All interactive elements and what they do
4. Bottom panel buttons — in a table keyed by context/role
5. Update triggers (when does content refresh)


### Корнер кейсы
Always include a corner cases section after any lobby or multi-player mechanic.
Cover at minimum: what if the creator goes offline, what if the clan state changes mid-flow,
what if max capacity is hit simultaneously by two players.

---

## Quality Checklist

Before presenting the final document, verify:

- [ ] Every section from the standard structure is present or explicitly omitted with a reason
- [ ] All open questions are marked bold red
- [ ] No section says "описано выше" without an explicit section reference
- [ ] Миграция lists concrete data fields, not just "no migration needed" without justification
- [ ] Аналитика описывает подтверждённый сбор в исходной игре; неизвестное обозначено, предложенные события не выданы за существующие
- [ ] User Flow расположен сразу после Концепта и Цели фичи
- [ ] Нет Декомпозиции и Юзерстори; вместо Мотивации — Цель фичи
- [ ] Every table has both columnWidths and per-cell widths
- [ ] Документ проверен доступным валидатором и визуальным просмотром
- [ ] No duplicate logic (same rule described twice in full)
- [ ] Corner cases covered for any multi-step or multi-player flow
## Специфика документа после реверс-инжиниринга

Сохраняй остальную структуру исходного шаблона и порядок: Концепт и Цель фичи, User Flow, Глоссарий, Рейтинговая система при применимости, основные и дополнительные механики, Вступление / Доступ, Общая часть (Миграция, Аналитика, Читы). Корнер кейсы включай для существенных граничных ситуаций. Декомпозиция и Юзерстори не включаются, Мотивация заменяется Целью фичи. Отдельный раздел о связях с другими фичами не включается.

Не выдумывай сведения ради заполнения шаблона. Неизвестное помечай «Уточнить: …» жирным красным. Предложения по аналитике, миграции и средствам тестирования для адаптации явно отделяй от существующих правил игры.

По умолчанию запрещены обфусцированные имена, адреса машинного кода, коды источников, хеши, XPath, таймкоды, журналы инструментов и объяснения расшифровки. Пиши о поведении фичи человеческим языком, а не о ходе исследования.

Если предпочтение неизвестно, один раз спроси, нужны ли отдельные доказательства корректности описания. Пока ответа нет, основной документ готовь без доказательств. Уже выраженное предпочтение не переспрашивай. Доказательства выдавай отдельным файлом; в основной текст помещай только по прямому запросу.

Скриншоты из загруженного видео размещай непосредственно рядом с описанием соответствующей механики или внешнего вида. Связанный текст, изображение и подпись должны оставаться рядом при вёрстке, желательно на одной странице. Подпись объясняет состояние фичи без таймкода. Не заменяй такие иллюстрации отдельной галереей.

Инструкции конкретной среды создания DOCX имеют приоритет над приведёнными примерами JS и путей. Допустимы другие библиотеки и редактирование исходника сборки на другом языке.

Перед выдачей проверяй видимый текст DOCX, Markdown и копии внутри архивов на остатки технического отчёта. Обновляй все выдаваемые копии, а существенно исправленную редакцию выдавай с отдельным именем.

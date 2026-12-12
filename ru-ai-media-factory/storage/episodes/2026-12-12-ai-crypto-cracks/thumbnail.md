# Превью: 2026-12-12-ai-crypto-cracks

Формат: Shorts. Основной кадр-обложка 1080×1920, всё ключевое в центральной зоне.
Для рекомендуемой концепции ниже есть вариант 1280×720 для блога и длинного формата.
`seo.md` к моменту работы ещё не было. Текст на превью сверен с рабочим названием
«Трещины в шифровании интернета: что нашли при тестах ИИ» и не повторяет его дословно.

Ограничения из фактчека и сценария (действуют для всех концепций):
- Замок только целый и закрытый, с одной тонкой трещиной. Сломанный, открытый или
  расколотый замок не показываем.
- Нельзя писать «ИИ взломал» или «ИИ нашёл». Слабости нашли исследователи при тестах
  моделей [S1].
- Нет стрелок и других связей между Chrome и находками. Chrome на превью не появляется.
- Логотипов компаний нет совсем. Нет красного цвета, тревожных эффектов, бейджей и цифр.
- Формулы на фоне абстрактные и нечитаемые, без узнаваемых алгоритмов, кривых и схем.

Общие правила серии: жирный гротеск с кириллицей (Montserrat ExtraBold 800 или Inter Black 900),
ВСЕ ЗАГЛАВНЫЕ, плотный интерлиньяж 0.95. Основной цвет текста Silver `#E5E7EB`, одно
ключевое слово выделено акцентом Electric Blue `#3B82F6`. Других ярких цветов в кадре нет.
Тень: `#090D18`, непрозрачность 80 %, размытие 24 px, смещение 0/6 px. Обводка 6 px
`#090D18` (для 1280×720 4 px).

Безопасные зоны Shorts 1080×1920: верхние 220 px и нижние 420 px перекрывает интерфейс
(название, кнопки, подписи). Правые 140 px заняты колонкой кнопок. Объект и текст
держим в зоне x 80–940, y 260–1500.

---

## Концепция 1 ⭐ (рекомендуемая)
- **Идея:** целый светящийся замок HTTPS, по которому идёт одна тонкая трещина, а сквозь
  неё видны формулы. Подпись говорит, что слабость была там всегда. Кликают из-за
  парадокса: если трещина была всегда, почему о ней говорят только сейчас? Ответ даёт ролик
  (блоки 1–3, [S1]: «have always existed»).
- **Текст:** «ТРЕЩИНА БЫЛА ВСЕГДА» (3 слова, акцентное слово «ВСЕГДА»).
- **Композиция (1080×1920):**
  - Фон: Midnight `#090D18`, к центру мягкий радиальный переход в Deep Navy `#172554`,
    по краям еле заметная сетка нейросети / схемы (непрозрачность ≈ 15 %).
  - Центр, y 300–1050: голографический замок Silver высотой ≈ 700 px (≈ 36 % кадра),
    дужка закрыта. По корпусу сверху вниз идёт одна тонкая трещина толщиной 3–6 px,
    изнутри светится Electric Blue. Сквозь трещину видны абстрактные символы-формулы.
  - Ниже, y 1120–1480: текстовый блок в две строки, ≈ 360 px по высоте.
  - Свет: замок подсвечен сзади Electric Blue, на краях лёгкий Violet `#8B5CF6`.
    Яркий акцент один: голубое свечение трещины, оно же цвет акцентного слова.
- **Промпт (1080×1920):** `Minimal futuristic illustration, a single closed and fully intact glowing holographic padlock floating in the center of the frame, shackle locked, one very thin hairline crack running down its body, soft electric blue light (#3B82F6) glowing from inside the crack, faint abstract unreadable mathematical glyphs visible through the crack, translucent silver (#E5E7EB) hologram material, dark midnight background (#090D18) fading to deep navy (#172554) in the center, subtle neural network lines and circuit traces at the edges at low opacity, gentle violet (#8B5CF6) rim light, calm mood, high contrast, clean composition, large empty dark area in the lower third for text, centered subject, vertical 9:16, 1080x1920, no text, no letters, no numbers, no logos, no real people, no broken lock, no open lock, no shattered pieces, no red color, no warning signs`
- **Наложение текста (1080×1920):** Montserrat ExtraBold. Строка 1 «ТРЕЩИНА БЫЛА» и строка 2
  «ВСЕГДА». Кегль ≈ 150 px (высота заглавных ≈ 110 px), ширина блока ≤ 860 px, выравнивание
  по центру, блок центрирован по x = 540, верх блока на y ≈ 1130. «ТРЕЩИНА БЫЛА» Silver,
  «ВСЕГДА» Electric Blue `#3B82F6` с внешним свечением того же цвета (размытие 30 px, 40 %).
  Обводка 6 px `#090D18` и тень по общим правилам. Текст не заходит на замок.

### Вариант 1280×720 (блог, длинный формат)
- **Композиция:** замок с трещиной в правой половине, центр по x ≈ 900, высота ≈ 520 px
  (≈ 72 % кадра). Левая половина, x 60–640: тёмная зона под текст. Сетка нейросети по
  левому и нижнему краю, непрозрачность ≈ 12 %. Правый нижний угол (≈ 200×90 px) пустой,
  там будет таймкод YouTube.
- **Промпт:** `Minimal futuristic illustration, a single closed and fully intact glowing holographic padlock on the right side of the frame, shackle locked, one very thin hairline crack running down its body, soft electric blue light (#3B82F6) glowing from inside the crack, faint abstract unreadable mathematical glyphs visible through the crack, translucent silver (#E5E7EB) hologram material, dark midnight background (#090D18) with a deep navy (#172554) glow behind the lock, subtle neural network lines at low opacity, gentle violet (#8B5CF6) rim light, calm mood, high contrast, left half of the frame empty and dark for text, 16:9, 1280x720, no text, no letters, no numbers, no logos, no real people, no broken lock, no open lock, no shattered pieces, no red color, no warning signs`
- **Наложение текста:** Montserrat ExtraBold, три строки «ТРЕЩИНА» / «БЫЛА» / «ВСЕГДА»,
  кегль ≈ 92 px, интерлиньяж 0.95, блок высотой ≈ 250 px (≈ 1/3 кадра), выравнивание по
  левому краю, x = 64, блок центрирован по вертикали (верх на y ≈ 235). «ВСЕГДА» Electric
  Blue, остальное Silver. Обводка 4 px `#090D18`, тень: размытие 16 px, смещение 0/4 px.
  Положение текста слева сохраняем для всей серии длинных превью.

---

## Концепция 2
- **Идея:** две отдельные лупы над стеной абстрактных формул, под каждой подсвечено своё
  место. Это визуальная версия фразы «нашли по отдельности» [S1]. Кликают из любопытства:
  что именно нашли и кто?
- **Текст:** «ЧТО НАШЛИ ИССЛЕДОВАТЕЛИ?» (3 слова, акцент «НАШЛИ»). Действующее лицо
  исследователи, а не ИИ.
- **Композиция (1080×1920):** фон Midnight, стена полупрозрачных символов Silver
  (непрозрачность 25 %) по всему кадру. В центре, y 350–1050, две голографические лупы
  (каждая ≈ 380 px), одна выше и левее, другая ниже и правее, без пересечения. Под стеклом
  каждой символы подсвечены Electric Blue. Текстовый блок на y 1120–1480. Лёгкий Violet
  только в бликах на стекле.
- **Промпт:** `Minimal futuristic illustration, two separate holographic magnifying glasses hovering over a dark wall of faint abstract unreadable mathematical glyphs, each lens reveals a small cluster of symbols glowing soft electric blue (#3B82F6), lenses do not overlap, translucent silver (#E5E7EB) hologram material, midnight background (#090D18) with deep navy (#172554) gradient, subtle violet (#8B5CF6) reflections on the glass, thin neural network lines at the edges, calm investigative mood, high contrast, empty dark lower third for text, centered composition, vertical 9:16, 1080x1920, no text, no letters, no numbers, no logos, no real people, no red color`
- **Наложение текста:** Montserrat ExtraBold, строки «ЧТО НАШЛИ» / «ИССЛЕДОВАТЕЛИ?», кегль
  ≈ 128 px (длинное второе слово должно уместиться в 860 px), центр по x = 540, верх блока
  на y ≈ 1140. «НАШЛИ» Electric Blue, остальное Silver. Обводка и тень по общим правилам.

---

## Концепция 3
- **Идея:** смартфон с открытым сайтом, замок в адресной строке спокойно светится, вокруг
  экрана мягкий голографический щит. Кликают из-за личного вопроса «а мне это грозит?».
  Ролик прямо отвечает: по словам компаний, немедленной угрозы нет (блок 4, [S1]).
- **Текст:** «ОПАСНО ЛИ СЕЙЧАС?» (3 слова, акцент «СЕЙЧАС?»). Это вопрос, а не утверждение,
  поэтому он не нагнетает и не обещает лишнего.
- **Композиция (1080×1920):** фон Midnight → Deep Navy. В центре, y 300–1050, схематичный
  смартфон (≈ 420×800 px) из тонких линий Silver. На экране абстрактные плашки без текста,
  наверху значок закрытого замка. Вокруг телефона полупрозрачный голографический купол-щит
  Electric Blue. Сетка нейросети по краям. Текст на y 1120–1480. Интерфейс браузера
  схематичный и явно графический, никаких реальных элементов UI и логотипов.
- **Промпт:** `Minimal futuristic line-art illustration, a simple schematic smartphone outline in the center, abstract blank content blocks on the screen, a small closed padlock icon at the top of the screen glowing calmly, a soft translucent holographic dome shield in electric blue (#3B82F6) surrounding the phone, silver (#E5E7EB) thin lines, midnight background (#090D18) with deep navy (#172554) radial glow, faint neural network pattern at the edges, gentle violet (#8B5CF6) highlights, calm reassuring mood, high contrast, empty dark lower third for text, vertical 9:16, 1080x1920, no text, no letters, no numbers, no logos, no real browser interface, no real people, no red color, no warning signs`
- **Наложение текста:** Montserrat ExtraBold, строки «ОПАСНО ЛИ» / «СЕЙЧАС?», кегль ≈ 150 px,
  центр по x = 540, верх блока на y ≈ 1130. «СЕЙЧАС?» Electric Blue, остальное Silver.
  Обводка и тень по общим правилам.

---

## Почему рекомендуем концепцию 1
- Повторяет главный кадр ролика (блок 1), поэтому превью и первый кадр совпадают и
  обещание выполняется сразу.
- Текст опирается на прямую цитату из первоисточника («have always existed», [S1]) и
  дополняет название, а не повторяет его. «Трещина» в названии стоит во множественном числе
  и относится к шифрованию, на превью добавлен новый смысл: «всегда».
- Один объект, один акцентный цвет, сильный контраст. Читается на телефоне.
- Риск: генератор может «разбить» замок. Перед наложением текста проверить, что дужка
  закрыта, корпус цел, трещина одна и тонкая, в формулах нет читаемых символов или названий.
  Если генерация не проходит проверку, трещину рисуем вручную вектором поверх целого замка.

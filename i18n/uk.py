# Ukrainian text for qnative.site. Each entry is (English text exactly as on the page, Ukrainian text).
# COMMON is applied to every page after the page's own list; longer strings come first.

COMMON = [
    # header and footer
    ('>Home</a>', '>Головна</a>'),
    ('>Docs</a>', '>Документація</a>'),
    ('>Download</a>', '>Завантажити</a>'),
    ('>QISA specification</a>', '>Специфікація QISA</a>'),
    ('>QISA on GitHub</a>', '>QISA на GitHub</a>'),
    ('>Privacy Policy</a>', '>Політика конфіденційності</a>'),
    ('>Legal Notice</a>', '>Правова інформація</a>'),
    ('>Contact</a>', '>Контакти</a>'),
    ('>Cookie settings</a>', '>Налаштування cookies</a>'),
    ('aria-label="Menu"', 'aria-label="Меню"'),
    ('aria-label="Main"', 'aria-label="Головне меню"'),
    ('aria-label="Switch theme" title="Switch theme"', 'aria-label="Змінити тему" title="Змінити тему"'),
    ('<link rel="preload" href="../assets/fonts/inter-latin-opsz-normal.woff2"',
     '<link rel="preload" href="../assets/fonts/inter-cyrillic-opsz-normal.woff2"'),
]

# the diagram "Commands, not gates" is on the home page and on qisa.html
DIAGRAM = [
    ('aria-label="Classic: each algorithm is its own circuit, built in a quantum SDK and compiled for the QPU. QNative: algorithms call a few QISA commands, and the runtime turns each command into gates."',
     'aria-label="Класичний підхід: кожен алгоритм є окремою схемою, побудованою в квантовому SDK і скомпільованою для QPU. QNative: алгоритми викликають кілька команд QISA, а середовище виконання перетворює кожну команду на гейти."'),
    ('letter-spacing="3">CLASSIC</text>', 'letter-spacing="3">КЛАСИЧНО</text>'),
    ('>Each algorithm is its own circuit, built in a quantum SDK for the QPU</text>',
     '>Кожен алгоритм є окремою схемою, побудованою в квантовому SDK для QPU</text>'),
    ('>Algorithm</text>', '>Алгоритм</text>'),
    ('>built as a circuit</text>', '>побудований як схема</text>'),
    ('>gates</text>', '>гейти</text>'),
    ('>Algorithms call a small set of QISA commands; the runtime turns each command into gates</text>',
     '>Алгоритми викликають невеликий набір команд QISA; середовище виконання перетворює кожну команду на гейти</text>'),
    ('>Algorithms</text>', '>Алгоритми</text>'),
    ('>Search</text>', '>Пошук</text>'),
    ('>Factoring</text>', '>Факторизація</text>'),
    ('>Optimization</text>', '>Оптимізація</text>'),
    ('>Counting</text>', '>Підрахунок</text>'),
    ('>Simulation</text>', '>Моделювання</text>'),
    ('>QISA commands</text>', '>Команди QISA</text>'),
    ('<div class="eyebrow">Commands, not gates</div>', '<div class="eyebrow">Команди, а не гейти</div>'),
    ('<h2>Algorithms talk to the quantum computer through a few commands</h2>',
     '<h2>Алгоритми спілкуються з квантовим комп’ютером через кілька команд</h2>'),
    ('<p class="sub">The usual way, every algorithm is its own circuit, built with a quantum SDK and compiled for the processor. With QNative an algorithm calls a small set of QISA commands, and the runtime turns each command into the gates of the machine it runs on.</p>',
     '<p class="sub">Зазвичай кожен алгоритм є окремою схемою, яку будують у квантовому SDK і компілюють для процесора. З QNative алгоритм викликає невеликий набір команд QISA, а середовище виконання перетворює кожну команду на гейти тієї машини, на якій вона працює.</p>'),
]

META = [
    ('content="QNative puts one layer between your algorithm and the hardware: QISA, an open set of 25 quantum instructions. Write them in BASIQ, C, Excel, SQL or JavaScript. The same program runs on a simulator, on real quantum computers and on any ordinary CPU."',
     'content="QNative ставить один шар між вашим алгоритмом і обладнанням: QISA, відкритий набір із 25 квантових інструкцій. Пишіть їх на BASIQ, C, Excel, SQL або JavaScript. Та сама програма працює на симуляторі, на справжніх квантових комп’ютерах і на будь-якому звичайному процесорі."'),
    ('content="QISA: 25 quantum instructions that ordinary programs call directly. Write them in the language you already use; run on a simulator, on real quantum computers or on any CPU."',
     'content="QISA: 25 квантових інструкцій, які звичайні програми викликають напряму. Пишіть мовою, якою вже користуєтеся; запускайте на симуляторі, на справжніх квантових комп’ютерах або на будь-якому процесорі."'),
    ('<meta name="keywords" content="QNative, QISA, quantum instruction set,',
     '<meta name="keywords" content="QNative, QISA, квантові обчислення, квантове програмування, квантовий комп’ютер, набір квантових інструкцій, quantum instruction set,'),
]

INDEX = META + DIAGRAM + [
    ('<title>QNative — the simplest way to program quantum computers</title>',
     '<title>QNative — найпростіший спосіб програмувати квантові комп’ютери</title>'),
    ('content="QNative — the simplest way to program quantum computers"',
     'content="QNative — найпростіший спосіб програмувати квантові комп’ютери"'),
    ('<div class="tag">QISA · open specification</div>', '<div class="tag">QISA · відкрита специфікація</div>'),
    ('<h1>The simplest way to <em>program quantum computers</em></h1>',
     '<h1>Найпростіший спосіб <em>програмувати квантові комп’ютери</em></h1>'),
    ('>A small command set: QISA</p>', '>Невеликий набір команд: QISA</p>'),
    ('''<p class="lead">Direct integration into classic software, on many platforms. Instead of a circuit built for one machine, a few dozen commands
        that say what you want: search, find the minimum, count, find a period, evolve in time, run a circuit. The same commands work in three ways.</p>''',
     '''<p class="lead">Пряма інтеграція в класичне програмне забезпечення на багатьох платформах. Замість схеми, побудованої для однієї машини, кілька десятків команд,
        які кажуть, чого ви хочете: знайти, знайти мінімум, порахувати, знайти період, обчислити еволюцію в часі, виконати схему. Ті самі команди працюють трьома способами.</p>'''),
    ('>Try it in the browser</a>', '>Спробувати в браузері</a>'),
    ('>Fundamentals</a>', '>Основи</a>'),
    ('>How it compares</a>', '>Порівняння</a>'),
    ('aria-label="The QNative stack, from hardware up"', 'aria-label="Стек QNative, від обладнання вгору"'),
    ('<span class="lb">Applications</span><div class="row"><i>search</i><i>optimization</i><i>chemistry</i><i>physics</i><i>learning</i></div>',
     '<span class="lb">Застосунки</span><div class="row"><i>пошук</i><i>оптимізація</i><i>хімія</i><i>фізика</i><i>навчання</i></div>'),
    ('<span class="lb">Languages and platforms</span>', '<span class="lb">Мови та платформи</span>'),
    ('<i>microcontrollers</i>', '<i>мікроконтролери</i>'),
    ('<span class="lb">QNative runtime</span><div class="row"><i class="w q">library · simulator · compiler to the chip\'s gates</i>',
     '<span class="lb">Середовище виконання QNative</span><div class="row"><i class="w q">бібліотека · симулятор · компілятор у гейти чипа</i>'),
    ('<span class="lb">Instruction sets</span>', '<span class="lb">Набори інструкцій</span>'),
    ('<span class="lb">Hardware</span>', '<span class="lb">Обладнання</span>'),

    # three forms
    ('<h3>Extends the CPU instruction set</h3>', '<h3>Розширює набір інструкцій процесора</h3>'),
    ('''<p>Quantum instructions inside ordinary programs. Build once with your usual compiler. On a plain CPU the
          program computes the answer classically; under a QNative runtime the same binary runs on a simulator or a quantum computer.</p>''',
     '''<p>Квантові інструкції всередині звичайних програм. Зберіть один раз своїм звичним компілятором. На звичайному процесорі
          програма обчислює відповідь класично; під середовищем виконання QNative той самий двійковий файл працює на симуляторі або на квантовому комп’ютері.</p>'''),
    ('/* one instruction: QSEARCH */', '/* одна інструкція: QSEARCH */'),
    ('>More about the extension →</a>', '>Більше про розширення →</a>'),
    ('<h3>A library, ported everywhere</h3>', '<h3>Бібліотека, перенесена всюди</h3>'),
    ('''<p>The same commands as functions with the same names in spreadsheets, SQL databases, Python, JavaScript, C#, Java, Rust, Go,
          on phones, in game engines and on microcontrollers.</p>''',
     '''<p>Ті самі команди як функції з тими самими назвами в електронних таблицях, базах даних SQL, Python, JavaScript, C#, Java, Rust, Go,
          на телефонах, в ігрових рушіях і на мікроконтролерах.</p>'''),
    ('>Docs for your platform →</a>', '>Документація для вашої платформи →</a>'),
    ('<h3>A language: BASIQ</h3>', '<h3>Мова: BASIQ</h3>'),
    ('''<p>Quantum BASIC. Write the commands as a short program and run it in the browser, on the command line or on a quantum computer.
          Made for learning.</p>''',
     '''<p>Квантовий BASIC. Запишіть команди короткою програмою і запустіть її в браузері, у командному рядку або на квантовому комп’ютері.
          Створений для навчання.</p>'''),
    ('>Open BASIQ →</a>', '>Відкрити BASIQ →</a>'),

    # docs per platform
    ('<h2>Start on your platform</h2>', '<h2>Почніть на своїй платформі</h2>'),
    ('<p class="sub">Each platform has its own page in the documentation: how to install, the functions, examples.</p>',
     '<p class="sub">Кожна платформа має власну сторінку в документації: встановлення, функції, приклади.</p>'),
    ('<h3>Spreadsheets and databases</h3>', '<h3>Електронні таблиці та бази даних</h3>'),
    ('<h3>Languages</h3>', '<h3>Мови</h3>'),
    ('>QISA in C</a>', '>QISA у C</a>'),
    ('<h3>Devices</h3>', '<h3>Пристрої</h3>'),
    ('<h3>Phones and games</h3>', '<h3>Телефони та ігри</h3>'),
    ('<h3>Science and computers</h3>', '<h3>Наука та комп’ютери</h3>'),
    ('>Scientific tools</a>', '>Наукові інструменти</a>'),
    ('>HPC clusters</a>', '>HPC-кластери</a>'),

    # under the hood
    ('<h2>Under the hood</h2>', '<h2>Під капотом</h2>'),
    ('<p class="sub">The details live on their own page.</p>', '<p class="sub">Подробиці зібрані на окремій сторінці.</p>'),
    ('>Fundamentals: from quantum physics to QISA</a>', '>Основи: від квантової фізики до QISA</a>'),
    ('>One algorithm, six ways</a>', '>Один алгоритм, шість способів</a>'),
    ('>Compared with other ways to write it</a>', '>Порівняння з іншими способами запису</a>'),
    ('>All 25 instructions</a>', '>Усі 25 інструкцій</a>'),
    ('>Where it runs</a>', '>Де це працює</a>'),
    ('>QISA specification</a>', '>Специфікація QISA</a>'),

    # contact
    ('<h2 class="contact-us__content__title">Get in Touch</h2>', '<h2 class="contact-us__content__title">Зв’яжіться з нами</h2>'),
    ('<p class="contact-us__content__text">Questions about QNative, integrations or a runtime for your hardware? Please fill in the contact form.</p>',
     '<p class="contact-us__content__text">Маєте питання про QNative, інтеграції або середовище виконання для вашого обладнання? Заповніть форму.</p>'),
    ('<label for="firstName">First Name</label>', '<label for="firstName">Ім’я</label>'),
    ('placeholder="Type name here..."', 'placeholder="Ваше ім’я..."'),
    ('<label for="lastName">Last Name</label>', '<label for="lastName">Прізвище</label>'),
    ('placeholder="Type surname here..."', 'placeholder="Ваше прізвище..."'),
    ('placeholder="Type email here..."', 'placeholder="Ваш email..."'),
    ('<label for="message">Message</label>', '<label for="message">Повідомлення</label>'),
    ('placeholder="Type message here..."', 'placeholder="Ваше повідомлення..."'),
    ('type="submit">Submit</button>', 'type="submit">Надіслати</button>'),
]

QISA = META + DIAGRAM + [
    ('<title>QISA in detail — QNative</title>', '<title>QISA докладно — QNative</title>'),
    ('content="QISA in detail — QNative"', 'content="QISA докладно — QNative"'),
    ('<h1 style="font-size:44px">QISA in detail</h1>', '<h1 style="font-size:44px">QISA докладно</h1>'),
    ('<p class="lead">The same commands in six places, side by side with the usual way of writing them, the full instruction set and where it runs.</p>',
     '<p class="lead">Ті самі команди в шести місцях, поруч зі звичним способом запису, повний набір інструкцій і де він працює.</p>'),

    # the idea
    ('<div class="eyebrow">The idea</div>', '<div class="eyebrow">Ідея</div>'),
    ('<h2>Not a pile of gates. A small set of commands.</h2>', '<h2>Замість купи гейтів — невеликий набір команд.</h2>'),
    ('''<p class="sub">A quantum program is usually a circuit, built in an SDK and compiled for one machine. QISA gives you a few dozen
      commands that say what you want: search, find the minimum, count, find a period, evolve in time, run a circuit.
      The runtime turns each command into the gates of the machine it runs on.</p>''',
     '''<p class="sub">Квантова програма зазвичай є схемою, побудованою в SDK і скомпільованою для однієї машини. QISA дає кілька десятків
      команд, які кажуть, чого ви хочете: знайти, знайти мінімум, порахувати, знайти період, обчислити еволюцію в часі, виконати схему.
      Середовище виконання перетворює кожну команду на гейти тієї машини, на якій вона працює.</p>'''),
    ('''<p class="sub"><b>QISA is an algorithm-oriented quantum instruction set that exposes reusable quantum computational
      primitives and preserves their specified semantics across heterogeneous execution backends.</b> Each command means
      the same thing everywhere, as the specification defines it: exact on a simulator, up to the noise on a real
      quantum computer, and exact for the chosen formula where a command approximates a physical evolution.''',
     '''<p class="sub"><b>QISA — алгоритмо-орієнтований набір квантових інструкцій, який надає багаторазові квантові обчислювальні
      примітиви і зберігає їхню визначену семантику на різнорідних бекендах виконання.</b> Кожна команда означає
      те саме всюди, як визначає специфікація: точно на симуляторі, з точністю до шуму на справжньому
      квантовому комп’ютері і точно для обраної формули там, де команда наближує фізичну еволюцію.'''),
    ('>What the commands promise</a>', '>Що гарантують команди</a>'),
    ('<div class="eyebrow" style="margin:0 0 6px">one layer</div>', '<div class="eyebrow" style="margin:0 0 6px">один шар</div>'),
    ('<p>25 instructions · open specification · conformance suite</p>', '<p>25 інструкцій · відкрита специфікація · набір тестів відповідності</p>'),
    ('<h3>Any CPU</h3><p>No quantum hardware: the same file computes the answer classically.</p>',
     '<h3>Будь-який процесор</h3><p>Без квантового обладнання той самий файл обчислює відповідь класично.</p>'),
    ('<h3>Simulator</h3><p>Exact or with a device\'s noise, on your computer or in the browser.</p>',
     '<h3>Симулятор</h3><p>Точний або з шумом пристрою, на вашому комп’ютері чи в браузері.</p>'),
    ('<h3>Real quantum computers</h3><p>Compiled to the chip\'s own gates and sent as one job.</p>',
     '<h3>Справжні квантові комп’ютери</h3><p>Компілюється у власні гейти чипа і надсилається одним завданням.</p>'),

    # six ways
    ('<div class="eyebrow">The proof</div>', '<div class="eyebrow">Доказ</div>'),
    ('<h2>One algorithm. Six ways to write it. One answer.</h2>', '<h2>Один алгоритм. Шість способів запису. Одна відповідь.</h2>'),
    ('''<p class="sub">Shor's algorithm: the period of 7<sup>x</sup> mod 15, which gives the factors of 15. Here it is in six places QNative lives.
      In each one you write only the function; the same QISA command, QPERIOD, builds the oracle and finds the period with the quantum Fourier transform. No gates.</p>''',
     '''<p class="sub">Алгоритм Шора: період 7<sup>x</sup> mod 15, з якого виходять множники 15. Ось він у шести місцях, де живе QNative.
      У кожному ви пишете лише функцію; та сама команда QISA, QPERIOD, будує оракул і знаходить період квантовим перетворенням Фур’є. Жодних гейтів.</p>'''),
    ('<div class="res">about 900 x  15 = 3 x 5</div>', '<div class="res">близько 900 x  15 = 3 x 5</div>'),
    ('<tr><th>1</th><td>period</td><td>factor</td><td>factor</td></tr>', '<tr><th>1</th><td>період</td><td>множник</td><td>множник</td></tr>'),
    ('<span>app.js · browser or Node</span>', '<span>app.js · браузер або Node</span>'),
    ('<span class="name">C — one instruction</span>', '<span class="name">C — одна інструкція</span>'),
    ('/* 7^x mod 15, as ordinary C */', '/* 7^x mod 15 звичайною мовою C */'),
    ('''<p class="note"><b>One command, one answer.</b> The function can be any formula in x, such as <code>2^x mod 21</code> (period 6, so 21 = 3 × 7).
      QPERIOD checks the period it found on the function before it returns it, so Excel, SQL, JavaScript, Python and C give <code>4</code>.
      BASIQ shows every shot: about 9 in 10 find the period, the others measure 0, which says nothing. For 15 an ordinary computer is faster, of course; Shor's algorithm matters for numbers with hundreds of digits.</p>''',
     '''<p class="note"><b>Одна команда, одна відповідь.</b> Функцією може бути будь-яка формула від x, наприклад <code>2^x mod 21</code> (період 6, отже 21 = 3 × 7).
      QPERIOD перевіряє знайдений період на функції, перш ніж повернути його, тому Excel, SQL, JavaScript, Python і C дають <code>4</code>.
      BASIQ показує кожен запуск: приблизно 9 із 10 знаходять період, решта вимірює 0, що нічого не каже. Для 15 звичайний комп’ютер, звісно, швидший; алгоритм Шора важливий для чисел із сотнями цифр.</p>'''),

    # compare
    ('<div class="eyebrow">Compare</div>', '<div class="eyebrow">Порівняння</div>'),
    ('<h2>Grover\'s search, written the usual way and the QNative way</h2>', '<h2>Пошук Гровера, записаний звичним способом і способом QNative</h2>'),
    ('<p class="sub">Find item 5 among eight. Every program below is complete and was run: on a simulator each finds 5 in about 945 of 1000 runs, because Grover\'s search is probabilistic. BASIQ checks every shot and reports a miss as −1; the C version checks the answer with your own function.</p>',
     '<p class="sub">Знайти елемент 5 серед восьми. Кожна програма нижче повна і була запущена: на симуляторі кожна знаходить 5 приблизно в 945 із 1000 запусків, бо пошук Гровера ймовірнісний. BASIQ перевіряє кожен запуск і повідомляє про промах як −1; версія на C перевіряє відповідь вашою власною функцією.</p>'),
    ('<span>a typical quantum SDK</span>', '<span>типовий квантовий SDK</span>'),
    ('<div class="lines"><b>11</b>lines, the oracle and the Grover operator from the SDK\'s library, plus an SDK to install</div>',
     '<div class="lines"><b>11</b>рядків, оракул і оператор Гровера з бібліотеки SDK, плюс сам SDK, який треба встановити</div>'),
    ('<div class="lines"><b>14</b>lines, plus a tool to run it</div>', '<div class="lines"><b>14</b>рядків, плюс інструмент для запуску</div>'),
    ('<div class="lines"><b>1</b>quantum line, runs in the browser</div>', '<div class="lines"><b>1</b>квантовий рядок, працює в браузері</div>'),
    ('<div class="lines"><b>1</b>quantum line, no gates</div>', '<div class="lines"><b>1</b>квантовий рядок, без гейтів</div>'),
    ('/* what we look for: plain C */', '/* що шукаємо: звичайна мова C */'),
    ('<span class="name">C with QNative</span>', '<span class="name">C з QNative</span>'),
    ('<th>C with QNative</th>', '<th>C з QNative</th>'),
    ('<tr><td>What you write</td><td>a circuit: the oracle from a Boolean expression, the Grover operator from the library</td><td>gates, oracle by hand</td><td>only the condition</td><td class="us">only the condition, in C</td></tr>',
     '<tr><td>Що ви пишете</td><td>схему: оракул із булевого виразу, оператор Гровера з бібліотеки</td><td>гейти, оракул вручну</td><td>лише умову</td><td class="us">лише умову, мовою C</td></tr>'),
    ('<tr><td>Look for 3 instead of 5</td><td>change the expression</td><td>change the oracle gates</td>',
     '<tr><td>Шукати 3 замість 5</td><td>змінити вираз</td><td>змінити гейти оракула</td>'),
    ('<tr><td>Search 256 items instead of 8</td><td>8 variables in the expression, 12 rounds</td><td>a new circuit, by hand</td><td><code>0 TO 7</code></td><td class="us">change <code>3</code> to <code>8</code></td></tr>',
     '<tr><td>Шукати серед 256 елементів замість 8</td><td>8 змінних у виразі, 12 раундів</td><td>нова схема вручну</td><td><code>0 TO 7</code></td><td class="us">змінити <code>3</code> на <code>8</code></td></tr>'),
    ('<tr><td>Number of rounds</td><td>you work it out</td><td>you work it out</td><td>the runtime chooses</td><td class="us">the runtime chooses</td></tr>',
     '<tr><td>Кількість раундів</td><td>обчислюєте ви</td><td>обчислюєте ви</td><td>обирає середовище виконання</td><td class="us">обирає середовище виконання</td></tr>'),
    ('<tr><td>No quantum computer at hand</td><td>needs the simulator package</td><td>needs a simulator</td><td>built-in simulator</td><td class="us">the same binary computes the answer classically</td></tr>',
     '<tr><td>Квантового комп’ютера під рукою немає</td><td>потрібен пакет симулятора</td><td>потрібен симулятор</td><td>вбудований симулятор</td><td class="us">той самий двійковий файл обчислює відповідь класично</td></tr>'),
    ('<tr><td>Answer checked</td><td>by you</td><td>by you</td><td>every shot, by the condition: a miss gives −1</td><td class="us">by your own function, automatically</td></tr>',
     '<tr><td>Перевірка відповіді</td><td>вами</td><td>вами</td><td>кожен запуск, за умовою: промах дає −1</td><td class="us">вашою власною функцією, автоматично</td></tr>'),
    ('<p class="note">The Python code follows the common Python SDKs; the library name is left out. The same search is <code>=QSEARCH("x = 5", 3)</code> in Excel and <code>qsearch(\'x = 5\', 3)</code> in SQL.</p>',
     '<p class="note">Код на Python наслідує поширені Python SDK; назву бібліотеки опущено. Той самий пошук — це <code>=QSEARCH("x = 5", 3)</code> в Excel і <code>qsearch(\'x = 5\', 3)</code> в SQL.</p>'),

    # two forms
    ('<div class="eyebrow">Two forms, one set</div>', '<div class="eyebrow">Дві форми, один набір</div>'),
    ('<h2>A language you write. An extension your CPU carries.</h2>', '<h2>Мова, якою ви пишете. Розширення, яке несе ваш процесор.</h2>'),
    ('<p class="sub">QISA is the instruction set. BASIQ, C, Excel and SQL are only ways to write it.</p>',
     '<p class="sub">QISA — це набір інструкцій. BASIQ, C, Excel і SQL — лише способи його записати.</p>'),
    ('<h3>As a language</h3>', '<h3>Як мова</h3>'),
    ('''<p style="color:var(--muted)">Write quantum commands as text: a line of BASIQ, a formula in a cell, a query.
          Nothing to compile, nothing to learn about the chip.</p>''',
     '''<p style="color:var(--muted)">Пишіть квантові команди як текст: рядок BASIQ, формулу в комірці, запит.
          Компілювати й вивчати чип не потрібно.</p>'''),
    ('<li>BASIQ: a quantum BASIC for learning, in the browser or as one file</li>',
     '<li>BASIQ: квантовий BASIC для навчання, у браузері або одним файлом</li>'),
    ('<li>Functions with the same names in spreadsheets, SQL, JavaScript, Python, C#, Java, Rust, Go</li>',
     '<li>Функції з тими самими назвами в електронних таблицях, SQL, JavaScript, Python, C#, Java, Rust, Go</li>'),
    ('<li>Circuits as plain text: <code>h 0; cx 0 1</code></li>', '<li>Схеми звичайним текстом: <code>h 0; cx 0 1</code></li>'),
    ('<h3>As an ISA extension</h3>', '<h3>Як розширення ISA</h3>'),
    ('''<p style="color:var(--muted)">A QISA instruction is a 32-byte packet inside an ordinary AArch64 or x86-64 program.
          One binary, built with your usual compiler.</p>''',
     '''<p style="color:var(--muted)">Інструкція QISA — це 32-байтовий пакет усередині звичайної програми для AArch64 або x86-64.
          Один двійковий файл, зібраний вашим звичним компілятором.</p>'''),
    ('<li>On a plain CPU the packet is skipped and the program computes the answer classically</li>',
     '<li>На звичайному процесорі пакет пропускається, і програма обчислює відповідь класично</li>'),
    ('<li>Under a QISA runtime the same packet runs on a simulator or a quantum computer</li>',
     '<li>Під середовищем виконання QISA той самий пакет працює на симуляторі або квантовому комп’ютері</li>'),
    ('<li>Every answer is checked by the program\'s own code</li>', '<li>Кожну відповідь перевіряє власний код програми</li>'),
    ('; a plain CPU jumps over the packet', '; звичайний процесор перестрибує пакет'),
    ('; QSEARCH, for a QISA runtime', '; QSEARCH, для середовища QISA'),

    # instructions
    ('<h2>Everything a quantum program needs, in 25 instructions</h2>', '<h2>Усе, що потрібно квантовій програмі, у 25 інструкціях</h2>'),
    ('<p class="sub">An open specification (Apache-2.0) with headers, a conformance program, a minimal runtime and examples.</p>',
     '<p class="sub">Відкрита специфікація (Apache-2.0) із заголовками, програмою перевірки відповідності, мінімальним середовищем виконання і прикладами.</p>'),
    ('<span>quantum instructions</span>', '<span>квантових інструкцій</span>'),
    ('<span>binary for CPU and quantum runtime</span>', '<span>двійковий файл для процесора і квантового середовища</span>'),
    ('<span>languages and platforms</span>', '<span>мов і платформ</span>'),
    ('<h3>Search and oracles</h3><p>Give an ordinary function, get the answer.</p>',
     '<h3>Пошук і оракули</h3><p>Дайте звичайну функцію, отримайте відповідь.</p>'),
    ('<h3>Variational</h3><p>Energies and gradients for VQE and QAOA.</p>',
     '<h3>Варіаційні</h3><p>Енергії та градієнти для VQE і QAOA.</p>'),
    ('<h3>Time evolution</h3><p>Closed and open quantum systems, with error bounds.</p>',
     '<h3>Еволюція в часі</h3><p>Замкнені й відкриті квантові системи, з оцінками похибки.</p>'),
    ('<h3>Circuits</h3><p>When you do want gates: 1.6 adds parameters, blocks, controlled and inverse blocks.</p>',
     '<h3>Схеми</h3><p>Коли гейти таки потрібні: 1.6 додає параметри, блоки, керовані та обернені блоки.</p>'),
    ('<h3>Jobs</h3><p>Send work to a busy machine and carry on.</p>',
     '<h3>Завдання</h3><p>Надішліть роботу на зайняту машину і працюйте далі.</p>'),
    ('<h3>Discovery</h3><p>Ask what quantum hardware is there, if any.</p>',
     '<h3>Виявлення</h3><p>Дізнайтеся, яке квантове обладнання доступне.</p>'),

    # where it runs
    ('<div class="eyebrow">Platforms</div>', '<div class="eyebrow">Платформи</div>'),
    ('<h2>Where it runs</h2>', '<h2>Де це працює</h2>'),
    ('<p class="sub">One core, the same instruction set, the same answers. On a simulator everywhere; on real quantum computers through the native libraries.</p>',
     '<p class="sub">Одне ядро, той самий набір інструкцій, ті самі відповіді. На симуляторі всюди; на справжніх квантових комп’ютерах через нативні бібліотеки.</p>'),
    ('<tr><th>Platform</th><th>How you write QISA</th></tr>', '<tr><th>Платформа</th><th>Як ви пишете QISA</th></tr>'),
    ('<small>C and C++, AArch64 and x86-64</small></td><td>QISA instructions in C, one binary</td>',
     '<small>C і C++, AArch64 і x86-64</small></td><td>Інструкції QISA у C, один двійковий файл</td>'),
    ('<tr><td>Spreadsheets<small>Excel desktop and web add-in</small></td><td>Formulas:',
     '<tr><td>Електронні таблиці<small>Excel для комп’ютера і веб-надбудова</small></td><td>Формули:'),
    ('<tr><td>Databases<small>PostgreSQL, DuckDB</small></td><td>SQL functions</td></tr>',
     '<tr><td>Бази даних<small>PostgreSQL, DuckDB</small></td><td>Функції SQL</td></tr>'),
    ('<tr><td>BASIQ<small>browser and command line</small></td><td>Quantum BASIC</td></tr>',
     '<tr><td>BASIQ<small>браузер і командний рядок</small></td><td>Квантовий BASIC</td></tr>'),
    ('<small>packages</small>', '<small>пакети</small>'),
    ('<tr><td>Browser and Node.js<small>WebAssembly</small>', '<tr><td>Браузер і Node.js<small>WebAssembly</small>'),
    ('<tr><td>Microcontrollers and a pocket device<small>Flipper Zero, ESP32, STM32, Arduino</small></td><td>Circuits on the device</td></tr>',
     '<tr><td>Мікроконтролери та кишеньковий пристрій<small>Flipper Zero, ESP32, STM32, Arduino</small></td><td>Схеми на пристрої</td></tr>'),
    ('<tr><td>Phones<small>', '<tr><td>Телефони<small>'),
    ('<tr><td>Game engines<small>', '<tr><td>Ігрові рушії<small>'),
    ('<tr><td>Science and engineering<small>MATLAB, CFD codes</small>', '<tr><td>Наука та інженерія<small>MATLAB, CFD-коди</small>'),
    ('<td>The same functions</td>', '<td>Ті самі функції</td>'),

    # call to action
    ('<h2>Start with one command</h2>', '<h2>Почніть з однієї команди</h2>'),
    ('>Nothing to install: write BASIQ or call the functions in your browser. Free to try.</p>',
     '>Нічого встановлювати: пишіть на BASIQ або викликайте функції у браузері. Спробувати можна безкоштовно.</p>'),
    ('>Open BASIQ in the browser</a>', '>Відкрити BASIQ у браузері</a>'),
    ('>Read the QISA specification</a>', '>Читати специфікацію QISA</a>'),
]

# the legal pages: header text, plus a note that the English text is the binding one
LEGAL_NOTE = ('<p class="legal__updated">Переклад для зручності. Юридичну силу має <a href="/{0}">англійська версія</a>.</p>')

PRIVACY = [
    ('<title>Privacy Policy — QNative</title>', '<title>Політика конфіденційності — QNative</title>'),
    ('content="How qnative.site processes personal data."', 'content="Як qnative.site обробляє персональні дані."'),
    ('<h1>Privacy Policy</h1>\n  <p class="legal__updated">Last updated: 12 December 2026</p>',
     '<h1>Політика конфіденційності</h1>\n  <p class="legal__updated">Останнє оновлення: 12 грудня 2026 року</p>\n  ' + LEGAL_NOTE.format('privacy.html')),
    ('''<p>This policy explains what personal data is processed when you visit <strong>qnative.site</strong>,
  why, and what rights you have. It applies to this website only. Our other websites, such as
  quantum.quantag-it.com, have their own privacy policies.</p>''',
     '''<p>Ця політика пояснює, які персональні дані обробляються, коли ви відвідуєте <strong>qnative.site</strong>,
  навіщо і які права ви маєте. Вона стосується лише цього сайту. Наші інші сайти, наприклад
  quantum.quantag-it.com, мають власні політики конфіденційності.</p>'''),
    ('<h2>1. Controller</h2>', '<h2>1. Контролер даних</h2>'),
    ('81671 München, Germany</p>', '81671 München, Німеччина</p>'),
    ('<p>Represented by: Sergii Salata<br>', '<p>Представник: Sergii Salata<br>'),
    ('Phone: +49 151 12635169</p>', 'Телефон: +49 151 12635169</p>'),
    ('<h2>2. Summary</h2>', '<h2>2. Коротко</h2>'),
    ('<li>No cookies are set and no analytics run unless you click <em>Accept</em> in the cookie banner.</li>',
     '<li>Cookies встановлюються, а аналітика працює лише після того, як ви натиснете <em>Прийняти</em> у банері cookies.</li>'),
    ('<li>Fonts and all other files of this site are served from our own server. No request is sent to Google Fonts or other font services.</li>',
     '<li>Шрифти та всі інші файли сайту надходять з нашого власного сервера. Запити до Google Fonts чи інших сервісів шрифтів не надсилаються.</li>'),
    ('<li>The contact form sends nothing by itself: it opens your own email app with the message ready, and you decide whether to send it.</li>',
     '<li>Контактна форма сама нічого не надсилає: вона відкриває вашу поштову програму з готовим листом, і ви вирішуєте, чи надсилати його.</li>'),
    ('<li>You can change your cookie choice at any time with <a href="#" data-cookie-settings>Cookie settings</a> at the bottom of every page.</li>',
     '<li>Ви можете будь-коли змінити свій вибір щодо cookies за посиланням <a href="#" data-cookie-settings>Налаштування cookies</a> внизу кожної сторінки.</li>'),
    ('<h2>3. Hosting and server log files</h2>', '<h2>3. Хостинг і журнали сервера</h2>'),
    ('''<p>This website is hosted on a server operated by us. When you open a page, the web server automatically records
  technical information that your browser sends: IP address, date and time of the request, the page or file requested,
  the referring page, HTTP status code, amount of data transferred, and the browser and operating system (user agent).</p>''',
     '''<p>Сайт розміщено на сервері, яким керуємо ми. Коли ви відкриваєте сторінку, вебсервер автоматично записує
  технічну інформацію, яку надсилає ваш браузер: IP-адресу, дату й час запиту, запитану сторінку чи файл,
  сторінку, з якої ви перейшли, код стану HTTP, обсяг переданих даних, а також браузер і операційну систему (user agent).</p>'''),
    ('''<p>We use this information only to deliver the website, keep it secure and find errors. The legal basis is
  Art. 6(1)(f) GDPR; our legitimate interest is the secure and reliable operation of the website.
  The log files are deleted automatically after 14 days at the latest, unless a specific security incident requires
  keeping them longer.</p>''',
     '''<p>Ми використовуємо цю інформацію лише для того, щоб показувати сайт, захищати його і знаходити помилки. Правова підстава —
  ст. 6(1)(f) GDPR; наш законний інтерес — безпечна та надійна робота сайту.
  Журнали автоматично видаляються щонайпізніше через 14 днів, якщо конкретний інцидент безпеки не вимагає
  зберігати їх довше.</p>'''),
    ('<p>All connections to this site are encrypted with TLS (HTTPS).</p>', '<p>Усі з’єднання з цим сайтом зашифровані за допомогою TLS (HTTPS).</p>'),
    ('<h2>4. Data stored in your browser</h2>', '<h2>4. Дані, що зберігаються у вашому браузері</h2>'),
    ('<p>Without your consent this site stores only two small entries in your browser\'s local storage, which are not sent to us or to anyone else:</p>',
     '<p>Без вашої згоди сайт зберігає лише два невеликі записи в локальному сховищі браузера; вони не надсилаються ні нам, ні комусь іншому:</p>'),
    ('<li><code>qnative-theme</code> remembers whether you chose the light or the dark theme;</li>',
     '<li><code>qnative-theme</code> запам’ятовує, яку тему ви обрали, світлу чи темну;</li>'),
    ('<li><code>qnative-consent</code> remembers whether you accepted or declined analytics, so the banner is not shown again.</li>',
     '<li><code>qnative-consent</code> запам’ятовує, чи прийняли ви аналітику, чи відхилили її, щоб банер більше не з’являвся.</li>'),
    ('''<p>Both are necessary to provide the function you asked for (§ 25(2) no. 2 TDDDG; Art. 6(1)(f) GDPR).
  You can delete them at any time in your browser settings.</p>''',
     '''<p>Обидва записи необхідні для функції, яку ви обрали (§ 25(2) п. 2 TDDDG; ст. 6(1)(f) GDPR).
  Ви можете будь-коли видалити їх у налаштуваннях браузера.</p>'''),
    ('<h2>5. Google Analytics (only with your consent)</h2>', '<h2>5. Google Analytics (лише з вашої згоди)</h2>'),
    ('''<p>If you click <em>Accept</em> in the cookie banner, this site uses Google Analytics 4, a web analytics service of
  Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Ireland ("Google"). Before you accept,
  the Google Analytics script is not loaded at all.</p>''',
     '''<p>Якщо ви натиснете <em>Прийняти</em> у банері cookies, сайт використовує Google Analytics 4, сервіс вебаналітики
  Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Ireland («Google»). До вашої згоди
  скрипт Google Analytics взагалі не завантажується.</p>'''),
    ('''<p>Google Analytics sets cookies (<code>_ga</code> and <code>_ga_&lt;ID&gt;</code>, stored for up to 2 years) and collects
  information about how you use the site: pages viewed, time spent, how you arrived, device and browser type, screen size
  and approximate location (country or city) derived from your IP address. Google Analytics 4 does not store full IP
  addresses. We use these statistics only to understand how the site is used and to improve it.</p>''',
     '''<p>Google Analytics встановлює cookies (<code>_ga</code> і <code>_ga_&lt;ID&gt;</code>, зберігаються до 2 років) і збирає
  інформацію про те, як ви користуєтеся сайтом: переглянуті сторінки, витрачений час, звідки ви прийшли, тип пристрою і браузера, розмір екрана
  та приблизне місцеперебування (країна або місто), визначене за вашою IP-адресою. Google Analytics 4 не зберігає повні IP-адреси.
  Ми використовуємо цю статистику лише для того, щоб розуміти, як використовується сайт, і покращувати його.</p>'''),
    ('''<p>The legal basis is your consent (Art. 6(1)(a) GDPR and § 25(1) TDDDG). Google processes the data on our behalf
  under a data processing agreement. Data may be transferred to Google LLC in the USA; Google LLC is certified under
  the EU-U.S. Data Privacy Framework, and Google's Standard Contractual Clauses apply in addition.
  Analytics data is kept in Google Analytics for at most 14 months and then deleted automatically.</p>''',
     '''<p>Правова підстава — ваша згода (ст. 6(1)(a) GDPR і § 25(1) TDDDG). Google обробляє дані від нашого імені
  за договором про обробку даних. Дані можуть передаватися до Google LLC у США; Google LLC сертифікована за
  EU-U.S. Data Privacy Framework, і додатково застосовуються Стандартні договірні положення Google.
  Дані аналітики зберігаються в Google Analytics щонайбільше 14 місяців, після чого автоматично видаляються.</p>'''),
    ('''<p><strong>Withdrawing consent:</strong> click <a href="#" data-cookie-settings>Cookie settings</a> and choose
  <em>Decline</em>. Google Analytics then stops and its cookies are removed. Withdrawal does not affect processing carried
  out before it. More information: Google's privacy policy at policies.google.com/privacy.</p>''',
     '''<p><strong>Відкликання згоди:</strong> натисніть <a href="#" data-cookie-settings>Налаштування cookies</a> і оберіть
  <em>Відхилити</em>. Після цього Google Analytics зупиняється, а його cookies видаляються. Відкликання не впливає на обробку,
  здійснену до нього. Докладніше: політика конфіденційності Google на policies.google.com/privacy.</p>'''),
    ('<h2>6. Contact form and email</h2>', '<h2>6. Контактна форма та email</h2>'),
    ('''<p>The contact form does not transmit any data. When you press Submit, it opens your own email app with a prepared email to us
  containing your name, email address and message. Only if you send that email do we receive these data, as described below.</p>''',
     '''<p>Контактна форма не передає жодних даних. Коли ви натискаєте «Надіслати», вона відкриває вашу поштову програму з підготовленим листом до нас,
  що містить ваше ім’я, адресу email і повідомлення. Ми отримуємо ці дані, лише якщо ви надішлете цей лист, як описано нижче.</p>'''),
    ('<p>If you write to us by email, we process your name, email address and the content of your message to answer your request.</p>',
     '<p>Якщо ви пишете нам email, ми обробляємо ваше ім’я, адресу email і зміст повідомлення, щоб відповісти на ваш запит.</p>'),
    ('''<p>The legal basis is Art. 6(1)(b) GDPR where your request concerns a contract or steps before one, and otherwise
  Art. 6(1)(f) GDPR (our legitimate interest in answering enquiries). We delete the data once your request has been
  dealt with, unless statutory retention periods require us to keep it longer.</p>''',
     '''<p>Правова підстава — ст. 6(1)(b) GDPR, якщо ваш запит стосується договору чи кроків до його укладення, а в інших випадках
  ст. 6(1)(f) GDPR (наш законний інтерес відповідати на запити). Ми видаляємо дані після того, як ваш запит
  опрацьовано, якщо встановлені законом строки зберігання не вимагають зберігати їх довше.</p>'''),
    ('<h2>7. Links to other websites</h2>', '<h2>7. Посилання на інші сайти</h2>'),
    ('''<p>This site links to the QNative documentation at docs.qnative.site, to QNative Learn, Edu and Lab (learn.qnative.site,
  edu.qnative.site, lab.qnative.site; all served by GitHub Pages), to downloads on
  github.com (GitHub Pages and github.com are operated by GitHub, Inc.) and to Quantag Studio. These are separate websites; when you follow a link, the privacy policy of that website applies.</p>''',
     '''<p>Цей сайт містить посилання на документацію QNative на docs.qnative.site, на QNative Learn, Edu і Lab (learn.qnative.site,
  edu.qnative.site, lab.qnative.site; усі розміщені на GitHub Pages), на завантаження на
  github.com (GitHub Pages і github.com належать GitHub, Inc.) і на Quantag Studio. Це окремі сайти; коли ви переходите за посиланням, діє політика конфіденційності того сайту.</p>'''),
    ('<h2>8. Your rights</h2>', '<h2>8. Ваші права</h2>'),
    ('<p>Under the GDPR you have the right to:</p>', '<p>Відповідно до GDPR ви маєте право:</p>'),
    ('<li>access the personal data we hold about you (Art. 15);</li>', '<li>отримати доступ до персональних даних, які ми про вас зберігаємо (ст. 15);</li>'),
    ('<li>have incorrect data corrected (Art. 16);</li>', '<li>вимагати виправлення неправильних даних (ст. 16);</li>'),
    ('<li>have your data erased (Art. 17) or its processing restricted (Art. 18);</li>', '<li>вимагати видалення даних (ст. 17) або обмеження їх обробки (ст. 18);</li>'),
    ('<li>receive your data in a portable format (Art. 20);</li>', '<li>отримати свої дані у переносному форматі (ст. 20);</li>'),
    ('<li>object to processing based on Art. 6(1)(f) GDPR, on grounds relating to your particular situation (Art. 21);</li>',
     '<li>заперечити проти обробки на підставі ст. 6(1)(f) GDPR з причин, пов’язаних з вашою особливою ситуацією (ст. 21);</li>'),
    ('<li>withdraw your consent at any time with effect for the future (Art. 7(3)).</li>', '<li>будь-коли відкликати свою згоду з дією на майбутнє (ст. 7(3)).</li>'),
    ('<p>To exercise these rights, contact us at <a href="mailto:info@quantag-it.com">info@quantag-it.com</a>.</p>',
     '<p>Щоб скористатися цими правами, напишіть нам на <a href="mailto:info@quantag-it.com">info@quantag-it.com</a>.</p>'),
    ('''<p>You also have the right to lodge a complaint with a data protection supervisory authority. The authority responsible
  for us is the Bayerisches Landesamt für Datenschutzaufsicht (BayLDA), Promenade 18, 91522 Ansbach, Germany.</p>''',
     '''<p>Ви також маєте право подати скаргу до наглядового органу із захисту даних. Відповідальним
  за нас органом є Bayerisches Landesamt für Datenschutzaufsicht (BayLDA), Promenade 18, 91522 Ansbach, Німеччина.</p>'''),
    ('<h2>9. Changes</h2>', '<h2>9. Зміни</h2>'),
    ('<p>We update this policy when the website or the law changes. The current version is always available on this page.</p>',
     '<p>Ми оновлюємо цю політику, коли змінюється сайт або законодавство. Актуальна версія завжди доступна на цій сторінці.</p>'),
]

LEGAL = [
    ('<title>Legal Notice — QNative</title>', '<title>Правова інформація — QNative</title>'),
    ('content="Legal notice (Impressum) for qnative.site."', 'content="Правова інформація (Impressum) для qnative.site."'),
    ('<h1>Legal Notice</h1>\n  <p class="legal__updated">Information pursuant to § 5 DDG</p>',
     '<h1>Правова інформація</h1>\n  <p class="legal__updated">Інформація відповідно до § 5 DDG</p>\n  ' + LEGAL_NOTE.format('legal-notice.html')),
    ('<p>Represented by: Sergii Salata<br>', '<p>Представник: Sergii Salata<br>'),
    ('Phone: +49 151 12635169</p>', 'Телефон: +49 151 12635169</p>'),
    ('<h2>Commercial register</h2>', '<h2>Торговий реєстр</h2>'),
    ('<p>Registration court: Amtsgericht München<br>\n  Register number: HRB 213949</p>',
     '<p>Реєстраційний суд: Amtsgericht München<br>\n  Реєстраційний номер: HRB 213949</p>'),
    ('<h2>VAT ID</h2>', '<h2>Номер платника ПДВ</h2>'),
    ('<p>VAT identification number pursuant to § 27a UStG: DE296898374</p>',
     '<p>Ідентифікаційний номер платника ПДВ відповідно до § 27a UStG: DE296898374</p>'),
    ('<h2>Responsible for the content</h2>', '<h2>Відповідальний за зміст</h2>'),
    ('<p>Responsible for the content pursuant to § 18(2) MStV:<br>\n  Sergii Salata, Mühldorfstrasse 8, 81671 München, Germany</p>',
     '<p>Відповідальний за зміст відповідно до § 18(2) MStV:<br>\n  Sergii Salata, Mühldorfstrasse 8, 81671 München, Німеччина</p>'),
    ('81671 München, Germany</p>', '81671 München, Німеччина</p>'),
    ('<h2>Consumer dispute resolution</h2>', '<h2>Вирішення спорів зі споживачами</h2>'),
    ('<p>We are not willing or obliged to take part in dispute resolution proceedings before a consumer arbitration board.</p>',
     '<p>Ми не бажаємо і не зобов’язані брати участь у процедурах вирішення спорів перед споживчою арбітражною комісією.</p>'),
    ('<h2>Liability for content and links</h2>', '<h2>Відповідальність за зміст і посилання</h2>'),
    ('''<p>We create the content of this website with care, but we cannot guarantee that it is complete, correct and up to date.
  This website links to external websites whose content we do not control; the respective provider is responsible
  for that content. If we become aware of any infringement, we will remove the link promptly.</p>''',
     '''<p>Ми ретельно готуємо зміст цього сайту, але не можемо гарантувати, що він повний, правильний і актуальний.
  Сайт містить посилання на зовнішні сайти, зміст яких ми не контролюємо; за цей зміст відповідає
  відповідний постачальник. Якщо ми дізнаємося про будь-яке порушення, ми негайно видалимо посилання.</p>'''),
    ('<h2>Fonts</h2>', '<h2>Шрифти</h2>'),
    ('<p>The fonts used on this site, Inter and JetBrains Mono, are licensed under the SIL Open Font License 1.1.</p>',
     '<p>Шрифти цього сайту, Inter і JetBrains Mono, поширюються за ліцензією SIL Open Font License 1.1.</p>'),
]

PAGES = {'index.html': INDEX, 'qisa.html': QISA, 'privacy.html': PRIVACY, 'legal-notice.html': LEGAL}

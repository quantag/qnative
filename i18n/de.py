# German text for qnative.site. Each entry is (English text exactly as on the page, German text).
# COMMON is applied to every page after the page's own list; longer strings come first.

COMMON = [
    # header and footer
    ('>Home</a>', '>Start</a>'),
    ('>Docs</a>', '>Doku</a>'),
    ('>Download</a>', '>Download</a>'),
    ('>QISA specification</a>', '>QISA-Spezifikation</a>'),
    ('>QISA on GitHub</a>', '>QISA auf GitHub</a>'),
    ('>Privacy Policy</a>', '>Datenschutzerklärung</a>'),
    ('>Legal Notice</a>', '>Impressum</a>'),
    ('>Contact</a>', '>Kontakt</a>'),
    ('>Cookie settings</a>', '>Cookie-Einstellungen</a>'),
    ('aria-label="Menu"', 'aria-label="Menü"'),
    ('aria-label="Main"', 'aria-label="Hauptmenü"'),
    ('aria-label="Switch theme" title="Switch theme"', 'aria-label="Design wechseln" title="Design wechseln"'),
]

# the diagram "Commands, not gates" is on the home page and on qisa.html
DIAGRAM = [
    ('aria-label="Classic: each algorithm is its own circuit, built in a quantum SDK and compiled for the QPU. QNative: algorithms call a few QISA commands, and the runtime turns each command into gates."',
     'aria-label="Klassisch: Jeder Algorithmus ist ein eigener Schaltkreis, in einem Quanten-SDK gebaut und für die QPU kompiliert. QNative: Algorithmen rufen wenige QISA-Befehle auf, und die Laufzeitumgebung macht aus jedem Befehl Gatter."'),
    ('letter-spacing="3">CLASSIC</text>', 'letter-spacing="3">KLASSISCH</text>'),
    ('>Each algorithm is its own circuit, built in a quantum SDK for the QPU</text>',
     '>Jeder Algorithmus ist ein eigener Schaltkreis, in einem Quanten-SDK für die QPU gebaut</text>'),
    ('>Algorithm</text>', '>Algorithmus</text>'),
    ('>built as a circuit</text>', '>als Schaltkreis gebaut</text>'),
    ('>gates</text>', '>Gatter</text>'),
    ('>Algorithms call a small set of QISA commands; the runtime turns each command into gates</text>',
     '>Algorithmen rufen wenige QISA-Befehle auf; die Laufzeitumgebung macht aus jedem Befehl Gatter</text>'),
    ('>Algorithms</text>', '>Algorithmen</text>'),
    ('>Search</text>', '>Suche</text>'),
    ('>Factoring</text>', '>Faktorisierung</text>'),
    ('>Optimization</text>', '>Optimierung</text>'),
    ('>Counting</text>', '>Zählen</text>'),
    ('>Simulation</text>', '>Simulation</text>'),
    ('>QISA commands</text>', '>QISA-Befehle</text>'),
    ('<div class="eyebrow">Commands, not gates</div>', '<div class="eyebrow">Befehle statt Gatter</div>'),
    ('<h2>Algorithms talk to the quantum computer through a few commands</h2>',
     '<h2>Algorithmen sprechen über wenige Befehle mit dem Quantencomputer</h2>'),
    ('<p class="sub">The usual way, every algorithm is its own circuit, built with a quantum SDK and compiled for the processor. With QNative an algorithm calls a small set of QISA commands, and the runtime turns each command into the gates of the machine it runs on.</p>',
     '<p class="sub">Üblicherweise ist jeder Algorithmus ein eigener Schaltkreis, mit einem Quanten-SDK gebaut und für den Prozessor kompiliert. Mit QNative ruft ein Algorithmus wenige QISA-Befehle auf, und die Laufzeitumgebung macht aus jedem Befehl die Gatter der Maschine, auf der er läuft.</p>'),
]

META = [
    ('content="QNative puts one layer between your algorithm and the hardware: QISA, an open set of 25 quantum instructions. Write them in BASIQ, C, Excel, SQL or JavaScript. The same program runs on a simulator, on real quantum computers and on any ordinary CPU."',
     'content="QNative legt eine Schicht zwischen Ihren Algorithmus und die Hardware: QISA, einen offenen Satz von 25 Quanteninstruktionen. Schreiben Sie sie in BASIQ, C, Excel, SQL oder JavaScript. Dasselbe Programm läuft auf einem Simulator, auf echten Quantencomputern und auf jeder gewöhnlichen CPU."'),
    ('content="QISA: 25 quantum instructions that ordinary programs call directly. Write them in the language you already use; run on a simulator, on real quantum computers or on any CPU."',
     'content="QISA: 25 Quanteninstruktionen, die gewöhnliche Programme direkt aufrufen. Schreiben Sie sie in der Sprache, die Sie schon nutzen; ausführen auf einem Simulator, auf echten Quantencomputern oder auf jeder CPU."'),
    ('<meta name="keywords" content="QNative, QISA, quantum instruction set,',
     '<meta name="keywords" content="QNative, QISA, Quantencomputing, Quantenprogrammierung, Quantencomputer, Quanten-Befehlssatz, quantum instruction set,'),
]

INDEX = META + DIAGRAM + [
    ('<title>QNative — the simplest way to program quantum computers</title>',
     '<title>QNative — der einfachste Weg, Quantencomputer zu programmieren</title>'),
    ('content="QNative — the simplest way to program quantum computers"',
     'content="QNative — der einfachste Weg, Quantencomputer zu programmieren"'),
    ('<div class="tag">QISA · open specification</div>', '<div class="tag">QISA · offene Spezifikation</div>'),
    ('<h1>The simplest way to <em>program quantum computers</em></h1>',
     '<h1>Der einfachste Weg, <em>Quantencomputer zu programmieren</em></h1>'),
    ('>A small command set: QISA</p>', '>Ein kleiner Befehlssatz: QISA</p>'),
    ('''<p class="lead">Direct integration into classic software, on many platforms. Instead of a circuit built for one machine, a few dozen commands
        that say what you want: search, find the minimum, count, find a period, evolve in time, run a circuit. The same commands work in three ways.</p>''',
     '''<p class="lead">Direkte Integration in klassische Software, auf vielen Plattformen. Statt eines Schaltkreises für eine einzige Maschine ein paar Dutzend Befehle,
        die sagen, was Sie wollen: suchen, das Minimum finden, zählen, eine Periode finden, in der Zeit entwickeln, einen Schaltkreis ausführen. Dieselben Befehle funktionieren auf drei Arten.</p>'''),
    ('>Try it in the browser</a>', '>Im Browser ausprobieren</a>'),
    ('>Fundamentals</a>', '>Grundlagen</a>'),
    ('>How it compares</a>', '>Im Vergleich</a>'),
    ('aria-label="The QNative stack, from hardware up"', 'aria-label="Der QNative-Stack, von der Hardware aufwärts"'),
    ('<span class="lb">Applications</span><div class="row"><i>search</i><i>optimization</i><i>chemistry</i><i>physics</i><i>learning</i></div>',
     '<span class="lb">Anwendungen</span><div class="row"><i>Suche</i><i>Optimierung</i><i>Chemie</i><i>Physik</i><i>Lernen</i></div>'),
    ('<span class="lb">Languages and platforms</span>', '<span class="lb">Sprachen und Plattformen</span>'),
    ('<i>microcontrollers</i>', '<i>Mikrocontroller</i>'),
    ('<span class="lb">QNative runtime</span><div class="row"><i class="w q">library · simulator · compiler to the chip\'s gates</i>',
     '<span class="lb">QNative-Laufzeitumgebung</span><div class="row"><i class="w q">Bibliothek · Simulator · Compiler in die Gatter des Chips</i>'),
    ('<span class="lb">Instruction sets</span>', '<span class="lb">Befehlssätze</span>'),
    ('<span class="lb">Hardware</span>', '<span class="lb">Hardware</span>'),

    # three forms
    ('<h3>Extends the CPU instruction set</h3>', '<h3>Erweitert den Befehlssatz der CPU</h3>'),
    ('''<p>Quantum instructions inside ordinary programs. Build once with your usual compiler. On a plain CPU the
          program computes the answer classically; under a QNative runtime the same binary runs on a simulator or a quantum computer.</p>''',
     '''<p>Quanteninstruktionen in gewöhnlichen Programmen. Einmal mit Ihrem gewohnten Compiler bauen. Auf einer normalen CPU
          berechnet das Programm die Antwort klassisch; unter einer QNative-Laufzeitumgebung läuft dieselbe Binärdatei auf einem Simulator oder einem Quantencomputer.</p>'''),
    ('/* one instruction: QSEARCH */', '/* eine Instruktion: QSEARCH */'),
    ('>More about the extension →</a>', '>Mehr über die Erweiterung →</a>'),
    ('<h3>A library, ported everywhere</h3>', '<h3>Eine Bibliothek, überall portiert</h3>'),
    ('''<p>The same commands as functions with the same names in spreadsheets, SQL databases, Python, JavaScript, C#, Java, Rust, Go,
          on phones, in game engines and on microcontrollers.</p>''',
     '''<p>Dieselben Befehle als Funktionen mit denselben Namen in Tabellenkalkulationen, SQL-Datenbanken, Python, JavaScript, C#, Java, Rust, Go,
          auf Smartphones, in Game-Engines und auf Mikrocontrollern.</p>'''),
    ('>Docs for your platform →</a>', '>Doku für Ihre Plattform →</a>'),
    ('<h3>A language: BASIQ</h3>', '<h3>Eine Sprache: BASIQ</h3>'),
    ('''<p>Quantum BASIC. Write the commands as a short program and run it in the browser, on the command line or on a quantum computer.
          Made for learning.</p>''',
     '''<p>Quanten-BASIC. Schreiben Sie die Befehle als kurzes Programm und führen Sie es im Browser, auf der Kommandozeile oder auf einem Quantencomputer aus.
          Gemacht zum Lernen.</p>'''),
    ('>Open BASIQ →</a>', '>BASIQ öffnen →</a>'),

    # docs per platform
    ('<h2>Start on your platform</h2>', '<h2>Starten Sie auf Ihrer Plattform</h2>'),
    ('<p class="sub">Each platform has its own page in the documentation: how to install, the functions, examples.</p>',
     '<p class="sub">Jede Plattform hat ihre eigene Seite in der Dokumentation: Installation, Funktionen, Beispiele.</p>'),
    ('<h3>Spreadsheets and databases</h3>', '<h3>Tabellen und Datenbanken</h3>'),
    ('<h3>Languages</h3>', '<h3>Sprachen</h3>'),
    ('>QISA in C</a>', '>QISA in C</a>'),
    ('<h3>Devices</h3>', '<h3>Geräte</h3>'),
    ('<h3>Phones and games</h3>', '<h3>Smartphones und Spiele</h3>'),
    ('<h3>Science and computers</h3>', '<h3>Wissenschaft und Rechner</h3>'),
    ('>Scientific tools</a>', '>Wissenschaftliche Werkzeuge</a>'),
    ('>HPC clusters</a>', '>HPC-Cluster</a>'),

    # under the hood
    ('<h2>Under the hood</h2>', '<h2>Unter der Haube</h2>'),
    ('<p class="sub">The details live on their own page.</p>', '<p class="sub">Die Details stehen auf einer eigenen Seite.</p>'),
    ('>Fundamentals: from quantum physics to QISA</a>', '>Grundlagen: von der Quantenphysik zu QISA</a>'),
    ('>One algorithm, six ways</a>', '>Ein Algorithmus, sechs Wege</a>'),
    ('>Compared with other ways to write it</a>', '>Im Vergleich mit anderen Schreibweisen</a>'),
    ('>All 25 instructions</a>', '>Alle 25 Instruktionen</a>'),
    ('>Where it runs</a>', '>Wo es läuft</a>'),
    ('>QISA specification</a>', '>QISA-Spezifikation</a>'),

    # contact
    ('<h2 class="contact-us__content__title">Get in Touch</h2>', '<h2 class="contact-us__content__title">Kontakt aufnehmen</h2>'),
    ('<p class="contact-us__content__text">Questions about QNative, integrations or a runtime for your hardware? Please fill in the contact form.</p>',
     '<p class="contact-us__content__text">Fragen zu QNative, zu Integrationen oder zu einer Laufzeitumgebung für Ihre Hardware? Bitte füllen Sie das Kontaktformular aus.</p>'),
    ('<label for="firstName">First Name</label>', '<label for="firstName">Vorname</label>'),
    ('placeholder="Type name here..."', 'placeholder="Ihr Vorname..."'),
    ('<label for="lastName">Last Name</label>', '<label for="lastName">Nachname</label>'),
    ('placeholder="Type surname here..."', 'placeholder="Ihr Nachname..."'),
    ('placeholder="Type email here..."', 'placeholder="Ihre E-Mail..."'),
    ('<label for="message">Message</label>', '<label for="message">Nachricht</label>'),
    ('placeholder="Type message here..."', 'placeholder="Ihre Nachricht..."'),
    ('type="submit">Submit</button>', 'type="submit">Senden</button>'),
]

QISA = META + DIAGRAM + [
    ('<title>QISA in detail — QNative</title>', '<title>QISA im Detail — QNative</title>'),
    ('content="QISA in detail — QNative"', 'content="QISA im Detail — QNative"'),
    ('<h1 style="font-size:44px">QISA in detail</h1>', '<h1 style="font-size:44px">QISA im Detail</h1>'),
    ('<p class="lead">The same commands in six places, side by side with the usual way of writing them, the full instruction set and where it runs.</p>',
     '<p class="lead">Dieselben Befehle an sechs Orten, neben der üblichen Schreibweise, der vollständige Befehlssatz und wo er läuft.</p>'),

    # the idea
    ('<div class="eyebrow">The idea</div>', '<div class="eyebrow">Die Idee</div>'),
    ('<h2>Not a pile of gates. A small set of commands.</h2>', '<h2>Kein Haufen Gatter. Ein kleiner Satz Befehle.</h2>'),
    ('''<p class="sub">A quantum program is usually a circuit, built in an SDK and compiled for one machine. QISA gives you a few dozen
      commands that say what you want: search, find the minimum, count, find a period, evolve in time, run a circuit.
      The runtime turns each command into the gates of the machine it runs on.</p>''',
     '''<p class="sub">Ein Quantenprogramm ist meist ein Schaltkreis, in einem SDK gebaut und für eine Maschine kompiliert. QISA gibt Ihnen ein paar Dutzend
      Befehle, die sagen, was Sie wollen: suchen, das Minimum finden, zählen, eine Periode finden, in der Zeit entwickeln, einen Schaltkreis ausführen.
      Die Laufzeitumgebung macht aus jedem Befehl die Gatter der Maschine, auf der er läuft.</p>'''),
    ('''<p class="sub"><b>QISA is an algorithm-oriented quantum instruction set that exposes reusable quantum computational
      primitives and preserves their specified semantics across heterogeneous execution backends.</b> Each command means
      the same thing everywhere, as the specification defines it: exact on a simulator, up to the noise on a real
      quantum computer, and exact for the chosen formula where a command approximates a physical evolution.''',
     '''<p class="sub"><b>QISA ist ein algorithmenorientierter Quanten-Befehlssatz, der wiederverwendbare quantenrechnerische
      Primitive bereitstellt und ihre spezifizierte Semantik über heterogene Ausführungs-Backends hinweg bewahrt.</b> Jeder Befehl bedeutet
      überall dasselbe, wie es die Spezifikation festlegt: exakt auf einem Simulator, bis auf das Rauschen auf einem echten
      Quantencomputer und exakt für die gewählte Formel, wo ein Befehl eine physikalische Entwicklung annähert.'''),
    ('>What the commands promise</a>', '>Was die Befehle zusichern</a>'),
    ('<div class="eyebrow" style="margin:0 0 6px">one layer</div>', '<div class="eyebrow" style="margin:0 0 6px">eine Schicht</div>'),
    ('<p>25 instructions · open specification · conformance suite</p>', '<p>25 Instruktionen · offene Spezifikation · Konformitätstests</p>'),
    ('<h3>Any CPU</h3><p>No quantum hardware: the same file computes the answer classically.</p>',
     '<h3>Jede CPU</h3><p>Ohne Quantenhardware berechnet dieselbe Datei die Antwort klassisch.</p>'),
    ('<h3>Simulator</h3><p>Exact or with a device\'s noise, on your computer or in the browser.</p>',
     '<h3>Simulator</h3><p>Exakt oder mit dem Rauschen eines Geräts, auf Ihrem Rechner oder im Browser.</p>'),
    ('<h3>Real quantum computers</h3><p>Compiled to the chip\'s own gates and sent as one job.</p>',
     '<h3>Echte Quantencomputer</h3><p>In die eigenen Gatter des Chips kompiliert und als ein Job gesendet.</p>'),

    # six ways
    ('<div class="eyebrow">The proof</div>', '<div class="eyebrow">Der Beweis</div>'),
    ('<h2>One algorithm. Six ways to write it. One answer.</h2>', '<h2>Ein Algorithmus. Sechs Schreibweisen. Eine Antwort.</h2>'),
    ('''<p class="sub">Shor's algorithm: the period of 7<sup>x</sup> mod 15, which gives the factors of 15. Here it is in six places QNative lives.
      In each one you write only the function; the same QISA command, QPERIOD, builds the oracle and finds the period with the quantum Fourier transform. No gates.</p>''',
     '''<p class="sub">Shors Algorithmus: die Periode von 7<sup>x</sup> mod 15, aus der die Faktoren von 15 folgen. Hier steht er an sechs Orten, an denen QNative lebt.
      Überall schreiben Sie nur die Funktion; derselbe QISA-Befehl, QPERIOD, baut das Orakel und findet die Periode mit der Quanten-Fouriertransformation. Keine Gatter.</p>'''),
    ('<div class="res">about 900 x  15 = 3 x 5</div>', '<div class="res">etwa 900 x  15 = 3 x 5</div>'),
    ('<tr><th>1</th><td>period</td><td>factor</td><td>factor</td></tr>', '<tr><th>1</th><td>Periode</td><td>Faktor</td><td>Faktor</td></tr>'),
    ('<span>app.js · browser or Node</span>', '<span>app.js · Browser oder Node</span>'),
    ('<span class="name">C — one instruction</span>', '<span class="name">C — eine Instruktion</span>'),
    ('/* 7^x mod 15, as ordinary C */', '/* 7^x mod 15, als gewöhnliches C */'),
    ('''<p class="note"><b>One command, one answer.</b> The function can be any formula in x, such as <code>2^x mod 21</code> (period 6, so 21 = 3 × 7).
      QPERIOD checks the period it found on the function before it returns it, so Excel, SQL, JavaScript, Python and C give <code>4</code>.
      BASIQ shows every shot: about 9 in 10 find the period, the others measure 0, which says nothing. For 15 an ordinary computer is faster, of course; Shor's algorithm matters for numbers with hundreds of digits.</p>''',
     '''<p class="note"><b>Ein Befehl, eine Antwort.</b> Die Funktion kann jede Formel in x sein, etwa <code>2^x mod 21</code> (Periode 6, also 21 = 3 × 7).
      QPERIOD prüft die gefundene Periode an der Funktion, bevor es sie zurückgibt; daher liefern Excel, SQL, JavaScript, Python und C <code>4</code>.
      BASIQ zeigt jeden Durchlauf: Etwa 9 von 10 finden die Periode, die übrigen messen 0, was nichts aussagt. Für 15 ist ein gewöhnlicher Rechner natürlich schneller; Shors Algorithmus zählt bei Zahlen mit Hunderten von Stellen.</p>'''),

    # compare
    ('<div class="eyebrow">Compare</div>', '<div class="eyebrow">Vergleich</div>'),
    ('<h2>Grover\'s search, written the usual way and the QNative way</h2>', '<h2>Grovers Suche, auf die übliche Art und auf die QNative-Art geschrieben</h2>'),
    ('<p class="sub">Find item 5 among eight. Every program below is complete and was run: on a simulator each finds 5 in about 945 of 1000 runs, because Grover\'s search is probabilistic. BASIQ checks every shot and reports a miss as −1; the C version checks the answer with your own function.</p>',
     '<p class="sub">Element 5 unter acht finden. Jedes Programm unten ist vollständig und wurde ausgeführt: Auf einem Simulator findet jedes die 5 in etwa 945 von 1000 Läufen, weil Grovers Suche probabilistisch ist. BASIQ prüft jeden Durchlauf und meldet einen Fehlgriff als −1; die C-Version prüft die Antwort mit Ihrer eigenen Funktion.</p>'),
    ('<span>a typical quantum SDK</span>', '<span>ein typisches Quanten-SDK</span>'),
    ('<div class="lines"><b>11</b>lines, the oracle and the Grover operator from the SDK\'s library, plus an SDK to install</div>',
     '<div class="lines"><b>11</b>Zeilen, Orakel und Grover-Operator aus der SDK-Bibliothek, dazu ein SDK zum Installieren</div>'),
    ('<div class="lines"><b>14</b>lines, plus a tool to run it</div>', '<div class="lines"><b>14</b>Zeilen, dazu ein Werkzeug zum Ausführen</div>'),
    ('<div class="lines"><b>1</b>quantum line, runs in the browser</div>', '<div class="lines"><b>1</b>Quantenzeile, läuft im Browser</div>'),
    ('<div class="lines"><b>1</b>quantum line, no gates</div>', '<div class="lines"><b>1</b>Quantenzeile, keine Gatter</div>'),
    ('/* what we look for: plain C */', '/* was wir suchen: einfaches C */'),
    ('<span class="name">C with QNative</span>', '<span class="name">C mit QNative</span>'),
    ('<th>C with QNative</th>', '<th>C mit QNative</th>'),
    ('<tr><td>What you write</td><td>a circuit: the oracle from a Boolean expression, the Grover operator from the library</td><td>gates, oracle by hand</td><td>only the condition</td><td class="us">only the condition, in C</td></tr>',
     '<tr><td>Was Sie schreiben</td><td>einen Schaltkreis: Orakel aus einem booleschen Ausdruck, Grover-Operator aus der Bibliothek</td><td>Gatter, Orakel von Hand</td><td>nur die Bedingung</td><td class="us">nur die Bedingung, in C</td></tr>'),
    ('<tr><td>Look for 3 instead of 5</td><td>change the expression</td><td>change the oracle gates</td>',
     '<tr><td>3 statt 5 suchen</td><td>Ausdruck ändern</td><td>Orakel-Gatter ändern</td>'),
    ('<tr><td>Search 256 items instead of 8</td><td>8 variables in the expression, 12 rounds</td><td>a new circuit, by hand</td><td><code>0 TO 7</code></td><td class="us">change <code>3</code> to <code>8</code></td></tr>',
     '<tr><td>256 statt 8 Elemente durchsuchen</td><td>8 Variablen im Ausdruck, 12 Runden</td><td>ein neuer Schaltkreis, von Hand</td><td><code>0 TO 7</code></td><td class="us"><code>3</code> in <code>8</code> ändern</td></tr>'),
    ('<tr><td>Number of rounds</td><td>you work it out</td><td>you work it out</td><td>the runtime chooses</td><td class="us">the runtime chooses</td></tr>',
     '<tr><td>Anzahl der Runden</td><td>rechnen Sie aus</td><td>rechnen Sie aus</td><td>wählt die Laufzeitumgebung</td><td class="us">wählt die Laufzeitumgebung</td></tr>'),
    ('<tr><td>No quantum computer at hand</td><td>needs the simulator package</td><td>needs a simulator</td><td>built-in simulator</td><td class="us">the same binary computes the answer classically</td></tr>',
     '<tr><td>Kein Quantencomputer zur Hand</td><td>braucht das Simulator-Paket</td><td>braucht einen Simulator</td><td>eingebauter Simulator</td><td class="us">dieselbe Binärdatei berechnet die Antwort klassisch</td></tr>'),
    ('<tr><td>Answer checked</td><td>by you</td><td>by you</td><td>every shot, by the condition: a miss gives −1</td><td class="us">by your own function, automatically</td></tr>',
     '<tr><td>Antwort geprüft</td><td>von Ihnen</td><td>von Ihnen</td><td>jeder Durchlauf, an der Bedingung: ein Fehlgriff ergibt −1</td><td class="us">von Ihrer eigenen Funktion, automatisch</td></tr>'),
    ('<p class="note">The Python code follows the common Python SDKs; the library name is left out. The same search is <code>=QSEARCH("x = 5", 3)</code> in Excel and <code>qsearch(\'x = 5\', 3)</code> in SQL.</p>',
     '<p class="note">Der Python-Code folgt den gängigen Python-SDKs; der Bibliotheksname ist weggelassen. Dieselbe Suche ist <code>=QSEARCH("x = 5", 3)</code> in Excel und <code>qsearch(\'x = 5\', 3)</code> in SQL.</p>'),

    # two forms
    ('<div class="eyebrow">Two forms, one set</div>', '<div class="eyebrow">Zwei Formen, ein Satz</div>'),
    ('<h2>A language you write. An extension your CPU carries.</h2>', '<h2>Eine Sprache, die Sie schreiben. Eine Erweiterung, die Ihre CPU trägt.</h2>'),
    ('<p class="sub">QISA is the instruction set. BASIQ, C, Excel and SQL are only ways to write it.</p>',
     '<p class="sub">QISA ist der Befehlssatz. BASIQ, C, Excel und SQL sind nur Wege, ihn zu schreiben.</p>'),
    ('<h3>As a language</h3>', '<h3>Als Sprache</h3>'),
    ('''<p style="color:var(--muted)">Write quantum commands as text: a line of BASIQ, a formula in a cell, a query.
          Nothing to compile, nothing to learn about the chip.</p>''',
     '''<p style="color:var(--muted)">Schreiben Sie Quantenbefehle als Text: eine Zeile BASIQ, eine Formel in einer Zelle, eine Abfrage.
          Nichts zu kompilieren, nichts über den Chip zu lernen.</p>'''),
    ('<li>BASIQ: a quantum BASIC for learning, in the browser or as one file</li>',
     '<li>BASIQ: ein Quanten-BASIC zum Lernen, im Browser oder als eine Datei</li>'),
    ('<li>Functions with the same names in spreadsheets, SQL, JavaScript, Python, C#, Java, Rust, Go</li>',
     '<li>Funktionen mit denselben Namen in Tabellenkalkulationen, SQL, JavaScript, Python, C#, Java, Rust, Go</li>'),
    ('<li>Circuits as plain text: <code>h 0; cx 0 1</code></li>', '<li>Schaltkreise als einfacher Text: <code>h 0; cx 0 1</code></li>'),
    ('<h3>As an ISA extension</h3>', '<h3>Als ISA-Erweiterung</h3>'),
    ('''<p style="color:var(--muted)">A QISA instruction is a 32-byte packet inside an ordinary AArch64 or x86-64 program.
          One binary, built with your usual compiler.</p>''',
     '''<p style="color:var(--muted)">Eine QISA-Instruktion ist ein 32-Byte-Paket in einem gewöhnlichen AArch64- oder x86-64-Programm.
          Eine Binärdatei, mit Ihrem gewohnten Compiler gebaut.</p>'''),
    ('<li>On a plain CPU the packet is skipped and the program computes the answer classically</li>',
     '<li>Auf einer normalen CPU wird das Paket übersprungen, und das Programm berechnet die Antwort klassisch</li>'),
    ('<li>Under a QISA runtime the same packet runs on a simulator or a quantum computer</li>',
     '<li>Unter einer QISA-Laufzeitumgebung läuft dasselbe Paket auf einem Simulator oder einem Quantencomputer</li>'),
    ('<li>Every answer is checked by the program\'s own code</li>', '<li>Jede Antwort prüft der eigene Code des Programms</li>'),
    ('; a plain CPU jumps over the packet', '; eine normale CPU springt über das Paket'),
    ('; QSEARCH, for a QISA runtime', '; QSEARCH, für eine QISA-Laufzeit'),

    # instructions
    ('<h2>Everything a quantum program needs, in 25 instructions</h2>', '<h2>Alles, was ein Quantenprogramm braucht, in 25 Instruktionen</h2>'),
    ('<p class="sub">An open specification (Apache-2.0) with headers, a conformance program, a minimal runtime and examples.</p>',
     '<p class="sub">Eine offene Spezifikation (Apache-2.0) mit Headern, einem Konformitätsprogramm, einer minimalen Laufzeitumgebung und Beispielen.</p>'),
    ('<span>quantum instructions</span>', '<span>Quanteninstruktionen</span>'),
    ('<span>binary for CPU and quantum runtime</span>', '<span>Binärdatei für CPU und Quantenlaufzeit</span>'),
    ('<span>languages and platforms</span>', '<span>Sprachen und Plattformen</span>'),
    ('<h3>Search and oracles</h3><p>Give an ordinary function, get the answer.</p>',
     '<h3>Suche und Orakel</h3><p>Eine gewöhnliche Funktion hinein, die Antwort heraus.</p>'),
    ('<h3>Variational</h3><p>Energies and gradients for VQE and QAOA.</p>',
     '<h3>Variationell</h3><p>Energien und Gradienten für VQE und QAOA.</p>'),
    ('<h3>Time evolution</h3><p>Closed and open quantum systems, with error bounds.</p>',
     '<h3>Zeitentwicklung</h3><p>Geschlossene und offene Quantensysteme, mit Fehlerschranken.</p>'),
    ('<h3>Circuits</h3><p>When you do want gates: 1.6 adds parameters, blocks, controlled and inverse blocks.</p>',
     '<h3>Schaltkreise</h3><p>Wenn Sie doch Gatter wollen: 1.6 bringt Parameter, Blöcke, kontrollierte und inverse Blöcke.</p>'),
    ('<h3>Jobs</h3><p>Send work to a busy machine and carry on.</p>',
     '<h3>Jobs</h3><p>Arbeit an eine ausgelastete Maschine schicken und weitermachen.</p>'),
    ('<h3>Discovery</h3><p>Ask what quantum hardware is there, if any.</p>',
     '<h3>Erkennung</h3><p>Fragen, welche Quantenhardware vorhanden ist, falls überhaupt.</p>'),

    # where it runs
    ('<div class="eyebrow">Platforms</div>', '<div class="eyebrow">Plattformen</div>'),
    ('<h2>Where it runs</h2>', '<h2>Wo es läuft</h2>'),
    ('<p class="sub">One core, the same instruction set, the same answers. On a simulator everywhere; on real quantum computers through the native libraries.</p>',
     '<p class="sub">Ein Kern, derselbe Befehlssatz, dieselben Antworten. Auf einem Simulator überall; auf echten Quantencomputern über die nativen Bibliotheken.</p>'),
    ('<tr><th>Platform</th><th>How you write QISA</th></tr>', '<tr><th>Plattform</th><th>Wie Sie QISA schreiben</th></tr>'),
    ('<small>C and C++, AArch64 and x86-64</small></td><td>QISA instructions in C, one binary</td>',
     '<small>C und C++, AArch64 und x86-64</small></td><td>QISA-Instruktionen in C, eine Binärdatei</td>'),
    ('<tr><td>Spreadsheets<small>Excel desktop and web add-in</small></td><td>Formulas:',
     '<tr><td>Tabellenkalkulation<small>Excel Desktop und Web-Add-in</small></td><td>Formeln:'),
    ('<tr><td>Databases<small>PostgreSQL, DuckDB</small></td><td>SQL functions</td></tr>',
     '<tr><td>Datenbanken<small>PostgreSQL, DuckDB</small></td><td>SQL-Funktionen</td></tr>'),
    ('<tr><td>BASIQ<small>browser and command line</small></td><td>Quantum BASIC</td></tr>',
     '<tr><td>BASIQ<small>Browser und Kommandozeile</small></td><td>Quanten-BASIC</td></tr>'),
    ('<small>packages</small>', '<small>Pakete</small>'),
    ('<tr><td>Browser and Node.js<small>WebAssembly</small>', '<tr><td>Browser und Node.js<small>WebAssembly</small>'),
    ('<tr><td>Microcontrollers and a pocket device<small>Flipper Zero, ESP32, STM32, Arduino</small></td><td>Circuits on the device</td></tr>',
     '<tr><td>Mikrocontroller und ein Taschengerät<small>Flipper Zero, ESP32, STM32, Arduino</small></td><td>Schaltkreise auf dem Gerät</td></tr>'),
    ('<tr><td>Phones<small>', '<tr><td>Smartphones<small>'),
    ('<tr><td>Game engines<small>', '<tr><td>Game-Engines<small>'),
    ('<tr><td>Science and engineering<small>MATLAB, CFD codes</small>', '<tr><td>Wissenschaft und Technik<small>MATLAB, CFD-Codes</small>'),
    ('<td>The same functions</td>', '<td>Dieselben Funktionen</td>'),

    # call to action
    ('<h2>Start with one command</h2>', '<h2>Beginnen Sie mit einem Befehl</h2>'),
    ('>Nothing to install: write BASIQ or call the functions in your browser. Free to try.</p>',
     '>Nichts zu installieren: Schreiben Sie BASIQ oder rufen Sie die Funktionen im Browser auf. Kostenlos ausprobieren.</p>'),
    ('>Open BASIQ in the browser</a>', '>BASIQ im Browser öffnen</a>'),
    ('>Read the QISA specification</a>', '>QISA-Spezifikation lesen</a>'),
]

# the legal pages: header text, plus a note that the English text is the binding one
LEGAL_NOTE = ('<p class="legal__updated">Übersetzung zur Information. Rechtsverbindlich ist die <a href="/{0}">englische Fassung</a>.</p>')

PRIVACY = [
    ('<title>Privacy Policy — QNative</title>', '<title>Datenschutzerklärung — QNative</title>'),
    ('content="How qnative.site processes personal data."', 'content="Wie qnative.site personenbezogene Daten verarbeitet."'),
    ('<h1>Privacy Policy</h1>\n  <p class="legal__updated">Last updated: 12 December 2026</p>',
     '<h1>Datenschutzerklärung</h1>\n  <p class="legal__updated">Stand: 12. Dezember 2026</p>\n  ' + LEGAL_NOTE.format('privacy.html')),
    ('''<p>This policy explains what personal data is processed when you visit <strong>qnative.site</strong>,
  why, and what rights you have. It applies to this website only. Our other websites, such as
  quantum.quantag-it.com, have their own privacy policies.</p>''',
     '''<p>Diese Erklärung beschreibt, welche personenbezogenen Daten beim Besuch von <strong>qnative.site</strong> verarbeitet werden,
  warum und welche Rechte Sie haben. Sie gilt nur für diese Website. Unsere anderen Websites, etwa
  quantum.quantag-it.com, haben eigene Datenschutzerklärungen.</p>'''),
    ('<h2>1. Controller</h2>', '<h2>1. Verantwortlicher</h2>'),
    ('81671 München, Germany</p>', '81671 München, Deutschland</p>'),
    ('<p>Represented by: Sergii Salata<br>', '<p>Vertreten durch: Sergii Salata<br>'),
    ('Phone: +49 151 12635169</p>', 'Telefon: +49 151 12635169</p>'),
    ('<h2>2. Summary</h2>', '<h2>2. Kurzfassung</h2>'),
    ('<li>No cookies are set and no analytics run unless you click <em>Accept</em> in the cookie banner.</li>',
     '<li>Cookies werden nur gesetzt und Analysen laufen nur, wenn Sie im Cookie-Banner auf <em>Akzeptieren</em> klicken.</li>'),
    ('<li>Fonts and all other files of this site are served from our own server. No request is sent to Google Fonts or other font services.</li>',
     '<li>Schriften und alle anderen Dateien dieser Website kommen von unserem eigenen Server. Es gehen keine Anfragen an Google Fonts oder andere Schriftdienste.</li>'),
    ('<li>The contact form sends nothing by itself: it opens your own email app with the message ready, and you decide whether to send it.</li>',
     '<li>Das Kontaktformular sendet selbst nichts: Es öffnet Ihr eigenes E-Mail-Programm mit der fertigen Nachricht, und Sie entscheiden, ob Sie sie senden.</li>'),
    ('<li>You can change your cookie choice at any time with <a href="#" data-cookie-settings>Cookie settings</a> at the bottom of every page.</li>',
     '<li>Sie können Ihre Cookie-Wahl jederzeit über <a href="#" data-cookie-settings>Cookie-Einstellungen</a> unten auf jeder Seite ändern.</li>'),
    ('<h2>3. Hosting and server log files</h2>', '<h2>3. Hosting und Server-Logdateien</h2>'),
    ('''<p>This website is hosted on a server operated by us. When you open a page, the web server automatically records
  technical information that your browser sends: IP address, date and time of the request, the page or file requested,
  the referring page, HTTP status code, amount of data transferred, and the browser and operating system (user agent).</p>''',
     '''<p>Diese Website liegt auf einem von uns betriebenen Server. Wenn Sie eine Seite öffnen, zeichnet der Webserver automatisch
  technische Informationen auf, die Ihr Browser sendet: IP-Adresse, Datum und Uhrzeit der Anfrage, die angefragte Seite oder Datei,
  die verweisende Seite, HTTP-Statuscode, übertragene Datenmenge sowie Browser und Betriebssystem (User-Agent).</p>'''),
    ('''<p>We use this information only to deliver the website, keep it secure and find errors. The legal basis is
  Art. 6(1)(f) GDPR; our legitimate interest is the secure and reliable operation of the website.
  The log files are deleted automatically after 14 days at the latest, unless a specific security incident requires
  keeping them longer.</p>''',
     '''<p>Wir nutzen diese Informationen nur, um die Website auszuliefern, sie sicher zu halten und Fehler zu finden. Rechtsgrundlage ist
  Art. 6 Abs. 1 lit. f DSGVO; unser berechtigtes Interesse ist der sichere und zuverlässige Betrieb der Website.
  Die Logdateien werden spätestens nach 14 Tagen automatisch gelöscht, sofern nicht ein konkreter Sicherheitsvorfall
  eine längere Aufbewahrung erfordert.</p>'''),
    ('<p>All connections to this site are encrypted with TLS (HTTPS).</p>', '<p>Alle Verbindungen zu dieser Website sind mit TLS (HTTPS) verschlüsselt.</p>'),
    ('<h2>4. Data stored in your browser</h2>', '<h2>4. In Ihrem Browser gespeicherte Daten</h2>'),
    ('<p>Without your consent this site stores only two small entries in your browser\'s local storage, which are not sent to us or to anyone else:</p>',
     '<p>Ohne Ihre Einwilligung speichert diese Website nur zwei kleine Einträge im lokalen Speicher Ihres Browsers; sie werden weder an uns noch an Dritte gesendet:</p>'),
    ('<li><code>qnative-theme</code> remembers whether you chose the light or the dark theme;</li>',
     '<li><code>qnative-theme</code> merkt sich, ob Sie das helle oder das dunkle Design gewählt haben;</li>'),
    ('<li><code>qnative-consent</code> remembers whether you accepted or declined analytics, so the banner is not shown again.</li>',
     '<li><code>qnative-consent</code> merkt sich, ob Sie Analysen akzeptiert oder abgelehnt haben, damit das Banner nicht erneut erscheint.</li>'),
    ('''<p>Both are necessary to provide the function you asked for (§ 25(2) no. 2 TDDDG; Art. 6(1)(f) GDPR).
  You can delete them at any time in your browser settings.</p>''',
     '''<p>Beide sind für die von Ihnen gewünschte Funktion erforderlich (§ 25 Abs. 2 Nr. 2 TDDDG; Art. 6 Abs. 1 lit. f DSGVO).
  Sie können sie jederzeit in den Einstellungen Ihres Browsers löschen.</p>'''),
    ('<h2>5. Google Analytics (only with your consent)</h2>', '<h2>5. Google Analytics (nur mit Ihrer Einwilligung)</h2>'),
    ('''<p>If you click <em>Accept</em> in the cookie banner, this site uses Google Analytics 4, a web analytics service of
  Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Ireland ("Google"). Before you accept,
  the Google Analytics script is not loaded at all.</p>''',
     '''<p>Wenn Sie im Cookie-Banner auf <em>Akzeptieren</em> klicken, nutzt diese Website Google Analytics 4, einen Webanalysedienst der
  Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Irland („Google“). Vor Ihrer Einwilligung
  wird das Google-Analytics-Skript überhaupt nicht geladen.</p>'''),
    ('''<p>Google Analytics sets cookies (<code>_ga</code> and <code>_ga_&lt;ID&gt;</code>, stored for up to 2 years) and collects
  information about how you use the site: pages viewed, time spent, how you arrived, device and browser type, screen size
  and approximate location (country or city) derived from your IP address. Google Analytics 4 does not store full IP
  addresses. We use these statistics only to understand how the site is used and to improve it.</p>''',
     '''<p>Google Analytics setzt Cookies (<code>_ga</code> und <code>_ga_&lt;ID&gt;</code>, gespeichert bis zu 2 Jahre) und erhebt
  Informationen darüber, wie Sie die Website nutzen: aufgerufene Seiten, Verweildauer, wie Sie hergekommen sind, Geräte- und Browsertyp, Bildschirmgröße
  und ungefährer Standort (Land oder Stadt), abgeleitet aus Ihrer IP-Adresse. Google Analytics 4 speichert keine vollständigen IP-Adressen.
  Wir nutzen diese Statistiken nur, um zu verstehen, wie die Website genutzt wird, und um sie zu verbessern.</p>'''),
    ('''<p>The legal basis is your consent (Art. 6(1)(a) GDPR and § 25(1) TDDDG). Google processes the data on our behalf
  under a data processing agreement. Data may be transferred to Google LLC in the USA; Google LLC is certified under
  the EU-U.S. Data Privacy Framework, and Google's Standard Contractual Clauses apply in addition.
  Analytics data is kept in Google Analytics for at most 14 months and then deleted automatically.</p>''',
     '''<p>Rechtsgrundlage ist Ihre Einwilligung (Art. 6 Abs. 1 lit. a DSGVO und § 25 Abs. 1 TDDDG). Google verarbeitet die Daten in unserem Auftrag
  auf Grundlage eines Auftragsverarbeitungsvertrags. Daten können an Google LLC in den USA übermittelt werden; Google LLC ist unter
  dem EU-U.S. Data Privacy Framework zertifiziert, zusätzlich gelten die Standardvertragsklauseln von Google.
  Analysedaten werden in Google Analytics höchstens 14 Monate aufbewahrt und dann automatisch gelöscht.</p>'''),
    ('''<p><strong>Withdrawing consent:</strong> click <a href="#" data-cookie-settings>Cookie settings</a> and choose
  <em>Decline</em>. Google Analytics then stops and its cookies are removed. Withdrawal does not affect processing carried
  out before it. More information: Google's privacy policy at policies.google.com/privacy.</p>''',
     '''<p><strong>Widerruf der Einwilligung:</strong> Klicken Sie auf <a href="#" data-cookie-settings>Cookie-Einstellungen</a> und wählen Sie
  <em>Ablehnen</em>. Google Analytics wird dann beendet und seine Cookies werden entfernt. Der Widerruf berührt nicht die
  bis dahin erfolgte Verarbeitung. Weitere Informationen: Datenschutzerklärung von Google unter policies.google.com/privacy.</p>'''),
    ('<h2>6. Contact form and email</h2>', '<h2>6. Kontaktformular und E-Mail</h2>'),
    ('''<p>The contact form does not transmit any data. When you press Submit, it opens your own email app with a prepared email to us
  containing your name, email address and message. Only if you send that email do we receive these data, as described below.</p>''',
     '''<p>Das Kontaktformular überträgt keine Daten. Wenn Sie auf „Senden“ drücken, öffnet es Ihr eigenes E-Mail-Programm mit einer vorbereiteten E-Mail an uns,
  die Ihren Namen, Ihre E-Mail-Adresse und Ihre Nachricht enthält. Nur wenn Sie diese E-Mail absenden, erhalten wir diese Daten, wie unten beschrieben.</p>'''),
    ('<p>If you write to us by email, we process your name, email address and the content of your message to answer your request.</p>',
     '<p>Wenn Sie uns per E-Mail schreiben, verarbeiten wir Ihren Namen, Ihre E-Mail-Adresse und den Inhalt Ihrer Nachricht, um Ihre Anfrage zu beantworten.</p>'),
    ('''<p>The legal basis is Art. 6(1)(b) GDPR where your request concerns a contract or steps before one, and otherwise
  Art. 6(1)(f) GDPR (our legitimate interest in answering enquiries). We delete the data once your request has been
  dealt with, unless statutory retention periods require us to keep it longer.</p>''',
     '''<p>Rechtsgrundlage ist Art. 6 Abs. 1 lit. b DSGVO, wenn Ihre Anfrage einen Vertrag oder vorvertragliche Maßnahmen betrifft, sonst
  Art. 6 Abs. 1 lit. f DSGVO (unser berechtigtes Interesse an der Beantwortung von Anfragen). Wir löschen die Daten, sobald Ihre Anfrage
  erledigt ist, sofern gesetzliche Aufbewahrungsfristen keine längere Speicherung verlangen.</p>'''),
    ('<h2>7. Links to other websites</h2>', '<h2>7. Links zu anderen Websites</h2>'),
    ('''<p>This site links to the QNative documentation at docs.qnative.site, to QNative Learn, Edu and Lab (learn.qnative.site,
  edu.qnative.site, lab.qnative.site; all served by GitHub Pages), to downloads on
  github.com (GitHub Pages and github.com are operated by GitHub, Inc.) and to Quantag Studio. These are separate websites; when you follow a link, the privacy policy of that website applies.</p>''',
     '''<p>Diese Website verlinkt auf die QNative-Dokumentation unter docs.qnative.site, auf QNative Learn, Edu und Lab (learn.qnative.site,
  edu.qnative.site, lab.qnative.site; alle über GitHub Pages ausgeliefert), auf Downloads auf
  github.com (GitHub Pages und github.com werden von GitHub, Inc. betrieben) und auf Quantag Studio. Das sind eigenständige Websites; wenn Sie einem Link folgen, gilt die Datenschutzerklärung dieser Website.</p>'''),
    ('<h2>8. Your rights</h2>', '<h2>8. Ihre Rechte</h2>'),
    ('<p>Under the GDPR you have the right to:</p>', '<p>Nach der DSGVO haben Sie das Recht,</p>'),
    ('<li>access the personal data we hold about you (Art. 15);</li>', '<li>Auskunft über die von uns gespeicherten personenbezogenen Daten zu erhalten (Art. 15);</li>'),
    ('<li>have incorrect data corrected (Art. 16);</li>', '<li>unrichtige Daten berichtigen zu lassen (Art. 16);</li>'),
    ('<li>have your data erased (Art. 17) or its processing restricted (Art. 18);</li>', '<li>Ihre Daten löschen (Art. 17) oder ihre Verarbeitung einschränken zu lassen (Art. 18);</li>'),
    ('<li>receive your data in a portable format (Art. 20);</li>', '<li>Ihre Daten in einem übertragbaren Format zu erhalten (Art. 20);</li>'),
    ('<li>object to processing based on Art. 6(1)(f) GDPR, on grounds relating to your particular situation (Art. 21);</li>',
     '<li>aus Gründen, die sich aus Ihrer besonderen Situation ergeben, der Verarbeitung auf Grundlage von Art. 6 Abs. 1 lit. f DSGVO zu widersprechen (Art. 21);</li>'),
    ('<li>withdraw your consent at any time with effect for the future (Art. 7(3)).</li>', '<li>Ihre Einwilligung jederzeit mit Wirkung für die Zukunft zu widerrufen (Art. 7 Abs. 3).</li>'),
    ('<p>To exercise these rights, contact us at <a href="mailto:info@quantag-it.com">info@quantag-it.com</a>.</p>',
     '<p>Um diese Rechte auszuüben, schreiben Sie uns an <a href="mailto:info@quantag-it.com">info@quantag-it.com</a>.</p>'),
    ('''<p>You also have the right to lodge a complaint with a data protection supervisory authority. The authority responsible
  for us is the Bayerisches Landesamt für Datenschutzaufsicht (BayLDA), Promenade 18, 91522 Ansbach, Germany.</p>''',
     '''<p>Sie haben außerdem das Recht, sich bei einer Datenschutz-Aufsichtsbehörde zu beschweren. Für uns zuständig
  ist das Bayerische Landesamt für Datenschutzaufsicht (BayLDA), Promenade 18, 91522 Ansbach, Deutschland.</p>'''),
    ('<h2>9. Changes</h2>', '<h2>9. Änderungen</h2>'),
    ('<p>We update this policy when the website or the law changes. The current version is always available on this page.</p>',
     '<p>Wir passen diese Erklärung an, wenn sich die Website oder die Rechtslage ändert. Die aktuelle Fassung finden Sie stets auf dieser Seite.</p>'),
]

LEGAL = [
    ('<title>Legal Notice — QNative</title>', '<title>Impressum — QNative</title>'),
    ('content="Legal notice (Impressum) for qnative.site."', 'content="Impressum für qnative.site."'),
    ('<h1>Legal Notice</h1>\n  <p class="legal__updated">Information pursuant to § 5 DDG</p>',
     '<h1>Impressum</h1>\n  <p class="legal__updated">Angaben gemäß § 5 DDG</p>\n  ' + LEGAL_NOTE.format('legal-notice.html')),
    ('<p>Represented by: Sergii Salata<br>', '<p>Vertreten durch: Sergii Salata<br>'),
    ('Phone: +49 151 12635169</p>', 'Telefon: +49 151 12635169</p>'),
    ('<h2>Commercial register</h2>', '<h2>Handelsregister</h2>'),
    ('<p>Registration court: Amtsgericht München<br>\n  Register number: HRB 213949</p>',
     '<p>Registergericht: Amtsgericht München<br>\n  Registernummer: HRB 213949</p>'),
    ('<h2>VAT ID</h2>', '<h2>Umsatzsteuer-ID</h2>'),
    ('<p>VAT identification number pursuant to § 27a UStG: DE296898374</p>',
     '<p>Umsatzsteuer-Identifikationsnummer gemäß § 27a UStG: DE296898374</p>'),
    ('<h2>Responsible for the content</h2>', '<h2>Verantwortlich für den Inhalt</h2>'),
    ('<p>Responsible for the content pursuant to § 18(2) MStV:<br>\n  Sergii Salata, Mühldorfstrasse 8, 81671 München, Germany</p>',
     '<p>Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV:<br>\n  Sergii Salata, Mühldorfstrasse 8, 81671 München, Deutschland</p>'),
    ('81671 München, Germany</p>', '81671 München, Deutschland</p>'),
    ('<h2>Consumer dispute resolution</h2>', '<h2>Verbraucherstreitbeilegung</h2>'),
    ('<p>We are not willing or obliged to take part in dispute resolution proceedings before a consumer arbitration board.</p>',
     '<p>Wir sind nicht bereit oder verpflichtet, an Streitbeilegungsverfahren vor einer Verbraucherschlichtungsstelle teilzunehmen.</p>'),
    ('<h2>Liability for content and links</h2>', '<h2>Haftung für Inhalte und Links</h2>'),
    ('''<p>We create the content of this website with care, but we cannot guarantee that it is complete, correct and up to date.
  This website links to external websites whose content we do not control; the respective provider is responsible
  for that content. If we become aware of any infringement, we will remove the link promptly.</p>''',
     '''<p>Wir erstellen die Inhalte dieser Website mit Sorgfalt, können aber keine Gewähr für Vollständigkeit, Richtigkeit und Aktualität übernehmen.
  Diese Website verlinkt auf externe Websites, auf deren Inhalte wir keinen Einfluss haben; für diese Inhalte ist der jeweilige Anbieter
  verantwortlich. Werden uns Rechtsverletzungen bekannt, entfernen wir den Link umgehend.</p>'''),
    ('<h2>Fonts</h2>', '<h2>Schriften</h2>'),
    ('<p>The fonts used on this site, Inter and JetBrains Mono, are licensed under the SIL Open Font License 1.1.</p>',
     '<p>Die auf dieser Website verwendeten Schriften Inter und JetBrains Mono stehen unter der SIL Open Font License 1.1.</p>'),
]

PAGES = {'index.html': INDEX, 'qisa.html': QISA, 'privacy.html': PRIVACY, 'legal-notice.html': LEGAL}

# Excel: course workbooks and textbooks

## Textbooks

`QNative-book-<n>-<name>.xlsx`: a textbook for each module, a chapter (sheet) for each lesson, with the lesson's
text, formulas and figures. Each circuit of a lesson is live: its gates are in yellow cells, the diagram beside them
is drawn by formulas, and a table runs the circuit with `QCOUNTS` after each gate and shows every outcome with a
bar. Change a gate and the diagram and every step follow. Chapters on VQE run `QVQE` and draw the energy with
`QENERGY`. Each chapter ends with the exercises of the module's workbook below, with Check cells, and the Contents
sheet links the chapters and keeps the score. The sheets print on A4.

`bindings/excel/make_book.py` writes them from the lessons of edu.qnative.site, which
`bindings/excel/book_from_edu.py` takes into `bindings/excel/book/` (text and figures), and the tasks of
`bindings/excel/course_tasks.py`; `tests/test_excel_book.py` checks them.

## Workbooks

Workbooks of exercises for the course at [edu.qnative.site](https://edu.qnative.site/), one for each of its eight
modules, each in two versions:

| module | students | teachers |
| --- | --- | --- |
| 1. Linear algebra | `QNative-course-1-linear-algebra.xlsx` | `teacher/...-teacher.xlsx` |
| 2. Quantum physics | `QNative-course-2-quantum-physics.xlsx` | `teacher/...-teacher.xlsx` |
| 3. The quantum computer | `QNative-course-3-quantum-computer.xlsx` | `teacher/...-teacher.xlsx` |
| 4. Circuits and gates | `QNative-course-4-circuits.xlsx` | `teacher/...-teacher.xlsx` |
| 5. Example circuits | `QNative-course-5-example-circuits.xlsx` | `teacher/...-teacher.xlsx` |
| 6. Algorithms | `QNative-course-6-algorithms.xlsx` | `teacher/...-teacher.xlsx` |
| 7. Quantum chemistry | `QNative-course-7-chemistry.xlsx` | `teacher/...-teacher.xlsx` |
| 8. Measurement-based and topological | `QNative-course-8-mbqc-topological.xlsx` | `teacher/...-teacher.xlsx` |

The students' version has empty yellow cells for the answers. The teacher's version, in the folder `teacher/`, has
every task solved and a note on each, in the same layout row for row.

A workbook has a sheet for each lesson of its module and a Start sheet that counts the correct answers. Each task
has a Check cell that turns green when its answer is right. A circuit is checked by running it with `QCOUNTS`,
after the gates that prepare each input the task needs and before the gates that read it out in another basis, so
any correct circuit passes, not only the teacher's. Some tasks use `QVQE`, `QENERGY`, `QEVOLVE`, `QEC` and
`QRAND`.

To use one: load the QNative add-in ([how](https://docs.qnative.site/runtimes/excel.html)) and open the workbook.
Everything runs on this computer; no cell sends anything to a quantum computer.

`bindings/excel/make_course.py` writes all of them from the tasks in `bindings/excel/course_tasks.py`, and
`tests/test_excel_course.py` checks them: every check says correct on the teacher's answers and not yet on a wrong
answer to every task.

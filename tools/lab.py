"""Учебные материалы и локальный отчёт без вызовов модели."""

import re
from io import BytesIO
from pathlib import Path
from datetime import date
from zipfile import ZipFile
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

TYPES = "pdf docx txt md csv py js java cpp c sql json".split()


def extract(name, raw):
    if len(raw) > 10 * 1024**2:
        raise ValueError("Файл больше 10 МБ.")
    ext = Path(name).suffix.lower()[1:]
    if ext not in TYPES:
        raise ValueError("Формат не поддерживается.")
    if ext == "pdf":
        import pymupdf

        with pymupdf.open(stream=raw, filetype="pdf") as pdf:
            if pdf.needs_pass or len(pdf) > 100:
                raise ValueError("Нужен PDF без пароля до 100 страниц.")
            parts = []
            for i, page in enumerate(pdf, 1):
                t = page.get_text(sort=True).strip()
                if t:
                    parts.append(f"[стр. {i}]\n{t}")
                if sum(map(len, parts)) > 200000:
                    raise ValueError("Выдели часть документа.")
            text = "\n\n".join(parts)
    elif ext == "docx":
        with ZipFile(BytesIO(raw)) as z:
            if (
                len(z.infolist()) > 2000
                or sum(i.file_size for i in z.infolist()) > 40 * 1024**2
            ):
                raise ValueError("Слишком большой документ после распаковки.")
        doc = Document(BytesIO(raw))
        text = "\n".join(
            (
                b.text
                if hasattr(b, "text")
                else "\n".join(" | ".join(c.text for c in row.cells) for row in b.rows)
            )
            for b in doc.iter_inner_content()
        )
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1251")
    if not text.strip() or "\x00" in text:
        raise ValueError("Нет читаемого текста. Для скана сначала распознай текст.")
    if len(text) > 200000:
        raise ValueError("Выдели часть документа до 200 000 символов.")
    return text


def excerpts(files, question):
    words = set(re.findall(r"\w{3,}", question.lower()))
    chunks = []
    for item in files:
        if not item["text"]:
            continue
        for i in range(0, len(item["text"]), 1300):
            part = item["text"][i : i + 1500]
            hits = len(words.intersection(re.findall(r"\w{3,}", part.lower())))
            chunks.append(
                (hits, item["name"] + " · фрагмент " + str(i // 1300 + 1) + "\n" + part)
            )
    return "\n\n".join(x[1] for x in sorted(chunks, key=lambda x: -x[0])[:3])


def record(a, route):
    if route not in ("analyze_solution", "evaluate_understanding"):
        return
    check = route == "evaluate_understanding"
    a.setdefault("_events", []).append(
        dict(
            label=("Проверка понимания" if check else "Решение"),
            number=a["knowledge_check_attempts" if check else "attempts"],
            status=a.get("understanding_status" if check else "step_status"),
            progress=a["progress"],
            errors=[] if check else list(a.get("errors", [])),
        )
    )


def report(a, name="", group="", title="", include=False):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2)
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    def clean(v):
        return re.sub(r"[\x00-\x08\x0b-\x1f\ud800-\udfff\ufffe\uffff]", "", str(v))

    def para(v):
        return doc.add_paragraph(clean(v))

    def head(v):
        p = doc.add_heading(clean(v), 2)
        p.runs[0].font.color.rgb = RGBColor.from_string("126B60")

    def table(labels, rows, widths):
        t = doc.add_table(rows=0, cols=len(labels))
        t.autofit = False
        for col, w in zip(t.columns, widths):
            col.width = Cm(w)
        for i, data in enumerate([labels] + rows):
            row = t.add_row()
            if not i:
                row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
            for cell, v, w in zip(row.cells, data, widths):
                cell.width = Cm(w)
                shade = OxmlElement("w:shd")
                shade.set(
                    qn("w:fill"),
                    "126B60" if not i else ("EEF6F4" if i % 2 else "FFFFFF"),
                )
                cell._tc.get_or_add_tcPr().append(shade)
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(4)
                r = p.add_run(clean(v))
                r.font.size = Pt(10)
                if not i:
                    r.bold = True
                    r.font.color.rgb = RGBColor.from_string("FFFFFF")

    sec.header.paragraphs[
        0
    ].text = "AI TUTOR     /     УЧЕБНАЯ СЕССИЯ                                    " + date.today().strftime(
        "%d.%m.%Y"
    )
    foot = sec.footer.paragraphs[0]
    foot.add_run("Автоматический отчёт   ·   Страница ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    foot._p.append(field)
    doc.add_heading("Отчёт о выполнении лабораторной работы", 0)
    if title:
        head(title)
    para(f"Студент  ·  {name or 'не указан'}       Группа  ·  {group or 'не указана'}")
    status = (
        "Завершено"
        if a.get("task_completed")
        else "Проверка понимания" if a.get("knowledge_check_active") else "В процессе"
    )
    table(
        ["Статус", "Прогресс", "Попытки", "Подсказки"],
        [[status, f"{a['progress']:.2f}%", a["attempts"], len(a["hint_history"])]],
        [6, 4, 3.5, 3.5],
    )
    head("Цель и условие")
    if a.get("task_goal"):
        para(a["task_goal"])
    para(a["task_description"])
    labels = dict(
        completed="Выполнено",
        in_progress="В процессе",
        pending="Ожидает",
        incorrect="Ошибка",
        correct="Верно",
        partially_correct="Частично",
        insufficient_data="Мало данных",
        confirmed="Подтверждено",
        partial="Частично",
        not_confirmed="Не подтверждено",
    )
    head("Оценка критериев наставником")
    table(
        ["№", "Критерий", "Статус"],
        [
            [c["id"], c["description"], labels.get(c["status"], c["status"])]
            for c in a["evaluation_criteria"]
        ],
        [1.5, 11.5, 4],
    )
    head("Ход работы")
    events = a.get("_events", [])
    if not events or len(events) < a["attempts"] + a.get("knowledge_check_attempts", 0):
        para(
            "Подробная история доступна только для попыток после обновления приложения."
        )
    for e in events:
        para(
            f"{e['label']} №{e['number']}   ·   {labels.get(e['status'],'Без оценки')}   ·   {e['progress']}%"
        )
        for err in e["errors"]:
            para("• " + err)
    head("Проверка понимания")
    para(
        f"Попыток  ·  {a.get('knowledge_check_attempts',0)}      Результат  ·  {labels.get(a.get('understanding_status'),'Нет оценки')}"
    )
    if a.get("knowledge_check_question"):
        para(a["knowledge_check_question"])
    if a.get("understanding_feedback"):
        para(a["understanding_feedback"])
    if a.get("knowledge_gaps"):
        head("Темы для повторения по оценке наставника")
        for gap in a["knowledge_gaps"]:
            para(gap)
    if a.get("_files"):
        head("Приложенные материалы")
        for f in a["_files"]:
            para(f["name"] + " · " + f["kind"])
    para(
        "Оценки сформированы ИИ. Программа студента не запускалась. Результаты требуют проверки преподавателем."
    )
    if include and a.get("_submission"):
        doc.add_page_break()
        head("Последняя отправленная попытка")
        r = para(a["_submission"]).runs[0]
        r.font.name = "Consolas"
        r.font.size = Pt(9)
    out = BytesIO()
    doc.save(out)
    return out.getvalue()

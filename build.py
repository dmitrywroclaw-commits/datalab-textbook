"""Build the mobile DataLab textbook as a static site."""

import hashlib
import json
import re
import shutil
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / 'content'
OUTPUT = ROOT / 'dist'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def prose(value):
    parts = re.split(r'(\x60[^\x60\n]+\x60)', value)
    return ''.join(f'<code>{escape(part[1:-1])}</code>' if index % 2 else escape(part)
                   for index, part in enumerate(parts))


def chapter_path(chapter_id):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', chapter_id):
        raise ValueError(f'Invalid chapter ID: {chapter_id}')
    return f'chapters/{chapter_id}.html'


def document(title, body, prefix='', chapter_id=''):
    page_title = f'{title} · DataLab'
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#111a17">
  <meta name="description" content="Учебник DataLab по Python и PySpark для работы с данными.">
  <title>{escape(page_title)}</title>
  <link rel="manifest" href="{prefix}manifest.webmanifest">
  <link rel="icon" href="{prefix}assets/icon-192.png">
  <link rel="apple-touch-icon" href="{prefix}assets/icon-192.png">
  <link rel="stylesheet" href="{prefix}assets/style.css">
  <script defer src="{prefix}assets/reader.js"></script>
</head>
<body data-chapter="{escape(chapter_id)}">
  <a class="skip" href="#content">К содержанию</a>
  <header class="topbar"><nav aria-label="Учебник">
    <a class="brand" href="{prefix}index.html"><img src="{prefix}assets/icon-192.png" width="32" height="32" alt=""><span>Data<b>Lab</b></span></a>
    <a class="toc-link" href="{prefix}index.html#contents">Оглавление</a>
  </nav></header>
  {body}
  <footer class="footer">DataLab <span>Python и PySpark</span></footer>
</body>
</html>
"""


def index_page(modules, chapters):
    sections = []
    for module in modules:
        items = []
        for chapter_id in module['chapters']:
            chapter = chapters[chapter_id]
            items.append(
                f'<li><a href="{chapter_path(chapter_id)}"><span>{escape(chapter["title"])}</span>'
                f'<small>{chapter["number"]:02d}</small></a></li>'
            )
        sections.append(f"""
<section class="module">
  <h3>{escape(module["title"])}</h3>
  <p>{escape(module["description"])}</p>
  <ol>{''.join(items)}</ol>
</section>""")
    return document('Учебник', f"""
<main id="content" class="home">
  <section class="cover">
    <div><p class="label">Учебник по Data Engineering</p>
    <h1>Python для работы<br class="cover-break"> с данными</h1>
    <p class="lead">От строк CSV и запросов к API до дневной витрины в PySpark. Читайте по порядку или откройте нужную главу.</p>
    <a class="button" id="resume-reading" href="{chapter_path(next(iter(chapters)))}">Начать читать</a></div>
    <span class="chapter-count"><strong>{len(chapters):02d}</strong>глав</span>
  </section>
  <section id="contents" class="contents" aria-labelledby="contents-heading">
    <h2 id="contents-heading">Оглавление</h2>
    <div class="modules">{''.join(sections)}</div>
  </section>
</main>""")


def code(source):
    return f'<pre tabindex="0"><code>{escape(source)}</code></pre>'


def data_step(step):
    headings = ''.join(f'<th scope="col">{escape(col)}</th>' for col in step['columns'])
    rows = ''.join('<tr>' + ''.join(f'<td>{escape("NULL" if cell is None else str(cell))}</td>' for cell in row) + '</tr>'
                   for row in step['rows'])
    return (f'<details><summary>{escape(step["name"])}</summary><p>{prose(step["note"])}</p>'
            '<div class="table-scroll" tabindex="0"><table>'
            f'<thead><tr>{headings}</tr></thead><tbody>{rows}</tbody></table></div></details>')


def adjacent_link(chapter, direction, label):
    return (f'<a href="../{chapter_path(chapter["id"])}" rel="{direction}">'
            f'<small>{label}</small>{escape(chapter["title"])}</a>')


def chapter_page(lesson, previous, following):
    chapter = lesson['chapter']
    title = lesson['title']
    steps = ''.join(f'<li>{prose(step)}</li>' for step in chapter['steps'])
    theory = ''.join(f'<section><h3>{escape(heading)}</h3><p>{prose(explanation)}</p></section>'
                     for heading, explanation in lesson['theory'])
    questions = ''.join(f'<details><summary>{prose(question)}</summary><p>{prose(answer)}</p></details>'
                        for question, answer in chapter['questions'])
    visuals = ''.join(data_step(step) for step in lesson['visual'])
    sql = f'<details><summary>Аналог в SQL</summary>{code(lesson["sql"])}</details>' if lesson['sql'] else ''
    previous_link = adjacent_link(previous, 'prev', 'Предыдущая глава') if previous else ''
    following_link = adjacent_link(following, 'next', 'Следующая глава') if following else ''
    engine = 'PySpark' if lesson['engine'] == 'spark' else 'Python'

    return document(title, f"""
<main id="content" class="reading">
  <article>
    <header class="chapter-heading">
      <p class="label">{escape(lesson['module_title'])} <span>Глава {lesson['number']}</span></p>
      <h1>{escape(title)}</h1>
      <p class="lead">{prose(lesson['intro'])}</p>
    </header>
    <section class="intro"><h2>Вводная</h2><p>{prose(chapter['opening'])}</p></section>
    <section>
      <div class="example-title"><h2>{escape(chapter['example_title'])}</h2><span>{engine}</span></div>
      {code(lesson['example'])}
      <ol class="steps">{steps}</ol>
      <div class="result"><strong>Результат</strong><p>{prose(chapter['result'])}</p></div>
      {sql}
    </section>
    <section class="theory"><h2>Как это работает</h2>{theory}</section>
    <aside class="mistake"><p class="label">Типичная ошибка</p><h2>{prose(chapter['mistake'][0])}</h2><p>{prose(chapter['mistake'][1])}</p></aside>
    <section><h2>Как меняются данные</h2>{visuals}</section>
    <section><h2>Проверьте себя</h2>{questions}</section>
  </article>
  <nav class="chapter-nav" aria-label="Соседние главы">{previous_link}{following_link}</nav>
</main>""", '../', lesson['id'])


def build():
    modules = read_json(CONTENT / 'modules.json')
    chapters = {}
    for module in modules:
        for chapter_id in module['chapters']:
            path = chapter_path(chapter_id)
            lesson = read_json(CONTENT / f'{chapter_id}.json')
            if lesson['id'] != chapter_id or chapter_id in chapters:
                raise ValueError(f'Duplicate or mismatched chapter ID: {chapter_id}')
            chapters[chapter_id] = dict(lesson, number=len(chapters) + 1, module_title=module['title'])
    if not chapters:
        raise ValueError('The textbook needs at least one chapter')

    (OUTPUT / 'chapters').mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / 'assets', OUTPUT / 'assets', dirs_exist_ok=True)
    shutil.copyfile(ROOT / 'manifest.webmanifest', OUTPUT / 'manifest.webmanifest')
    (OUTPUT / 'index.html').write_text(index_page(modules, chapters), encoding='utf-8')
    entries = list(chapters.values())
    for index, lesson in enumerate(entries):
        previous = entries[index - 1] if index else None
        following = entries[index + 1] if index < len(entries) - 1 else None
        (OUTPUT / chapter_path(lesson['id'])).write_text(chapter_page(lesson, previous, following), encoding='utf-8')

    files = ['index.html', 'manifest.webmanifest', *(chapter_path(key) for key in chapters)]
    files.extend(f'assets/{path.name}' for path in sorted((ROOT / 'assets').iterdir()) if path.is_file())
    service_source = (ROOT / 'service-worker.js').read_text(encoding='utf-8')
    version = hashlib.sha256(service_source.encode())
    for file in files:
        version.update((OUTPUT / file).read_bytes())
    service = service_source.replace('__BUILD_VERSION__', version.hexdigest()[:16])
    service = service.replace('__BUILD_FILES__', json.dumps(['./', *files]))
    (OUTPUT / 'sw.js').write_text(service, encoding='utf-8')
    print(f'Built {len(chapters)} chapters in {OUTPUT}')


if __name__ == '__main__':
    build()

---
name: book-to-html
description: >-
  Converts a book file the user already has (epub, txt, mobi, azw3, or pasted text) into
  one offline HTML page with a clickable themed book. The page always includes the full
  text. Knowledge and textbook modes also write chapter notes and multiple-choice
  questions. Novel and custom modes also write people and a timeline from the chapters.
  A user-supplied image is embedded in the page. Front matter is grouped. Personality elements (pattern, paper, divider,
  epigraph) can be designed, supplied by the user, or taken from a confirmed public source.
  Use when the user asks to turn a book into HTML, book-to-html, 书籍转 HTML,
  知识笔记, 自测, or to parse epub/txt/mobi into a readable page.
  Asks for type, mode, theme, and personality elements before rendering.
  Does not invent notes, characters, or quizzes from the title.
---

# book-to-html

Version 0.2.0

中文在每一节后面。

## When to use / 何时使用

Use this skill when someone wants a personal, offline HTML page from a book file they already have.

有人要把自己已有的书籍文件做成离线 HTML 页面时使用。

## Workflow / 流程

1. Parse with the body. The HTML always includes the full text.

   ```bash
   python scripts/parse_book.py --input PATH --output build/book --body
   ```

   Pasted text: `--input - --title "..." --body`.

   一律带 `--body` 解析。页面里始终有全文。

2. Read `book.brief.json` for the questions below. Leading copyright, dedication, epigraph, and contents pages are already one chapter titled `书前`. Afterwords and author notes stay separate chapters.

   先读 brief 来提问。版权信息、献辞、题词、目录已并成「书前」。后记和作者说明仍单独成章。

3. Ask the three questions below, including personality elements. Wait for answers.

   先问下面三个问题，等回答。

4. For `knowledge` or `textbook`, read each body chapter except `书前`, write `study.json`, then render. `书前` gets no note and no quiz. Do not paste long quotations into notes.

   ```bash
   python scripts/render_html.py --brief build/book/book.brief.json --study build/book/study.json --output book.html --mode knowledge --theme THEME --pattern lines --divider rule --paper "#f6efe4" --epigraph "书中已有的一句短句"
   ```

   知识类和教材类要读正文，写成 `study.json`，再渲染。书前不写笔记、不出题。

5. For `novel` or `custom`, read each body chapter except `书前`, write people and a timeline into `story.json`, then render with `--story`. Do not invent names from the title. Do not auto-write quiz items or glossary entries for these modes.

   ```bash
   python scripts/render_html.py --brief build/book/book.brief.json --story build/book/story.json --output book.html --mode novel --theme THEME --pattern flame --divider flame --epigraph "书中已有的一句短句"
   ```

   If the user supplies an image, pass `--image PATH`. The renderer embeds it in the HTML. It does not replace the cover taken from the book file.

   小说和自定义模式要按正文写人物和时间线，渲染时加上 `--story`。不要凭书名编人名。这两种模式不自动出自测和术语。用户给了图时加上 `--image`，图会嵌进页面，不替换书里的封面。

6. Tell the user the HTML path. The page contains the full text and is for personal study. Point at `DISCLAIMER.md`.

   把 HTML 路径告诉用户，并提醒仅限个人学习，不要传播。

## Questions you must ask / 必须询问

Ask these together, in the user's language. Recommend a default, and let them change it.

1. **Type.** Show `detected_features.possible_genre` (top 3, with scores) and say these are hints. Ask them to confirm or rename the type.
2. **Mode and modules.** Recommend `suggested_mode`: `novel`, `knowledge`, `textbook`, or `custom`. List the modules that mode turns on. Ask what to add or remove.
3. **Theme and personality.** Recommend `suggested_theme`: `minimal`, `academic`, `vintage`, `journal`, `tech`, `warm`, `dark`. Then recommend one personality set: `--cover-color`, `--accent`, `--paper`, `--pattern` (`none`, `flame`, `lines`, `dots`), `--divider` (`rule`, `flame`, `dots`, `none`), and `--epigraph` (one short sentence already in the book). Do not add a fifth HTML template. Fonts stay on the default stacks unless the user names another family.

   Personality has three sources. Recommend the first unless the user chooses another:

   - **Design it.** Choose colors, one pattern, one divider, and one epigraph from this book.
   - **User-supplied.** Use the colors, pattern, or image they give. Pass the image with `--image`. The renderer embeds it as base64. It does not replace the cover already in the book file.
   - **Found online.** Only when the user asks. Prefer the cover already in the book file. Extra images must be public domain, or wait until the user confirms the source. Do not download copyrighted illustrations.

   `--paper` colors only the theme's default brightness (`warm`, `vintage`, `journal`, `academic`, and `minimal` are light; `dark` and `tech` are dark). The other brightness drops that paper color and uses the built-in set, so ink, muted text, and lines stay paired with the paper. Do not pin `--ink`. A paper for both modes needs `--paper-light` and `--paper-dark`: light paper with dark ink, dark paper with light ink.

   Choose the divider by the book. Fire, night, and myth can use a larger `flame` mark, repeated between chapters and above the epigraph. Argument, ledger, and textbook books use `rule`: still visible, with a centered mark and a double line, not a single hairline. Keep the page-background pattern quiet. Marks stay outside the prose.

1. **类型。** 展示 `possible_genre` 前三项和分数，并说明这只是提示。请用户确认或改名。
2. **模式和模块。** 推荐 `suggested_mode`。列出该模式会打开的模块，问要增删什么。
3. **主题和个性。** 推荐一种现有主题，再配一套个性元素：封面色、强调色、纸色、纹样（`none` / `flame` / `lines` / `dots`）、章节分隔（`rule` / `flame` / `dots` / `none`）、题签（书里已有的一句短句）。不要新做第五套页面。字体用默认字体栈，除非用户指定别的。

   个性元素有三种来源，默认用第一种：

   - **按这本书来配。** 颜色、一种纹样、一种分隔、一句题签。
   - **用户自己给。** 用用户指定的颜色、纹样，或用户提供的图。图用 `--image` 传入，以 base64 嵌进页面，不替换书里自带的封面。
   - **网上找。** 只有用户点名要找时才找。优先用文件里自带的封面。额外图片只用公有领域，或等用户确认来源。不下版权插图。

   `--paper` 只作用于这本书默认的亮度。暖色、复古、手账、学术、简洁默认是亮色；深色和技术默认是暗色。切到另一档时去掉这层纸色，改用那一档自带的纸、字、次要字和分隔线。不要把 `--ink` 写成固定色。两种亮度都要自己的纸色时，用 `--paper-light` 和 `--paper-dark`：浅纸配深字，深纸配浅字。

   分隔按书来定。火、夜、神话可以用更大的 `flame`，章与章之间和题签上方都放。论述、账册、教材用 `rule`：要看得见，中间一个记号、上下两条线，不要一根发丝。页面底纹保持轻。记号放在正文外面。

Notes use `localStorage`, with JSON / Markdown / HTML export. Do not ask about that unless the user wants a different storage.

笔记默认存在浏览器里，并可导出。用户没提存储方式时，不必再问。

## Modules / 模块

`toc`, `meta`, `search`, `chapters`, `notes`, `export`, `dark`, `print`, `characters`, `timeline`, `glossary`, `quiz`

| Mode | Modules |
| --- | --- |
| novel | toc, meta, search, chapters, notes, export, dark, print, characters, timeline |
| knowledge | toc, meta, search, chapters, notes, export, dark, print, glossary, quiz |
| textbook | toc, meta, search, chapters, notes, export, dark, print, glossary, quiz |
| custom | all of the above |

Pass a custom list with `--modules toc,search,chapters,notes`.

## Type hints / 类型提示

The parser maps cue words to a mode and a theme. Trust the user over the score.

| Hint | Mode | Theme |
| --- | --- | --- |
| Fiction, biography, poetry, children | novel | vintage / journal / warm |
| Handbook, history, business, psychology | knowledge | minimal / vintage / academic / warm |
| Textbook, technical, philosophy | textbook | academic / tech / minimal |
| Low confidence | custom | minimal |

New types are allowed. Map them onto one of the four modes and one theme. Do not add a fifth HTML template.

用户确认的类型优先于分数。新类型可以有，但仍然落到这四种模式和现有主题上。不要再做第五套 HTML。

## Rules / 规则

- The HTML always includes the full text from `book.body.json`. There is no excerpt-only page.
- For knowledge and textbook modes, write one note and three multiple-choice questions for each body chapter. Skip `书前`. Questions must be answerable from that chapter. A body chapter under about 80 words gets a note that the text is too short, and no invented lesson.
- Notes are compression. Do not paste long quotations. Do not fill a note from memory when the chapter text is missing.
- People and a timeline are written from the body chapters for `novel` and `custom`, skipping `书前`. Do not invent names from the title. Quiz items and glossary entries are not filled in for those modes.
- The clickable book shows a line that already exists in the book, not the `书前` page.
- The epigraph must be a short sentence already in the book.
- A custom paper color applies only in the theme's default brightness, unless both `--paper-light` and `--paper-dark` are set. Never set a fixed ink color. Light paper keeps dark ink; dark paper keeps light ink.
- Divider marks may be bold when the book calls for it. Keep them out of the prose, and keep the background pattern quiet enough to read.
- Each non-empty line is its own paragraph, including inside `书前`. When the chapter has blank lines, a long line that breaks mid-sentence is joined back. A footnote number, a lone punctuation mark, and a list number stay with the sentence. A year split into single characters is joined back. A run of ornament marks stays one line.
- A trailing encyclopedia block, a bracketed head such as `[英国]` followed soon by `更多`, stays in the chapter and is folded under 词条.
- A one-line `第X部分` opener is a heading on the next chapter, not its own chapter.
- A short untitled page before the first real chapter joins `书前`. That includes a title page between the copyright page and the dedication.
- The page opens the first body chapter. The byline omits language codes such as `zh`. Printing opens every chapter. A chapter's quiz sits under that chapter.
- MOBI, and unencrypted AZW3: the parser uses the pip package `mobi`. If that package is missing, install it from requirements.txt. If the file is encrypted, say so and stop. Do not remove DRM. Calibre is only a fallback when an unencrypted AZW3 file cannot be unpacked.
- Demo material stays public domain. The checked-in example is an excerpt of *Alice's Adventures in Wonderland* (1865).
- Fonts, when the user does not choose:

  - Body: `Georgia, "Noto Serif SC", "Source Han Serif SC", "Songti SC", "SimSun", serif`
  - UI: `system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif`
  - Code: `ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace`

- 页面一律收入 `book.body.json` 里的全文。不再做只有摘录的页面。
- 知识类和教材类给每个正文章节写一条笔记和三道选择题。跳过「书前」。题目必须能从该章回答。正文不足约 80 字时，注明太短，不要编出一套道理。
- 笔记是压缩后的要点。不要大段摘抄。没有读到该章正文时，不要凭印象补笔记。
- 小说和自定义模式根据正文写人物和时间线，跳过「书前」。不要凭书名编人名。这两种模式不填写自测和术语。
- 能点的那本书，显示的句子必须来自正文，不拿「书前」充数。
- 题签必须是书里已有的一句短句。
- 自定义纸色只在主题的默认亮度里生效，除非同时给了 `--paper-light` 和 `--paper-dark`。不要固定字色。浅纸配深字，深纸配浅字。
- 分隔记号可以按书放大、重复，但放在正文外面。底纹保持轻，保证能读。
- 每一个非空行单独成段，书前里面也一样。章节里如果有空行，写到一半就换行的长行会拼回同一段。脚注数字、单独的标点、列表序号留在所属的句子上。被拆开的年份拼回去。一串装饰符号收成一行。
- 章末百科词条（形如 `[英国]`，紧接着出现「更多」）留在该章里，折成「词条」。
- 只有一句的「第X部分」接到下一章，作为标题，不单独成章。
- 第一个正文章节之前的短的、无标题页并进「书前」。版权和献辞之间的题名页也算。
- 页面打开时展开第一个正文节。作者行不显示 `zh` 这类语言代码。打印时展开每一章。某一章的自测放在该章下面。
- 示例只用公版。《爱丽丝梦游仙境》（1865）的节选已经放在 `examples/`。

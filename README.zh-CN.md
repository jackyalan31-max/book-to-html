# book-to-html

把你已经拥有的一本书，做成一个离线打开的 HTML 页面。页面自带主题，封面上的书可以点开。笔记先留在浏览器里，需要时再导出。

0.2 版起，页面一律收入全文。知识类和教材还会在本地读每一章，把笔记和三道自测题写进同一页。版权、献辞、题词和目录并成「书前」。

## 你会得到什么

- 解析 `.txt`、`.epub` 和 `.mobi`。`.mobi` 使用 pip 安装的 `mobi` 库（GPL-3），和其他依赖一起安装。它只打开未加密的文件，不会解除 DRM。`.azw3` 也先用这个库；只有拆不开、且文件并未加密时，才再尝试 Calibre。
- 一份 brief JSON：元数据、目录、短摘录。章节全文在 body 文件里，渲染时会写进 HTML。
- 一个 HTML 文件：CSS 和 JavaScript 都嵌在里面，不连外部网络，也不需要账号。
- 一套主题，加上可选的个性元素：纸色、纹样、章节分隔、一句书中题签。封面上的书可以点开。
- 搜索、目录、可折叠章节、暗色、打印、`localStorage` 笔记，以及把笔记导出为 JSON、Markdown 或 HTML。
- 小说和自定义模式会按正文写入人物和时间线。知识类和教材类会预先写入笔记和自测。页面里仍可以再补人物、时间、术语和题目。

全文会写入页面。请先看 [DISCLAIMER.md](DISCLAIMER.md)。不要公开传播受版权保护的正文。

## 安装

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

如果下载卡住，可以换镜像，例如 `pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple`。

macOS 或 Linux 用 `source .venv/bin/activate`。

## 使用

```bash
python scripts/parse_book.py --input book.epub --output build/book --body
python scripts/render_html.py --brief build/book/book.brief.json --output build/book/book.html --mode knowledge --theme academic
```

从标准输入粘贴纯文本：

```bash
python scripts/parse_book.py --input - --output build/notes.json --title "我的笔记" --body
```

渲染时正文会写进页面：

```bash
python scripts/parse_book.py --input book.txt --output build/book --body
python scripts/render_html.py --brief build/book/book.brief.json --output build/book/book.html --mode novel --theme vintage --pattern lines --divider rule
```

模式：`novel`（小说）、`knowledge`（知识）、`textbook`（教材）、`custom`（自定义）。

主题：`minimal`、`academic`、`vintage`、`journal`、`tech`、`warm`、`dark`。

封面色、强调色、纸色、纹样和分隔可以用 `--cover-color`、`--accent`、`--paper`、`--pattern`、`--divider` 和 `--epigraph` 覆盖。

## 示例

直接打开 `examples/demo-output.html`。这是《爱丽丝梦游仙境》的公版节选。点那本书，切换暗色，搜索，写一条笔记。

重新生成的命令写在英文 README 的 Example 一节。

## 目录

| 路径 | 作用 |
| --- | --- |
| `SKILL.md` | 给代理执行这套流程的说明 |
| `scripts/parse_book.py` | 解析入口 |
| `scripts/render_html.py` | 单文件渲染 |
| `templates/shell.html`、`templates/app.js`、`styles/base.css` | 页面源码，生成时嵌进成品 |
| `schemas/book.schema.json` | brief JSON 的结构 |
| `prompts/` | 中英文系统提示词和用户模板 |

## 这一版没有的东西

间隔重复、从封面自动取色，以及 Obsidian 里的按年书架。加密的 Kindle 文件不会打开。

## 许可证

代码使用 MIT。文档使用 CC BY 4.0。详见 `LICENSE` 和 `DISCLAIMER.md`。

English: [README.md](README.md).

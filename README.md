# Marker-EPUB

An open-source plugin/wrapper for [marker](https://github.com/VikParuchuri/marker) that adds high-quality EPUB generation support.

## Features
- **Semantic Chapter Chunking**: Automatically detects headers (`<h1>`, `<h2>`) and splits the book into actual chapters, populating the Table of Contents properly.
- **Responsive Tables**: Fixes e-reader CSS bugs by wrapping tables in scrollable divs, preventing cut-offs or missing tables on small screens.
- **Image Support**: Fully supports preserving and embedding images extracted by `marker`.

## Installation

Since this is an extension for `marker`, ensure you have `marker-pdf` installed first.

```bash
pip install marker-epub
```

## Usage

Use the `marker_epub` command just like you would use `marker_single`:

```bash
marker_epub "/path/to/your/document.pdf"
```

You can pass standard `marker` options, such as specifying the output directory:

```bash
marker_epub "/path/to/your/document.pdf" --output_dir "/path/to/output/"
```

## How it works
This tool operates as a wrapper. It invokes `marker` to extract the PDF into HTML format, then uses `BeautifulSoup` to clean and chunk the HTML into valid XHTML segments, and finally uses `EbookLib` to compile the EPUB package with a generated spine, table of contents, and responsive CSS.

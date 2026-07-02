import os
import time
import click
import io
from bs4 import BeautifulSoup
from ebooklib import epub

# Marker imports
from marker.config.parser import ConfigParser
from marker.config.printer import CustomClickPrinter
from marker.logger import configure_logging, get_logger
from marker.models import create_model_dict
from marker.settings import settings
from marker.output import convert_if_not_rgb

configure_logging()
logger = get_logger()

def package_epub(html_text, images, fname_base, output_dir):
    try:
        from ebooklib import epub
        from bs4 import BeautifulSoup
    except ImportError:
        raise ImportError("Please install ebooklib and beautifulsoup4 to output EPUB files.")

    book = epub.EpubBook()
    book.set_title(fname_base)
    
    soup = BeautifulSoup(html_text, "html.parser")
    body = soup.find("body")

    style_css = """
.table-wrapper {
    width: 100%;
    overflow-x: auto;
    margin-bottom: 1em;
}
table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9em;
}
th, td {
    border: 1px solid #888;
    padding: 6px;
    text-align: left;
    word-break: normal;
}
img {
    max-width: 100%;
    height: auto;
}
"""
    css_item = epub.EpubItem(uid="style_css", file_name="style/style.css", media_type="text/css", content=style_css)
    book.add_item(css_item)

    # Wrap all tables in a scrollable div to safely support overflow-x in e-readers
    for table in soup.find_all("table"):
        wrapper = soup.new_tag("div", attrs={"class": "table-wrapper"})
        table.wrap(wrapper)

    chapters = []
    if body:
        current_chapter = []
        current_len = 0
        chapter_idx = 1
        chapter_title = "Title Page"
        
        for child in body.children:
            child_str = str(child)
            
            # Split intelligently at headings
            if child.name in ["h1", "h2", "h3"] and current_len > 1500:
                ch = epub.EpubHtml(title=chapter_title, file_name=f"part_{chapter_idx}.xhtml", lang="en")
                ch.content = "".join(current_chapter)
                ch.add_item(css_item)
                book.add_item(ch)
                chapters.append(ch)
                
                chapter_idx += 1
                current_chapter = []
                current_len = 0
                chapter_title = child.get_text(strip=True)
                if not chapter_title:
                    chapter_title = f"Part {chapter_idx}"
            
            current_len += len(child_str)
            current_chapter.append(child_str)
            
            # Split into chunks of ~250,000 characters if a chapter is extremely long
            if current_len > 250000:
                ch = epub.EpubHtml(title=f"{chapter_title} (Continued)", file_name=f"part_{chapter_idx}.xhtml", lang="en")
                ch.content = "".join(current_chapter)
                ch.add_item(css_item)
                book.add_item(ch)
                chapters.append(ch)
                
                chapter_idx += 1
                current_chapter = []
                current_len = 0
                chapter_title = f"{chapter_title} (Continued)"
        
        if current_chapter:
            ch = epub.EpubHtml(title=chapter_title, file_name=f"part_{chapter_idx}.xhtml", lang="en")
            ch.content = "".join(current_chapter)
            ch.add_item(css_item)
            book.add_item(ch)
            chapters.append(ch)
    else:
        ch = epub.EpubHtml(title="Document", file_name="document.xhtml", lang="en")
        ch.content = html_text
        ch.add_item(css_item)
        book.add_item(ch)
        chapters.append(ch)

    for img_name, img in images.items():
        img_byte_arr = io.BytesIO()
        img = convert_if_not_rgb(img)
        img.save(img_byte_arr, format=settings.OUTPUT_IMAGE_FORMAT)
        
        image_item = epub.EpubItem(
            uid=img_name, 
            file_name=img_name, 
            media_type=f"image/{settings.OUTPUT_IMAGE_FORMAT.lower()}", 
            content=img_byte_arr.getvalue()
        )
        book.add_item(image_item)
    
    book.toc = tuple(epub.Link(c.file_name, c.title, c.file_name) for c in chapters)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    
    book.spine = ['nav'] + chapters
    epub.write_epub(os.path.join(output_dir, f"{fname_base}.epub"), book)


@click.command(cls=CustomClickPrinter, help="Convert a single PDF to EPUB using Marker.")
@click.argument("fpath", type=str)
@ConfigParser.common_options
def convert_to_epub(fpath: str, **kwargs):
    # Force output format to HTML so we can parse it for EPUB
    kwargs["output_format"] = "html"
    
    models = create_model_dict()
    start = time.time()
    config_parser = ConfigParser(kwargs)

    converter_cls = config_parser.get_converter_cls()
    converter = converter_cls(
        config=config_parser.generate_config_dict(),
        artifact_dict=models,
        processor_list=config_parser.get_processors(),
        renderer=config_parser.get_renderer(),
        llm_service=config_parser.get_llm_service(),
    )
    
    rendered = converter(fpath)
    
    # Calculate output folder just like marker does
    out_folder = config_parser.get_output_folder(fpath)
    base_name = config_parser.get_base_filename(fpath)
    
    package_epub(rendered.html, rendered.images, base_name, out_folder)

    logger.info(f"Saved EPUB to {out_folder}")
    logger.info(f"Total time: {time.time() - start}")

if __name__ == "__main__":
    convert_to_epub()

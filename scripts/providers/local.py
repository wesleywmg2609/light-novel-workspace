from ..parsers import epub_parser, html_parser, txt_parser

EXTENSIONS = {".txt", ".htm", ".html", ".xhtml", ".epub"}


class LocalProvider:
    def __init__(self, config):
        self.config = config

    def parse(self, path, data, title, single=False):
        suffix = path.suffix.lower()
        if suffix == ".epub":
            return epub_parser.parse(data, title)
        if suffix == ".txt":
            return txt_parser.parse(data, title, self.config["chapterHeadingPattern"], single)
        if suffix in EXTENSIONS:
            return html_parser.parse(data, title)
        raise ValueError(f"Unsupported extension: {suffix}")

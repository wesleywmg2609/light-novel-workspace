import codecs
import re


def decode(data):
    for bom, encoding in ((codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
                          (codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF16_LE, "utf-16"),
                          (codecs.BOM_UTF16_BE, "utf-16")):
        if data.startswith(bom):
            return data.decode(encoding)
    declared = re.search(rb'<(?:meta|\?xml)\b[^>]*(?:charset|encoding)\s*=\s*["\']?([a-zA-Z0-9_-]+)', data[:4096], re.I)
    encodings = ["utf-8", "gb18030"]
    if declared:
        encoding = declared[1].decode("ascii")
        encodings.insert(0, "gb18030" if encoding.lower() in {"gbk", "gb2312"} else encoding)
    for encoding in encodings:
        try:
            return data.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            continue
    raise ValueError("Unsupported or invalid source encoding")

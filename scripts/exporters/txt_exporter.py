from ..processor import chapter_text


def render(root, volume, chapters):
    chunks = [volume["title"]]
    for chapter in chapters:
        chunks.append(chapter["title"])
        chunks.extend(chapter_text(root, chapter))
    return ("\n\n".join(chunks) + "\n").encode("utf-8")

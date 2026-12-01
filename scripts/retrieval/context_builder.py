import json


def estimate(value):
    # UTF-8 bytes are a conservative approximation across the supported languages.
    return len(json.dumps(value, ensure_ascii=False, default=str).encode("utf-8"))


def bounded(rows, budget):
    output, seen = [], set()
    for row in rows:
        key = row["citation"]
        if key in seen:
            continue
        seen.add(key)
        if estimate([*output, row]) <= budget:
            output.append(row)
    return {"passages": output, "omitted": len(seen) - len(output), "tokenEstimate": estimate(output)}


def search_context(retrieval, budget, **filters):
    matches = retrieval.search(**filters)
    rows = [{key: value for key, value in hit.items() if key != "context"} for hit in matches]
    rows.extend(row for hit in matches for row in hit["context"])
    return bounded(rows, budget)

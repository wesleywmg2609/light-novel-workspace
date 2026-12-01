import sqlite3
from .permissions import permit


def execute(tool, args, config, confirm):
    if not isinstance(args, dict) or not args.keys() <= tool.fields.keys() or not set(tool.required) <= args.keys():
        return {"error": "Invalid tool arguments"}
    for key, value in args.items():
        if (type(value) is not tool.fields[key]
                or isinstance(value, str) and (not value.strip() or len(value) > (40000 if key == "content" else 1000))
                or isinstance(value, list) and (len(value) > 500 or any(type(item) is not str or len(item) > 80 for item in value))):
            return {"error": f"Invalid argument: {key}"}
    try:
        permit(tool.category, tool.name, args, config, confirm)
        return tool.handler(**args)
    except PermissionError:
        return {"error": "Operation requires user authorisation"}
    except (ValueError, KeyError, OSError, sqlite3.Error):
        return {"error": "Operation failed. Check the arguments or inspect workspace status locally"} 

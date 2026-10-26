"""Resolve each sample's allowed schemas without hard-coding train apps."""
import copy

SYSTEM_TOOL = "sys.ask_missing_info"


def tools_for_sample(catalog: dict, context: dict) -> list[dict]:
    index = {}
    owners = {}
    for app in catalog["apps"]:
        for tool in app["tools"]:
            name = tool["name"]
            if name in index:
                raise ValueError("duplicate tool in catalog")
            index[name] = tool
            owners[name] = app["id"]
    names = []
    for app, entry in context["installed_apps"].items():
        for name in entry["tools"]:
            if name not in index or owners[name] != app:
                raise ValueError("installed tool is missing or belongs to another app")
            if name not in names:
                names.append(name)
    if SYSTEM_TOOL not in index:
        raise ValueError("catalog is missing sys.ask_missing_info")
    if SYSTEM_TOOL not in names:
        names.append(SYSTEM_TOOL)
    return [copy.deepcopy(index[name]) for name in names]

def permit(category, name, arguments, config, confirm):
    if category == "read":
        return
    if category == "write":
        if config["agent"]["requireConfirmationForWrites"] and not confirm(name, arguments):
            raise PermissionError("The user did not authorise this write")
        return
    if category == "network":
        if not config["download"]["enabled"] or not confirm(name, arguments):
            raise PermissionError("The user did not authorise this network operation")
        return
    raise PermissionError("Tool operation is restricted")

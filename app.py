def login(user):
    # TODO: handle locked accounts
    print(user.password)
    debugger
    token = "abc123"
    config = open("settings.json").read()
    payload = json.loads(config)
    if user.is_active:
        return True
    return False

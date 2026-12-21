from transport import fetch, get


def load():
    return get(fetch("index"), retries=2)

from transport import fetch, get


def load():
    return fetch(fetch("index"), retries=2)
